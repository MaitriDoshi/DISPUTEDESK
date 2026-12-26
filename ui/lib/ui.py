import streamlit as st

TONE = {"FIGHT": "blue", "ACCEPT": "gray", "NEEDS_PROOF": "orange"}


def label(text):
    return text.replace("_", " ").capitalize()


def due(days):
    if days < 0:
        return "Expired"
    return "Today" if days == 0 else f"{days} days"


def header(crumb, title, rows):
    left, alerts, mode, menu = st.columns(
        [6, 1.4, 1.2, 1.4], vertical_alignment="bottom")
    left.caption(f"DisputeDesk / {crumb}")
    left.subheader(title)
    urgent = [r for r in rows if 0 <= r["days_left"] <= 3]
    with alerts.popover(f"Alerts ({len(urgent)})",
                        icon=":material/notifications:"):
        for r in urgent:
            st.write(f"Case {r['id']}: {due(r['days_left'])}")
        if not urgent:
            st.write("No deadlines in the next 3 days.")
    mode.badge("Demo mode", color="orange")
    with menu.popover("Session", icon=":material/account_circle:"):
        st.caption(f"Visitor {st.session_state.visitor[:8]}. All data is "
                   "made up. Nothing is sent to a payment company.")
    st.divider()
