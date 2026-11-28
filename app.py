import os

import streamlit as st
from utils.state import init_state, profile_popover, auto_profile, autosave
from utils.theme import inject_css

st.set_page_config(page_title="KuryenteWise", page_icon="⚡", layout="wide")

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
for name in ("logo.png", "logo.svg"):
    LOGO = os.path.join(ASSETS, name)
    if os.path.exists(LOGO):
        st.logo(LOGO, size="large")   # logo sits at the left of the top menu bar
        break

PAGES = [
    st.Page("home.py", title="Home", icon="🏡", default=True),
    st.Page("pages/1_Bill_History_and_Prediction.py", title="Bill History & Prediction", icon="🔮"),
    st.Page("pages/2_Dashboard.py", title="Dashboard", icon="📊"),
    st.Page("pages/3_AI_Advisor.py", title="AI Advisor", icon="🤖"),
    st.Page("pages/4_What_If_Simulator.py", title="What If Simulator", icon="🎚️"),
    st.Page("pages/5_Report.py", title="Report", icon="📄"),
]
MENU_POSITION = "sidebar"   # "sidebar" = menu on the left with the logo on top, "top" = menu bar across the top
try:
    pg = st.navigation(PAGES, position=MENU_POSITION)
except TypeError:           # very old Streamlit: sidebar only
    pg = st.navigation(PAGES)

init_state()
inject_css()

# Space on the left and right of the white page card (change 50px to any number you like)
SIDE_GAP = 30
st.markdown(f"""
<style>
.stApp .block-container, .stApp .stMainBlockContainer, .stApp [data-testid="stMainBlockContainer"] {{
  margin-left: {SIDE_GAP}px !important; margin-right: {SIDE_GAP}px !important;
  width: calc(100% - {2 * SIDE_GAP}px) !important; max-width: calc(100% - {2 * SIDE_GAP}px) !important;
}}
@media (max-width: 700px) {{
  .stApp .block-container, .stApp .stMainBlockContainer, .stApp [data-testid="stMainBlockContainer"] {{
    margin-left: 10px !important; margin-right: 10px !important; width: calc(100% - 20px) !important; max-width: calc(100% - 20px) !important;
  }}
}}
/* hide the empty gap that style-only blocks would leave at the top of the page */
.stApp [data-testid="stElementContainer"]:has(style) {{ display: none !important; }}
</style>
""", unsafe_allow_html=True)

# Profile: False = no button (automatic profile code in the page link). True = show the "Profile" button.
SHOW_PROFILE_BUTTON = False
if SHOW_PROFILE_BUTTON:
    profile_popover()
else:
    auto_profile()
try:
    pg.run()
finally:
    autosave()         # saves any change made on the page that just ran