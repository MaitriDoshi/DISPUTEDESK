import requests
import streamlit as st

st.title("Business dashboard (simulated)")
st.caption("Made-up data and assumed handling times. Not real results.")
minutes = st.slider("Staff minutes per day", 5, 60, 15, step=5)

try:
    response = requests.get(
        st.secrets["API_URL"] + "/dashboard", timeout=90,
        params={"staff_minutes": minutes},
        headers={"x-api-key": st.secrets["API_KEY"],
                 "x-visitor-id": "dashboard1"})
    response.raise_for_status()
    data = response.json()
except (requests.RequestException, ValueError):
    st.error("Cannot reach the API. Wait a minute and refresh.")
    st.stop()

one, two, three = st.columns(3)
one.metric("Disputed value", f"{data['disputed_value']:.2f}")
two.metric("Recommended to fight", f"{data['fight_value']:.2f}")
three.metric("Minutes avoided by accepting", data["minutes_avoided"])

st.subheader("Deadlines met with limited staff time")
st.dataframe(data["deadlines"], hide_index=True)
st.subheader("Dispute causes")
st.dataframe(data["causes"], hide_index=True)

st.subheader("Preparation time")
if data["prep_times"]:
    st.write(data["prep_times"])
else:
    st.info("Not measured yet.")