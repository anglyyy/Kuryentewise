import streamlit as st

from landing import render as render_landing
from models.predictor import session_forecast
from utils.auth import get_current_user, sign_out
from utils.bottom_nav import build_pages, render_bottom_nav
from utils.estimator import total_kwh
from utils.state import autosave, init_state
from utils.theme import inject_css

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

# Visitors can understand and try the app before we ask them to sign in.
if not user:
    render_landing()
    st.stop()

with st.popover("Account", icon=":material/person:"):
    st.text(user.email)
    st.button("Log out", on_click=sign_out)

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
