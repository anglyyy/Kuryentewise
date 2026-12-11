import streamlit as st

from utils.auth import require_login, sign_out
from utils.bottom_nav import build_pages, render_bottom_nav
from utils.state import autosave, init_state
from utils.theme import inject_css

st.set_page_config(page_title="KuryenteWise", page_icon="⚡", layout="wide", initial_sidebar_state="collapsed")
PAGES = build_pages()
current_page = st.navigation(PAGES, position="hidden")
inject_css()
user = require_login()
with st.popover("Account", icon=":material/person:"):
    st.text(user.email)
    st.button("Log out", on_click=sign_out)
init_state()
render_bottom_nav(current_page, PAGES)
try:
    current_page.run()
finally:
    autosave()
