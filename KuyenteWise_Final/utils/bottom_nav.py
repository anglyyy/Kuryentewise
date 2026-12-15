"""The six Streamlit destinations and their mobile navigation labels."""
import streamlit as st

from utils.theme import STRETCH

MENU = (
    ("home.py", "Home", "Home", "home"),
    ("views/1_Bill_History_and_Prediction.py", "Bill History & Prediction", "History", "history"),
    ("views/2_Dashboard.py", "Dashboard", "Dashboard", "dashboard"),
    ("views/3_AI_Advisor.py", "AI Advisor", "Advisor", "lightbulb"),
    ("views/4_What_If_Simulator.py", "What If Simulator", "What-If", "tune"),
    ("views/5_Report.py", "Report", "Report", "description"),
    ("views/6_Compare_Appliances.py", "Compare Appliances", "Compare", "compare_arrows"),
)


def build_pages():
    return [
        st.Page(path, title=title, default=(index == 0))
        for index, (path, title, _, _) in enumerate(MENU)
    ]


def render_bottom_nav(current_page, pages):
    st.markdown("""
<style>
.stApp .st-key-kw_bottom_nav {
    position: fixed; bottom: 0; left: 0; right: 0; z-index: 999;
    width: 100%; box-sizing: border-box; background: white;
    border-top: 1px solid #dce5ef; box-shadow: 0 -3px 18px #19365b12;
    padding-bottom: env(safe-area-inset-bottom, 0px);
}
    .st-key-kw_bottom_nav [data-testid="stHorizontalBlock"] {
    display: grid !important; grid-template-columns: repeat(7, minmax(0,1fr));
    gap: 0 !important; max-width: 700px; margin: 0 auto; width: 100%;
}
.st-key-kw_bottom_nav [data-testid="stColumn"] { min-width: 0 !important; width: 100% !important; }
.st-key-kw_bottom_nav [data-testid="stPageLink"] a {
    display: flex; flex-direction: column; justify-content: center; align-items: center;
    width: 100%; min-height: 60px; padding: 4px 0; gap: 2px; color: #657383;
}
.st-key-kw_bottom_nav [data-testid="stPageLink"] a * {color: inherit !important;}
.st-key-kw_bottom_nav [data-testid="stPageLink"] p {font-size:.75rem; line-height: 1.1; white-space: nowrap;}
.st-key-kw_bottom_nav .st-key-kw_active [data-testid="stPageLink"] a {color:#1a6cc0; background:#edf4ff;}
.stApp [data-testid="stMainBlockContainer"]:has(.st-key-kw_bottom_nav) {
    padding-bottom: calc(90px + env(safe-area-inset-bottom, 0px)) !important;
}
@media (max-width: 520px) {
 .st-key-kw_bottom_nav [data-testid="stPageLink"] a {min-height:54px;}
 .st-key-kw_bottom_nav [data-testid="stPageLink"] p {font-size:.64rem;}
 .st-key-kw_bottom_nav [data-testid="stIconMaterial"] {font-size:1.12rem;}
}
</style>""", unsafe_allow_html=True)
    with st.container(key="kw_bottom_nav"):
        for col, page, (_, _, label, icon) in zip(st.columns(7), pages, MENU):
            key = "kw_active" if page.url_path == current_page.url_path else f"kw_nav_{icon}"
            with col.container(key=key):
                st.page_link(page, label=label, icon=f":material/{icon}:", **STRETCH)
