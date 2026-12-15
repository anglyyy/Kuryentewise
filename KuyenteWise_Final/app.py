from pathlib import Path

import streamlit as st

from landing import render as render_landing, auth_dialog
from models.predictor import session_forecast
from utils.auth import delete_account, get_current_user, restore_session, sign_out
from utils.bottom_nav import build_pages, render_bottom_nav
from utils.estimator import total_kwh
from utils.state import autosave, init_state
from utils.theme import inject_css
from utils.token_store import browser_token

st.set_page_config(
    page_title="KuryenteWise",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

pages = build_pages()
current_page = st.navigation(pages, position="hidden")
inject_css()
user = get_current_user()

# Keep the sign-in across page refreshes (see utils/token_store).
if user:
    browser_token("set", st.session_state["auth_session"].refresh_token)
elif st.session_state.get("_forget"):
    if browser_token("clear") == "":
        del st.session_state["_forget"]
else:
    saved = browser_token("get")
    if saved and restore_session(saved):
        st.rerun()

# Visitors can understand and try the app before we ask them to sign in.
if not user and not st.session_state.get("guest_mode"):
    render_landing()
    if not st.session_state.get("guest_mode"):
        st.stop()

logo = (Path(__file__).parent / "assets" / "logo.svg").read_text(encoding="utf-8")
top = st.container(key="kw_top", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center")
top.image(logo, width=190)
if user:
    with top.popover("Account", icon=":material/person:"):
        st.text(user.email)
        st.button("Log out", on_click=sign_out)
        with st.expander("Privacy and account"):
            st.caption("Deleting removes your account, appliances and bills permanently.")
            typed = st.text_input("Type DELETE to confirm", key="delete_confirm")
            if st.button("Delete my account", disabled=typed != "DELETE"):
                try:
                    delete_account()
                except Exception:
                    st.error("The account could not be deleted. Run supabase_delete_account.sql, then try again.")
                else:
                    st.rerun()
else:
    st.info("Guest mode: your data is not saved. Sign up to keep it.")
    if st.button("Sign up or log in", key="guest_auth"):
        st.session_state["auth_choice"] = "Sign up"
        auth_dialog()

init_state()
st.session_state["forecast"] = session_forecast(
    st.session_state["history"],
    total_kwh(st.session_state["appliances"]),
)
render_bottom_nav(current_page, pages)

try:
    current_page.run()
finally:
    autosave()
