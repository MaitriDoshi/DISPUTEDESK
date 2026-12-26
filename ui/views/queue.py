import pandas as pd
import streamlit as st

from lib.api import load_queue
from lib.ui import due, header, label

state = st.session_state
rows = load_queue()
header("Operations", "Dispute queue", rows)

a, b, c, d = st.columns(4)
a.metric("Disputes", len(rows), border=True)
b.metric("Disputed value", f"{sum(float(r['amount']) for r in rows):,.2f}",
         border=True)
c.metric("Need proof",
         sum(r["recommendation"] == "NEEDS_PROOF" for r in rows), border=True)
d.metric("Due within 3 days",
         sum(0 <= r["days_left"] <= 3 for r in rows), border=True)

search, pick, urgent = st.columns([3, 3, 1.3], vertical_alignment="bottom")
text = search.text_input("Search", placeholder="Case, order, customer, item")
kinds = pick.multiselect("Recommendation",
                         ["FIGHT", "ACCEPT", "NEEDS_PROOF"])
only = urgent.toggle("Urgent only")

shown = [r for r in rows
         if (not kinds or r["recommendation"] in kinds)
         and (not only or 0 <= r["days_left"] <= 3)
         and text.lower() in
         f"{r['id']} {r['order_id']} {r['customer']} {r['item']}".lower()]
if not shown:
    st.info("No disputes match these filters. Clear a filter to see more.")
    st.stop()

table = pd.DataFrame([{
    "Case": r["id"], "Customer": r["customer"], "Category": label(r["type"]),
    "Amount": float(r["amount"]), "Recommendation": r["recommendation"],
    "Due": due(r["days_left"]), "Priority": float(r["priority"]),
    "Evidence": "Missing " + ", ".join(r["missing"]) if r["missing"]
    else "Required items present",
    "Status": r["status"]} for r in shown])

colors = {"FIGHT": "#2457D6", "ACCEPT": "#526077", "NEEDS_PROOF": "#A15C00",
          "Expired": "#B42318", "Today": "#B42318", "1 days": "#B42318",
          "2 days": "#B42318", "3 days": "#B42318"}
styled = table.style.map(
    lambda v: f"color: {colors[v]}; font-weight: 600" if v in colors else "",
    subset=["Recommendation", "Due"]).format(
        {"Amount": "{:,.2f}", "Priority": "{:.2f}"})
event = st.dataframe(styled, hide_index=True, on_select="rerun",
                     selection_mode="single-row", key=f"q{state.nonce}")
st.caption("Select a row to open it. Click a column name to sort. "
           "Priority is a ranking score, not a chance of winning.")
if event.selection.rows:
    state.case_id = shown[event.selection.rows[0]]["id"]
    state.nonce += 1
    st.switch_page("views/case.py")
