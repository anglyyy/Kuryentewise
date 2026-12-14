"""KuryenteWise look: deep-blue stage, soft white app card, blue gradient banners, black text.
Inspired by smart-home dashboard UIs (rounded cards, pill chips, glossy blue banner)."""
import base64
from datetime import date
from html import escape
from inspect import signature
from pathlib import Path

import streamlit as st

from utils.estimator_ui import _image_uri

# Plotly charts gained the width argument after buttons and dataframes.
STRETCH = {"width": "stretch"} if "width" in signature(st.plotly_chart).parameters else {"use_container_width": True}

BLUE = "#1a6cc0"
PALETTE = ["#1a6cc0", "#0A0F1C", "#00C2FF", "#7FB2FF", "#1F4FB4", "#8FA3C4", "#5B6B85", "#0A3FA8"]

_BOLT = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 64"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
         '<stop offset="0" stop-color="#7FD0FF"/><stop offset="1" stop-color="#1F5FE0"/></linearGradient></defs>'
         '<polygon points="34,2 6,36 26,36 18,62 54,24 33,24 46,2" fill="url(#g)"/></svg>')


def _uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@200;300;400;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Sora', 'Segoe UI', sans-serif; }

/* deep blue stage behind a soft white app card */
.stApp { background: radial-gradient(900px 600px at 50% 0%, #3B9BFF 0%, #0B4FC2 38%, #061B45 100%); background-attachment: fixed; }
[data-testid="stHeader"] { background: #FFFFFF; box-shadow: 0 6px 24px rgba(0,10,40,.28); }
.stApp .block-container, .stApp .stMainBlockContainer, .stApp [data-testid="stMainBlockContainer"] {
  background: #F3F8FF; border-radius: 32px; margin: 4.8rem 30px 1rem !important;
  width: calc(100% - 60px) !important; max-width: calc(100% - 60px) !important;
                   padding: 2.2rem 2.4rem 3rem !important; box-shadow: 0 30px 80px rgba(0,10,40,.45); }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapseButton"], [data-testid="collapsedControl"] { display: none !important; }
.stApp [data-testid="stElementContainer"]:has(style) { display: none !important; }
@media (max-width: 700px) { .stApp .block-container, .stApp .stMainBlockContainer, .stApp [data-testid="stMainBlockContainer"] { border-radius: 20px; margin: 4.8rem 10px .6rem 10px !important; width: calc(100% - 20px) !important; max-width: calc(100% - 20px) !important; padding: 1.2rem 1rem 2rem !important; } }

/* ---------- landing ---------- */
.kw-hero { display: grid; grid-template-columns: 1.2fr 1fr; gap: 28px; align-items: center; padding: 6px 2px 4px; }
@media (max-width: 900px) { .kw-hero { grid-template-columns: 1fr; } }
.kw-chip { display: inline-block; padding: 7px 16px; border-radius: 999px; background: #fff; color: #1a6cc0; font-size: .72rem;
           letter-spacing: .14em; font-weight: 600; box-shadow: 0 6px 18px rgba(47,128,255,.15); }
.kw-brand { margin: 16px 0 4px; display: flex; align-items: center; flex-wrap: wrap; gap: 8px;
            font-size: clamp(2.6rem, 7vw, 5.4rem); line-height: 1.05; letter-spacing: -2px; color: #05070D; }
.kw-brand .k1 { font-weight: 300; }
.kw-brand img { height: clamp(38px, 6vw, 72px); filter: drop-shadow(0 8px 16px rgba(47,128,255,.45)); }
.kw-brand .k2 { font-weight: 800; color: #fff; padding: 0 .2em .06em; border-radius: .2em;
                background: linear-gradient(135deg, #1F5FE0, #4FB3FF); box-shadow: 0 14px 30px rgba(47,128,255,.45); }
.kw-lead { font-size: 1.2rem; font-weight: 300; color: #2A3550; max-width: 34ch; margin: 14px 0 18px; }
.kw-lead b { color: #1a6cc0; font-weight: 700; }
.kw-pills { display: flex; gap: 10px; flex-wrap: wrap; }
.kw-pills span { padding: 9px 20px; border-radius: 999px; font-size: .88rem; font-weight: 600; }
.kw-pills .p1 { background: #05070D; color: #fff; }
.kw-pills .p2 { background: linear-gradient(135deg, #1a6cc0, #4FB3FF); color: #fff; }
.kw-pills .p3 { background: #fff; color: #05070D; box-shadow: 0 6px 18px rgba(10,30,80,.12); }

/* glossy blue banner card (like the "kWh synced" banner) */
.kw-banner { position: relative; overflow: hidden; border-radius: 26px; padding: 22px 24px 24px; color: #fff;
             background: linear-gradient(135deg, #1B5FE6 0%, #3AA0FF 60%, #7FD0FF 100%);
             box-shadow: 0 24px 50px rgba(47,128,255,.45); }
.kw-banner::before { content: ""; position: absolute; right: -50px; top: -60px; width: 220px; height: 220px; border-radius: 50%;
                     background: rgba(255,255,255,.18); }
.kw-banner::after { content: ""; position: absolute; right: 40px; bottom: -80px; width: 180px; height: 180px; border-radius: 50%;
                    background: rgba(255,255,255,.10); }
.kw-banner .bt { display: flex; justify-content: space-between; align-items: center; position: relative; z-index: 1; }
.kw-banner .bt span { font-size: .72rem; letter-spacing: .16em; opacity: .9; }
.kw-banner .bt i { font-style: normal; font-size: .72rem; background: rgba(255,255,255,.25); padding: 4px 12px; border-radius: 999px; }
.kw-banner .big { position: relative; z-index: 1; font-size: 2.7rem; font-weight: 800; letter-spacing: -1.5px; margin: 8px 0 2px; }
.kw-banner .sub { position: relative; z-index: 1; font-size: .9rem; opacity: .95; }
.kw-banner .row { position: relative; z-index: 1; display: flex; gap: 10px; margin-top: 16px; flex-wrap: wrap; }
.kw-banner .row div { background: rgba(255,255,255,.2); border-radius: 14px; padding: 8px 14px; font-size: .8rem; }
.kw-banner .row b { display: block; font-size: 1.05rem; }

/* feature tiles */
.kw-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin: 22px 0 8px; }
.kw-card { background: #fff; border-radius: 22px; padding: 20px 22px 24px; box-shadow: 0 10px 30px rgba(20,60,140,.10); }
.kw-card .ic { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; font-size: 1.3rem;
               background: linear-gradient(135deg, #DCEBFF, #fff); box-shadow: inset 0 0 0 1px #CFE1FF; }
.kw-card small { display: block; margin-top: 12px; letter-spacing: .16em; font-size: .68rem; font-weight: 600; color: #6C7A96; }
.kw-card h3 { margin: 4px 0 4px; font-size: 1.45rem; font-weight: 700; letter-spacing: -.5px; color: #05070D; }
.kw-card p { margin: 0; font-size: .92rem; color: #4A5876; font-weight: 300; }
.kw-card.dark { background: #05070D; } .kw-card.dark h3 { color: #fff; } .kw-card.dark p { color: #B8C4D6; }
.kw-card.dark small { color: #7FB2FF; } .kw-card.dark .ic { background: #14213D; box-shadow: none; }
.kw-card.blue { background: linear-gradient(135deg, #1B5FE6, #4FB3FF); } .kw-card.blue h3, .kw-card.blue p { color: #fff; }
.kw-card.blue small { color: #DCEBFF; } .kw-card.blue .ic { background: rgba(255,255,255,.25); box-shadow: none; }

/* appliance "device" tiles */
.kw-tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 14px; margin: 8px 0 18px; }
.kw-tile { background: #fff; border-radius: 22px; padding: 16px 18px; box-shadow: 0 10px 28px rgba(20,60,140,.10); }
.kw-tile .pic { height: 92px; display: grid; place-items: center; margin-bottom: 10px; border-radius: 14px; background: #eef5ff; font-size: 2rem; }
.kw-tile .pic img { max-height: 80px; max-width: 80%; object-fit: contain; }
.kw-tile .nm { font-weight: 700; font-size: .98rem; color: #05070D; }
.kw-tile .on { font-size: .66rem; letter-spacing: .1em; font-weight: 700; color: #fff; background: #1a6cc0; padding: 3px 10px; border-radius: 999px; }
.kw-tile .kw { font-size: 1.7rem; font-weight: 800; color: #1a6cc0; letter-spacing: -1px; margin-top: 10px; }
.kw-tile .kw small { font-size: .75rem; font-weight: 600; color: #6C7A96; letter-spacing: 0; }
.kw-tile .ft { font-size: .8rem; color: #4A5876; margin-top: 2px; }
.kw-tile.top1 { background: linear-gradient(135deg, #1B5FE6, #4FB3FF); }
.kw-tile.top1 .nm, .kw-tile.top1 .kw, .kw-tile.top1 .kw small, .kw-tile.top1 .ft { color: #fff; }
.kw-tile.top1 .on { background: rgba(255,255,255,.28); }

/* inner page header */
.kw-page { margin: 0 0 14px; }
.kw-eyebrow { display: inline-block; color: #1a6cc0; background: #fff; padding: 5px 14px; border-radius: 999px; letter-spacing: .2em;
              font-size: .68rem; font-weight: 700; box-shadow: 0 6px 16px rgba(47,128,255,.15); }
.kw-page h1 { margin: 10px 0 2px; font-weight: 300; font-size: clamp(2rem, 5vw, 3rem); letter-spacing: -1px; color: #05070D; }
.kw-page p { margin: 0; color: #4A5876; font-weight: 300; }
.kw-page .kw-line { width: 80px; height: 5px; border-radius: 5px; background: linear-gradient(90deg, #1a6cc0, #7FD0FF); margin-top: 12px; }

/* metrics */
[data-testid="stMetric"] { background: #fff; border-radius: 20px; padding: 18px 20px; box-shadow: 0 10px 28px rgba(20,60,140,.10);
                           border-top: 4px solid #1a6cc0; }
[data-testid="stMetricLabel"] { color: #6C7A96; text-transform: uppercase; letter-spacing: .1em; font-size: .7rem; }
[data-testid="stMetricValue"] { font-weight: 800; color: #05070D; font-size: 2rem; letter-spacing: -1px; }

/* buttons, forms, tables */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button { border-radius: 999px; border: 1px solid #CFE1FF; background: #fff; color: #05070D; font-weight: 600; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: linear-gradient(135deg, #1a6cc0, #4FB3FF); color: #fff; border: none; box-shadow: 0 10px 24px rgba(47,128,255,.4); }
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover { border-color: #1a6cc0; color: #1a6cc0; }
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover { color: #fff; filter: brightness(1.06); }
[data-testid="stForm"] { background: #fff; border: none; border-radius: 22px; box-shadow: 0 10px 28px rgba(20,60,140,.10); }
[data-testid="stDataFrame"] { border-radius: 16px; overflow: hidden; box-shadow: 0 10px 28px rgba(20,60,140,.10); }
[data-testid="stAlert"] { border-radius: 16px; }
h2, h3 { font-weight: 700; color: #05070D; letter-spacing: -.5px; }

/* ---------- make every text readable: black / dark blue on light surfaces ---------- */
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *, label, label p { color: #0A1B3D !important; font-weight: 600; }
[data-testid="stMarkdownContainer"] > p, [data-testid="stMarkdownContainer"] > ul, [data-testid="stMarkdownContainer"] > ol,
[data-testid="stMarkdownContainer"] > h1, [data-testid="stMarkdownContainer"] > h2, [data-testid="stMarkdownContainer"] > h3,
[data-testid="stMarkdownContainer"] > h4, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: #0A1B3D !important; }
[data-testid="stHeading"], [data-testid="stHeading"] * { color: #05070D !important; }
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * { color: #4A5876 !important; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { color: #05070D !important; }
[data-testid="stMetricDelta"], [data-testid="stMetricDelta"] * { font-weight: 600; }

/* inputs, dropdowns, number boxes: white with dark text */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  background: #FFFFFF !important; border-color: #CFE1FF !important; }
[data-baseweb="input"] input, [data-baseweb="base-input"] input, [data-baseweb="select"] *, textarea, input {
  color: #05070D !important; -webkit-text-fill-color: #05070D !important; }
[data-baseweb="input"] button { background: #E6F0FF !important; }
[data-baseweb="input"] button svg, [data-baseweb="select"] svg { fill: #0A1B3D !important; color: #0A1B3D !important; }
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"] { background: #FFFFFF !important; color: #05070D !important; }
[data-baseweb="popover"] li:hover { background: #E6F0FF !important; }
[data-baseweb="radio"] *, [data-baseweb="checkbox"] * { color: #0A1B3D !important; }
[data-testid="stSliderThumbValue"], [data-testid="stTickBarMin"], [data-testid="stTickBarMax"] { color: #0A1B3D !important; }

/* info / success / warning boxes, expanders, chat */
[data-testid="stAlert"] { background: #E6F0FF !important; border: 1px solid #CFE1FF; }
[data-testid="stAlert"], [data-testid="stAlert"] * { color: #0A2A66 !important; }
[data-testid="stExpander"] { background: #fff; border-radius: 16px; border: 1px solid #CFE1FF; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color: #0A1B3D !important; }
[data-testid="stChatMessage"] { background: #fff; border-radius: 16px; }
[data-testid="stChatMessage"] * { color: #0A1B3D !important; }

/* buttons */
.stButton > button:not([kind="primary"]), .stButton > button:not([kind="primary"]) *,
.stDownloadButton > button:not([kind="primary"]), .stDownloadButton > button:not([kind="primary"]) *,
.stFormSubmitButton > button:not([kind="primary"]), .stFormSubmitButton > button:not([kind="primary"]) * { color: #05070D !important; }
.stButton > button[kind="primary"] *, .stDownloadButton > button[kind="primary"] *, .stFormSubmitButton > button[kind="primary"] * { color: #FFFFFF !important; }

/* ---------- spacing and layout ---------- */
.stApp .block-container, .stApp .stMainBlockContainer, .stApp [data-testid="stMainBlockContainer"] {
  margin: 4.4rem auto 1rem !important; max-width: min(1180px, calc(100% - 32px)) !important;
  width: calc(100% - 32px) !important; padding: 1.4rem 2rem 2.5rem !important; }
/* the hidden sign-in helper must not leave an empty gap */
.stApp [data-testid="stElementContainer"]:has(iframe[title*="kw_token_store"]) { position: absolute; height: 0; opacity: 0; }
[data-testid="stHeaderActionElements"] { display: none; }
.stApp h3 { padding-top: 1.4rem; font-size: 1.35rem; }
.stApp [data-testid="stForm"] { padding: 1.2rem 1.3rem; }
.stApp .st-key-add_card { background: #fff; border-radius: 22px; box-shadow: 0 10px 28px rgba(20,60,140,.10); padding: 1.2rem 1.3rem; }
.stApp .kw-page h1 { margin: 0; padding: 0; font-weight: 700; font-size: clamp(1.7rem, 4vw, 2.3rem); }
.stApp .kw-page p { margin: 4px 0 0; color: #3d4a66; font-weight: 400; }
.stApp .kw-page .kw-line { display: none; }
.stApp [data-testid="stBaseButton-primaryFormSubmit"] { background: linear-gradient(135deg, #1a6cc0, #3d96e8); border: none; }
.stApp [data-testid="stBaseButton-primaryFormSubmit"], .stApp [data-testid="stBaseButton-primaryFormSubmit"] * { color: #fff !important; }
.st-key-kw_top { padding-bottom: .4rem; border-bottom: 1px solid #dce8fa; }

/* ---------- home summary card ---------- */
.kw-summary { position: relative; overflow: hidden; display: flex; min-height: 220px; border-radius: 26px; color: #fff;
  background: linear-gradient(120deg, #0B3C8F 0%, #1a6cc0 60%, #4FB3FF 100%); box-shadow: 0 20px 40px #1a6cc040; }
.kw-summary .txt { padding: 1.6rem 1.8rem; flex: 1; min-width: 0; position: relative; z-index: 1; }
.kw-summary .lbl { font-size: .95rem; opacity: .9; }
.kw-summary .amt { font-size: clamp(2.2rem, 6vw, 3.6rem); font-weight: 800; line-height: 1.15; letter-spacing: -1px; }
.kw-summary .facts { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 1rem; }
.kw-summary .facts div { background: #ffffff24; border-radius: 14px; padding: .55rem .9rem; font-size: .8rem; }
.kw-summary .facts b { display: block; font-size: 1.05rem; }
.kw-summary .pic { width: 260px; position: relative; flex: none; }
.kw-summary .pic::before { content: ""; position: absolute; inset: 24px 24px 0; border-radius: 999px 999px 0 0; background: #cfe4fd; }
.kw-summary .pic img { position: absolute; bottom: 0; left: 50%; transform: translateX(-50%); height: 96%; max-width: none; }
@media (max-width: 700px) {
  .stApp .block-container, .stApp .stMainBlockContainer, .stApp [data-testid="stMainBlockContainer"] {
    width: calc(100% - 16px) !important; max-width: calc(100% - 16px) !important; padding: 1rem .9rem 2rem !important; }
  .kw-summary .pic { display: none; } .kw-summary .txt { padding: 1.2rem; }
}

/* ---------- full width on every page, same as the landing page ---------- */
.stApp [data-testid="stHeader"] { display: none !important; }
.stApp { background: #f3f8ff; }
.stApp .block-container, .stApp .stMainBlockContainer, .stApp [data-testid="stMainBlockContainer"] {
  margin: 0 !important; width: 100% !important; max-width: 100% !important;
  background: transparent; border-radius: 0; box-shadow: none; box-sizing: border-box;
  padding: 0 0 7rem !important; }
/* rooms: full-width sections like the landing page */
.stApp [data-testid="stMainBlockContainer"]:has(.st-key-kw_top) > [data-testid="stVerticalBlock"] { gap: 0 !important; }
.stApp .st-key-kw_top, .stApp [class*="st-key-sec_"] { box-sizing: border-box; width: 100% !important;
  padding: 2.5rem max(1rem, calc((100% - 1150px) / 2)) !important; }
.stApp .st-key-kw_top { background: #fff; padding-top: 1rem !important; padding-bottom: .8rem !important; }
.stApp [class*="st-key-sec_white_"] { background: #fff; }
.stApp [class*="st-key-sec_blue_"] { background: #e3eeff; }
</style>
"""


def room(name: str, tone: str = "white"):
    """A full-width section; tone is "white" or "blue"."""
    return st.container(key=f"sec_{tone}_{name}")


def inject_css():
    st.markdown(_CSS, unsafe_allow_html=True)


def summary_card(kwh, rate, n_apps, biggest):
    """The signed-in home page's answer first: this month's estimated bill."""
    photo = Path(__file__).resolve().parents[1] / "assets" / "hero.webp"
    pic = ""
    if photo.exists():
        pic = f'<div class="pic"><img src="data:image/webp;base64,{base64.b64encode(photo.read_bytes()).decode()}" alt=""></div>'
    st.markdown(
        '<div class="kw-summary"><div class="txt"><div class="lbl">Your estimated monthly bill</div>'
        f'<div class="amt">PHP {kwh * rate:,.2f}</div><div class="facts">'
        f'<div>Usage<b>{kwh:,.1f} kWh</b></div><div>Appliances<b>{n_apps}</b></div>'
        f'<div>Biggest consumer<b>{escape(biggest)}</b></div></div></div>{pic}</div>', unsafe_allow_html=True)


def appliance_tiles(table):
    """Device-style tiles with the appliance picture; the biggest consumer is highlighted in blue."""
    if table is None or len(table) == 0:
        return
    top_i = table["Cost (PHP)"].astype(float).idxmax()
    out = ['<div class="kw-tiles">']
    for i, r in table.iterrows():
        cls = "kw-tile top1" if i == top_i else "kw-tile"
        uri = _image_uri(str(r["Appliance"]))
        pic = f'<img src="{uri}" alt="">' if uri else "<span>⚡</span>"
        out.append(f'<div class="{cls}"><div class="pic">{pic}</div><div class="nm">{escape(str(r["Appliance"]))}</div>'
                   f'<div class="kw">{float(r["kWh/month"]):,.1f} <small>kWh/mo</small></div>'
                   f'<div class="ft">PHP {float(r["Cost (PHP)"]):,.0f} a month</div>'
                   f'<div class="ft">{r["Watts"]} W x {r["Qty"]}, {float(r["Hours/day"]):g} h/day</div></div>')
    out.append("</div>")
    st.markdown("".join(out), unsafe_allow_html=True)


def hero(title: str, subtitle: str = "", bolt: bool = True):
    st.markdown(f'<div class="kw-page"><h1>{title}</h1>'
                f'<p>{subtitle}</p><div class="kw-line"></div></div>', unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(colorway=PALETTE, template="plotly_white", paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Sora, sans-serif", color="#0A0F1C"),
                      margin=dict(l=10, r=10, t=50, b=10))
    return fig