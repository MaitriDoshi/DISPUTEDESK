import uuid

import requests
import streamlit as st

URL = st.secrets["API_URL"]
SAMPLES = {
    1: "Delivered correctly", 2: "No tracking number",
    3: "Wrong address", 4: "Looks like a double charge",
    5: "True double charge", 6: "Deadline passed",
    7: "Try to trick it",
}

st.set_page_config(page_title="DisputeDesk", layout="wide")
state = st.session_state
state.setdefault("visitor", uuid.uuid4().hex)
state.setdefault("results", {})


def api(method, path, **kwargs):
    headers = {"x-api-key": st.secrets["API_KEY"],
               "x-visitor-id": state.visitor}
    try:
        response = requests.request(
            method, URL + path, headers=headers, timeout=90, **kwargs)
        body = response.json()
    except (requests.RequestException, ValueError):
        st.error("Cannot reach the API. Wait a minute and refresh.")
        st.stop()
    if not response.ok:
        st.error(body.get("detail", "Something went wrong."))
        return None
    return body


def create_case():
    body = {"source_case_id": state.sample,
            "removed_evidence": state.removed}
    created = api("POST", "/cases", json=body)
    if created:
        state.case_id = created["id"]


def reset():
    if api("POST", "/reset"):
        state.results = {}
        state.pop("case_id", None)


st.title("DisputeDesk")
st.caption("All data is made up. Do not enter real personal information. "
           "Nothing is sent to any payment company.")

if "awake" not in state:
    with st.spinner("Waking up the API. This can take about a minute."):
        api("GET", "/health")
    state.awake = True

with st.sidebar:
    st.header("Settings")
    cost = st.slider("Staff cost per hour", 0, 100, 20)
    st.header("Create a case")
    st.selectbox("Sample", SAMPLES, format_func=SAMPLES.get, key="sample")
    st.multiselect("Remove evidence",
                   ["tracking", "delivery", "payments"], key="removed")
    st.button("Create case", on_click=create_case)
    st.button("Reset my changes", on_click=reset)

rows = api("GET", "/cases", params={"cost_per_hour": cost})
if not rows:
    st.stop()

st.subheader("Priority queue")
st.caption("Priority is a ranking score, not a chance of winning.")
st.dataframe(rows, hide_index=True)

ids = [row["id"] for row in rows]
if state.get("case_id") not in ids:
    state.case_id = ids[0]
case_id = st.selectbox(
    "Open a case", ids, key="case_id",
    format_func=lambda i: f"Case {i}: " + SAMPLES.get(i, "your case"))

case = api("GET", f"/cases/{case_id}")
if not case:
    st.stop()

left, right = st.columns(2)
with left:
    st.subheader("Evidence")
    st.table({key: str(value) for key, value in case["evidence"].items()})
    st.write("**Customer message**")
    st.text(case["customer_message"])
with right:
    st.subheader("Recommendation")
    st.metric("Decided by rules", case["recommendation"])
    st.write(case["reason"])
    if st.button("Run AI workflow", type="primary"):
        with st.spinner("Working..."):
            result = api("POST", f"/cases/{case_id}/run")
        if result:
            state.results[case_id] = result

result = state.results.get(case_id)
if result:
    st.subheader("Workflow")
    st.write("Classify → Fetch records → Find policy → Decide → "
             "Draft → Check → Human approval")
    st.write("Message type:", result["category"])
    for item in result["policy"]:
        with st.expander(f"{item['document']}: {item['section']}"):
            st.write(item["text"])
    for warning in result["warnings"]:
        st.warning(warning)

    reply = st.text_area("Draft reply (you can edit it)", result["draft"],
                         height=250, key=f"reply_{case_id}")
    for column, action in zip(st.columns(3), ["approve", "edit", "reject"]):
        label = "Save edit" if action == "edit" else action.title()
        if column.button(label, key=f"{action}_{case_id}"):
            body = {"action": action}
            if action == "edit":
                body["final_reply"] = reply
            if api("POST", f"/cases/{case_id}/decision", json=body):
                st.success("Your decision was saved.")

if st.checkbox("Show a saved example (works without AI)"):
    example = api("GET", "/example")
    if example:
        st.info(example["label"])
        st.write(example["recommendation"], "-", example["reason"])
        st.text(example["draft"])