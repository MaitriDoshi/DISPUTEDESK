import requests
import streamlit as st


def api(method, path, visitor=None, **kwargs):
    headers = {"x-api-key": st.secrets["API_KEY"],
               "x-visitor-id": visitor or st.session_state.visitor}
    try:
        response = requests.request(method, st.secrets["API_URL"] + path,
                                    headers=headers, timeout=90, **kwargs)
        body = response.json()
    except (requests.RequestException, ValueError):
        st.error("Cannot reach the API. It may be waking up.")
        st.button("Try again")
        st.stop()
    if not response.ok:
        st.error(body.get("detail", "Something went wrong."))
        return None
    return body


def load_queue():
    with st.spinner("Loading disputes. The first load can take a minute."):
        rows = api("GET", "/queue",
                   params={"cost_per_hour": st.session_state.cost})
    if rows is None:
        st.stop()
    return rows
