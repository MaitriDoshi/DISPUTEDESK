import streamlit as st

from lib.api import api, load_queue
from lib.ui import TONE, due, header, label

state = st.session_state
rows = load_queue()
if not rows:
    st.info("There are no disputes yet. Create a sample case in the sidebar.")
    st.stop()
by_id = {r["id"]: r for r in rows}
if state.get("case_id") not in by_id:
    state.case_id = rows[0]["id"]
header("Operations / Case", f"Case {state.case_id}", rows)
case_id = st.selectbox("Open case", list(by_id), key="case_id")
row = by_id[case_id]
case = api("GET", f"/cases/{case_id}")
flow = api("GET", f"/cases/{case_id}/workflow")
if not case or not flow:
    st.stop()

for col, name, value in zip(
        st.columns(4), ["Amount", "Deadline", "Time left", "Review status"],
        [f"{float(case['amount']):,.2f}", case["deadline"],
         due(row["days_left"]), row["status"]]):
    col.metric(name, value, border=True)

main, side = st.columns([1.6, 1], gap="large")
ev = case["evidence"]
with side:
    with st.container(border=True):
        st.caption("Recommendation, decided by rules")
        st.badge(label(case["recommendation"]),
                 color=TONE[case["recommendation"]])
        st.write(case["reason"])
        if row["missing"]:
            st.warning("Missing: " + ", ".join(row["missing"]))
    approval = st.container(border=True)
    with st.container(border=True):
        st.markdown("**Workflow**")
        order = ["classify", "fetch", "retrieve", "decide", "write", "check",
                 "save", "approve"]
        at = (order.index(flow["next"][0]) if flow["next"]
              else len(order) if flow["started"] else -1)
        for step, name in [
                (None, "Dispute loaded"), ("classify", "Message classified"),
                ("fetch", "Records retrieved"), ("retrieve", "Policy found"),
                ("decide", "Rules applied"), ("write", "Reply drafted"),
                ("check", "Draft checked"), ("approve", "Human approval")]:
            i = order.index(step) if step else -1
            if step is None or i < at:
                mark = ":green[:material/check_circle:]"
            elif i == at and flow["failed"]:
                mark, name = ":red[:material/error:]", name + " (failed)"
            elif i == at:
                mark, name = (":blue[:material/pending:]",
                              name + " (waiting)")
            else:
                mark = ":gray[:material/radio_button_unchecked:]"
            st.markdown(f"{mark} {name}")

with main:
    records, policy, reply_tab = st.tabs(["Evidence", "Policy", "Reply"])
    with records:
        st.markdown("**Order and customer**")
        st.table({"Order": str(row["order_id"]), "Item": row["item"],
                  "Customer": row["customer"],
                  "Order amount": str(ev["order_amount"]),
                  "Ship to": ev["shipping_address"]})
        st.markdown("**Payments**")
        st.table({"Captured amounts":
                  ", ".join(map(str, ev["payments"])) or "Not available"})
        st.markdown("**Shipment**")
        st.table({k: str(ev[f] or "Not available") for k, f in [
            ("Tracking", "tracking_number"), ("Status", "shipment_status"),
            ("Delivered to", "delivery_address"),
            ("Delivered at", "delivered_at")]})
        st.markdown("**Customer message**")
        st.text(case["customer_message"])
    with policy:
        if flow["category"]:
            st.caption("Message classified as " + label(flow["category"]))
        for n, item in enumerate(flow["policy"] or [], 1):
            with st.container(border=True):
                st.markdown(f"**{item['section']}**")
                st.caption(f"{item['document']}, search rank {n}")
                st.write(item["text"])
        if not flow["policy"]:
            st.info("Run the workflow to find the matching policy.")
    with reply_tab:
        if not flow["draft"]:
            st.info("No draft yet. Run the workflow.")
            text = None
        else:
            for warning in flow["warnings"] or []:
                st.warning(warning)
            if flow["warnings"] == []:
                st.success("Dates, amounts and order IDs in the original "
                           "draft passed the check.")
            text = st.text_area("Draft reply", flow["draft"], height=300,
                                key=f"reply_{case_id}_{state.visitor}")
            with st.expander("Copy text"):
                st.code(text, language=None, wrap_lines=True)


@st.dialog("Confirm your decision")
def confirm(action, body):
    st.write(f"{action} the reply for case {case_id}? This is recorded and "
             "nothing is sent to a payment company.")
    if st.button("Confirm", type="primary"):
        if api("POST", f"/cases/{case_id}/decision", json=body):
            st.toast("Decision saved.")
            st.rerun()


with approval:
    st.markdown("**Human approval**")
    waiting = "approve" in flow["next"]
    if row["status"] in ("Approved", "Edited", "Rejected"):
        st.success(f"{row['status']} by a person.")
    elif not waiting:
        st.caption("AI recommends. You make the final decision.")
        if st.button("Run AI workflow", type="primary"):
            with st.spinner("Running the workflow"):
                done = api("POST", f"/cases/{case_id}/run")
            if done:
                st.rerun()
    else:
        edited = text is not None and text != flow["draft"]
        x, y, z = st.columns(3)
        if x.button("Approve", type="primary", disabled=edited):
            confirm("Approve", {"action": "approve"})
        if y.button("Save edit", disabled=not edited):
            confirm("Save the edit to", {"action": "edit",
                                         "final_reply": text})
        if z.button("Reject"):
            confirm("Reject", {"action": "reject"})
        st.caption("Change the text on the Reply tab to enable Save edit.")

with st.expander("Saved example (works without AI)"):
    if st.toggle("Show it"):
        example = api("GET", "/example")
        if example:
            st.caption(example["label"])
            st.text(example["draft"])
