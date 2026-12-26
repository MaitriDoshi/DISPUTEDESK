import uuid

import streamlit as st

from lib.api import api

st.set_page_config(page_title="DisputeDesk", layout="wide")
state = st.session_state
state.setdefault("visitor", uuid.uuid4().hex)
state.setdefault("cost", 20)
state.setdefault("nonce", 0)
st.logo("ui/assets/logo.svg", size="large")

SAMPLES = {1: "Delivered correctly", 2: "No tracking number",
           3: "Wrong address", 4: "Looks like a double charge",
           5: "True double charge", 6: "Deadline passed",
           7: "Try to trick it"}
page = st.navigation({
    "Operations": [
        st.Page("views/queue.py", title="Dispute queue",
                icon=":material/inbox:", default=True),
        st.Page("views/case.py", title="Case",
                icon=":material/description:")],
    "Insights": [
        st.Page("pages/1_Dashboard.py", title="Analytics",
                icon=":material/bar_chart:")]})

with st.sidebar:
    with st.expander("New sample case", icon=":material/add:"):
        sample = st.selectbox("Scenario", SAMPLES, format_func=SAMPLES.get)
        removed = st.multiselect("Remove evidence",
                                 ["tracking", "delivery", "payments"])
        if st.button("Create case", type="primary"):
            made = api("POST", "/cases", json={
                "source_case_id": sample, "removed_evidence": removed})
            if made:
                state.case_id = made["id"]
                st.switch_page("views/case.py")
    state.cost = st.slider("Staff cost per hour", 0, 100, state.cost)
    if st.button("Reset my changes", icon=":material/restart_alt:"):
        if api("POST", "/reset"):
            state.pop("case_id", None)
            st.toast("Your changes were reset.")

page.run()
