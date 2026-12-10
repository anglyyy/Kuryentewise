"""KuryenteWise look: deep-blue stage, soft white app card, blue gradient banners, black text.
Inspired by smart-home dashboard UIs (rounded cards, pill chips, glossy blue banner)."""
import base64
from datetime import date
from html import escape
from inspect import signature

import streamlit as st

# Plotly charts gained the width argument after buttons and dataframes.
STRETCH = {"width": "stretch"} if "width" in signature(st.plotly_chart).parameters else {"use_container_width": True}

BLUE = "#2F80FF"
PALETTE = ["#2F80FF", "#0A0F1C", "#00C2FF", "#7FB2FF", "#1F4FB4", "#8FA3C4", "#5B6B85", "#0A3FA8"]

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
.kw-chip { display: inline-block; padding: 7px 16px; border-radius: 999px; background: #fff; color: #2F80FF; font-size: .72rem;
           letter-spacing: .14em; font-weight: 600; box-shadow: 0 6px 18px rgba(47,128,255,.15); }
.kw-brand { margin: 16px 0 4px; display: flex; align-items: center; flex-wrap: wrap; gap: 8px;
            font-size: clamp(2.6rem, 7vw, 5.4rem); line-height: 1.05; letter-spacing: -2px; color: #05070D; }
.kw-brand .k1 { font-weight: 300; }
.kw-brand img { height: clamp(38px, 6vw, 72px); filter: drop-shadow(0 8px 16px rgba(47,128,255,.45)); }
.kw-brand .k2 { font-weight: 800; color: #fff; padding: 0 .2em .06em; border-radius: .2em;
                background: linear-gradient(135deg, #1F5FE0, #4FB3FF); box-shadow: 0 14px 30px rgba(47,128,255,.45); }
.kw-lead { font-size: 1.2rem; font-weight: 300; color: #2A3550; max-width: 34ch; margin: 14px 0 18px; }
.kw-lead b { color: #2F80FF; font-weight: 700; }
.kw-pills { display: flex; gap: 10px; flex-wrap: wrap; }
.kw-pills span { padding: 9px 20px; border-radius: 999px; font-size: .88rem; font-weight: 600; }
.kw-pills .p1 { background: #05070D; color: #fff; }
.kw-pills .p2 { background: linear-gradient(135deg, #2F80FF, #4FB3FF); color: #fff; }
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
.kw-tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 14px; margin: 8px 0 18px; }
.kw-tile { background: #fff; border-radius: 22px; padding: 16px 18px; box-shadow: 0 10px 28px rgba(20,60,140,.10); }
.kw-tile .top { display: flex; justify-content: space-between; align-items: center; }
.kw-tile .nm { font-weight: 700; font-size: .98rem; color: #05070D; }
.kw-tile .on { font-size: .66rem; letter-spacing: .1em; font-weight: 700; color: #fff; background: #2F80FF; padding: 3px 10px; border-radius: 999px; }
.kw-tile .kw { font-size: 1.7rem; font-weight: 800; color: #2F80FF; letter-spacing: -1px; margin-top: 10px; }
.kw-tile .kw small { font-size: .75rem; font-weight: 600; color: #6C7A96; letter-spacing: 0; }
.kw-tile .ft { font-size: .8rem; color: #4A5876; margin-top: 2px; }
.kw-tile.top1 { background: linear-gradient(135deg, #1B5FE6, #4FB3FF); }
.kw-tile.top1 .nm, .kw-tile.top1 .kw, .kw-tile.top1 .kw small, .kw-tile.top1 .ft { color: #fff; }
.kw-tile.top1 .on { background: rgba(255,255,255,.28); }

/* inner page header */
.kw-page { margin: 0 0 14px; }
.kw-eyebrow { display: inline-block; color: #2F80FF; background: #fff; padding: 5px 14px; border-radius: 999px; letter-spacing: .2em;
              font-size: .68rem; font-weight: 700; box-shadow: 0 6px 16px rgba(47,128,255,.15); }
.kw-page h1 { margin: 10px 0 2px; font-weight: 300; font-size: clamp(2rem, 5vw, 3rem); letter-spacing: -1px; color: #05070D; }
.kw-page p { margin: 0; color: #4A5876; font-weight: 300; }
.kw-page .kw-line { width: 80px; height: 5px; border-radius: 5px; background: linear-gradient(90deg, #2F80FF, #7FD0FF); margin-top: 12px; }

/* metrics */
[data-testid="stMetric"] { background: #fff; border-radius: 20px; padding: 18px 20px; box-shadow: 0 10px 28px rgba(20,60,140,.10);
                           border-top: 4px solid #2F80FF; }
[data-testid="stMetricLabel"] { color: #6C7A96; text-transform: uppercase; letter-spacing: .1em; font-size: .7rem; }
[data-testid="stMetricValue"] { font-weight: 800; color: #05070D; font-size: 2rem; letter-spacing: -1px; }

/* buttons, forms, tables */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button { border-radius: 999px; border: 1px solid #CFE1FF; background: #fff; color: #05070D; font-weight: 600; }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: linear-gradient(135deg, #2F80FF, #4FB3FF); color: #fff; border: none; box-shadow: 0 10px 24px rgba(47,128,255,.4); }
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover { border-color: #2F80FF; color: #2F80FF; }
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
</style>
"""


def inject_css():
    st.markdown(_CSS, unsafe_allow_html=True)


def landing_hero(kwh=None, bill=None, rate=None, n_apps=0):
    """Split title on the left, glossy blue bill banner on the right (real numbers once data exists)."""
    live = kwh is not None and bill is not None
    kwh_t = f"{kwh:,.1f}" if live else "346.8"
    bill_t = f"PHP {bill:,.2f}" if live else "PHP 5,306.04"
    rate_t = f"{rate:,.2f}" if live and rate else "15.30"
    tag = "YOUR ESTIMATE" if live else "SAMPLE ESTIMATE"
    d = date.today()
    st.markdown(
        f'<div class="kw-hero"><div>'
        f'<span class="kw-chip">AI BILL PREDICTOR FOR FILIPINO HOMES</span>'
        f'<div class="kw-brand"><span class="k1">Kuryente</span><img src="{_uri(_BOLT)}" alt=""><span class="k2">Wise</span></div>'
        f'<div class="kw-lead">Know your bill <b>before</b> it arrives. Plan with AI, save every month.</div>'
        f'<div class="kw-pills"><span class="p1">Estimate</span><span class="p2">Predict</span><span class="p3">Save</span></div>'
        f'</div>'
        f'<div class="kw-banner"><div class="bt"><span>{tag}</span><i>{d:%b} {d.day}, {d.year}</i></div>'
        f'<div class="big">{bill_t}</div><div class="sub">estimated bill this month</div>'
        f'<div class="row"><div><b>{kwh_t} kWh</b>usage</div><div><b>PHP {rate_t}</b>per kWh</div>'
        f'<div><b>{n_apps if live else 6}</b>appliances</div></div></div>'
        f'</div>', unsafe_allow_html=True)


def feature_cards():
    st.markdown(
        '<div class="kw-cards">'
        '<div class="kw-card"><div class="ic">🧮</div><small>STEP 01</small><h3>Estimate</h3><p>Add your appliances and get an instant monthly bill.</p></div>'
        '<div class="kw-card blue"><div class="ic">🔮</div><small>STEP 02</small><h3>Predict</h3><p>ML forecast of next month from your bill history.</p></div>'
        '<div class="kw-card dark"><div class="ic">💡</div><small>STEP 03</small><h3>Save</h3><p>AI tips and a what-if simulator, in peso savings.</p></div>'
        '</div>', unsafe_allow_html=True)


def appliance_tiles(table):
    """Device-style tiles; the biggest consumer is highlighted in blue."""
    if table is None or len(table) == 0:
        return
    top_i = table["Cost (PHP)"].astype(float).idxmax()
    out = ['<div class="kw-tiles">']
    for i, r in table.iterrows():
        cls = "kw-tile top1" if i == top_i else "kw-tile"
        out.append(f'<div class="{cls}"><div class="top"><span class="nm">{escape(str(r["Appliance"]))}</span><span class="on">ON</span></div>'
                   f'<div class="kw">{float(r["kWh/month"]):,.1f} <small>kWh/mo</small></div>'
                   f'<div class="ft">{r["Watts"]} W x {r["Qty"]} &middot; {float(r["Hours/day"]):g} h/day &middot; PHP {float(r["Cost (PHP)"]):,.0f}</div></div>')
    out.append("</div>")
    st.markdown("".join(out), unsafe_allow_html=True)


def hero(title: str, subtitle: str = "", bolt: bool = True):
    st.markdown(f'<div class="kw-page"><span class="kw-eyebrow">KURYENTEWISE</span><h1>{title}</h1>'
                f'<p>{subtitle}</p><div class="kw-line"></div></div>', unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(colorway=PALETTE, template="plotly_white", paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Sora, sans-serif", color="#0A0F1C"),
                      margin=dict(l=10, r=10, t=50, b=10))
    return fig


# Scoped to the signed-out card so the household pages keep their existing theme.
_AUTH_CSS = """
<style>
.stApp:has(.st-key-kw_auth_card) {
  background: radial-gradient(ellipse at 60% 30%, #fff9, transparent 65%),
              linear-gradient(145deg, #f4f9ff 0%, #e4edff 55%, #f5faff 100%) !important;
  isolation: isolate;
}
.stApp:has(.st-key-kw_auth_card)::before,
.stApp:has(.st-key-kw_auth_card)::after {
  content: ""; position: fixed; pointer-events: none; border-radius: 50%; z-index: -1;
  border: 2px solid #ffffff99;
}
.stApp:has(.st-key-kw_auth_card)::before {
  width: clamp(260px, 36vw, 520px); height: clamp(260px, 36vw, 520px);
  top: -190px; left: -170px; filter: blur(3px);
  background: radial-gradient(circle at 35% 30%, #fff9, #c0d6ff99 65%, #77a7ff77);
  box-shadow: 18px 22px 70px #6c9eef38, inset -14px -14px 30px #8cb5ff50;
}
.stApp:has(.st-key-kw_auth_card)::after {
  width: clamp(220px, 28vw, 400px); height: clamp(220px, 28vw, 400px);
  bottom: 5vh; right: -180px; filter: blur(8px);
  background: linear-gradient(135deg, #ffffffaa, #91b7ff70);
  box-shadow: -15px 10px 65px #8ab5ff55;
}
.stApp:has(.st-key-kw_auth_card) [data-testid="stHeader"],
.stApp:has(.st-key-kw_auth_card) [data-testid="stToolbar"],
.stApp:has(.st-key-kw_auth_card) #MainMenu,
.stApp:has(.st-key-kw_auth_card) footer { display: none !important; }
.stApp:has(.st-key-kw_auth_card) [data-testid="stMainBlockContainer"],
.stApp:has(.st-key-kw_auth_card) .block-container {
  width: calc(100% - 32px) !important; max-width: 420px !important;
  margin: clamp(28px, 7vh, 70px) auto 24px !important; padding: 0 !important;
  background: transparent !important; box-shadow: none !important; border-radius: 0 !important;
}
.stApp .st-key-kw_auth_card {
  position: relative; padding: 26px 28px 28px; border-radius: 28px;
  background: linear-gradient(145deg, #ffffff99, #ffffff47);
  border: 1px solid #ffffffd9; backdrop-filter: blur(22px); -webkit-backdrop-filter: blur(22px);
  box-shadow: 0 20px 60px #3c65a320, inset 0 1px 0 #fff, 0 2px 5px #ffffff80;
}
.st-key-kw_auth_card [role="tablist"] {
  display: flex; gap: 4px; padding: 5px; border: 0; border-radius: 24px;
  background: #c4d6f333; box-shadow: inset 0 1px 4px #5678a212;
}
.st-key-kw_auth_card [role="tab"] {
  display: flex; flex: 1; justify-content: center; align-items: center; height: 36px; border: 0; border-radius: 20px;
  color: #627594 !important; transition: background .18s ease, box-shadow .18s ease;
}
.st-key-kw_auth_card [role="tab"][aria-selected="true"] {
  color: #235ed8 !important; background: #ffffffb8; box-shadow: 0 3px 10px #5377ac15;
}
.st-key-kw_auth_card [role="tab"] p { color: inherit !important; font-size: 13px; font-weight: 600; }
.st-key-kw_auth_card [data-baseweb="tab-highlight"],
.st-key-kw_auth_card [data-baseweb="tab-border"],
.st-key-kw_auth_card .react-aria-SelectionIndicator { display: none; }
.st-key-kw_auth_card [role="tabpanel"] { padding-top: 24px; }
.kw-auth-brand {
  width: 256px; max-width: 100%; margin: 0 auto 22px; padding: 20px 22px;
  background: linear-gradient(140deg, #ffffffc9, #d6e6ff70); border: 1px solid #ffffffdd;
  border-radius: 23px; box-shadow: 0 10px 22px #5a82bd1c, inset 0 2px 3px #fff;
}
.kw-auth-brand img { display: block; width: 100%; height: auto; }
.st-key-kw_auth_card h1.kw-auth-heading {
  color: #122140 !important; font-size: 30px !important; font-weight: 800;
  line-height: 1.2; letter-spacing: -1px; text-align: center; padding: 0; margin: 0 0 9px;
}
.st-key-kw_auth_card p.kw-auth-subtitle {
  color: #617597 !important; font-size: 10px; letter-spacing: 2.5px;
  text-align: center; margin: 0 0 22px;
}
.st-key-kw_auth_card [data-testid="stForm"] {
  background: transparent !important; box-shadow: none !important;
  border: 0 !important; padding: 0 !important; border-radius: 0;
}
.st-key-kw_auth_card [data-testid="stTextInput"] :is([data-baseweb="input"], [data-testid="stTextInputRootElement"]) {
  min-height: 52px; border-radius: 16px; padding-left: 10px;
  background: linear-gradient(135deg, #ffffff9c, #eef5ff88) !important;
  border: 1px solid #ffffffd9 !important; box-shadow: inset 0 1px 2px #fff, 0 5px 12px #668cba18;
  transition: border-color .16s ease, box-shadow .16s ease;
}
.st-key-kw_auth_card [data-testid="stTextInput"] [data-baseweb="base-input"] {
  background: transparent !important;
}
.st-key-kw_auth_card [data-testid="stTextInput"] :is([data-baseweb="input"], [data-testid="stTextInputRootElement"]):focus-within {
  border-color: #2F80FF !important; box-shadow: 0 0 0 3px #2f80ff1c, 0 6px 18px #2f80ff14;
}
.st-key-kw_auth_card [data-testid="stTextInput"] input { font-size: 13px; padding-left: 8px; }
.st-key-kw_auth_card [data-testid="stTextInput"] input::placeholder {
  color: #687d9d !important; -webkit-text-fill-color: #687d9d !important; opacity: 1;
}
.st-key-kw_auth_card [data-testid="stTextInput"] [data-testid="stIconMaterial"] { color: #6881a7 !important; }
.st-key-kw_auth_card [data-testid="stTextInput"] button { background: transparent !important; }
.st-key-kw_auth_card [data-testid="stFormSubmitButton"] button[kind^="primary"] {
  width: 100%; min-height: 50px; border-radius: 28px; margin-top: 4px;
  border: 1px solid #77b7ffcc; background: linear-gradient(110deg, #2F80FF 0%, #1B4FD8 100%);
  color: #fff !important; box-shadow: 0 8px 18px #2764dc42, inset 0 1px 2px #ffffff55;
}
.st-key-kw_auth_card [data-testid="stFormSubmitButton"] button[kind^="primary"]:hover {
  filter: brightness(1.06); box-shadow: 0 10px 24px #2764dc50;
}
.st-key-kw_auth_card [data-testid="stFormSubmitButton"] button[kind^="primary"] p {
  color: white !important; font-size: 15px; font-weight: 600;
}
.st-key-kw_auth_card button:focus-visible { outline: 2px solid #2F80FF; outline-offset: 3px; }
.st-key-kw_auth_options [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 8px; align-items: center; }
.st-key-kw_auth_options [data-testid="stColumn"] { width: calc(50% - 4px) !important; min-width: 0 !important; }
.st-key-kw_auth_options [data-testid="stCheckbox"] p { font-size: 11px; font-weight: 400; white-space: nowrap; }
.st-key-kw_auth_options [data-testid="stFormSubmitButton"] { text-align: right; }
.st-key-kw_auth_options [data-testid="stFormSubmitButton"] button {
  padding: 0; min-height: 28px; border: none; border-radius: 0;
  background: transparent; box-shadow: none;
}
.st-key-kw_auth_options [data-testid="stFormSubmitButton"] button p {
  color: #2362d8 !important; font-size: 11px; font-weight: 600; white-space: nowrap;
}
.st-key-kw_auth_card [data-testid="stButton"] button {
  border: none; background: transparent; box-shadow: none; color: #2362d8 !important;
}
.st-key-kw_auth_card [data-testid="stButton"] button p { color: #2362d8 !important; font-size: 12px; }
.st-key-kw_auth_card [data-testid="stAlert"] { font-size: 13px; background: #f0f6ffc9 !important; }
.stApp:has(.st-key-kw_auth_card) p.kw-auth-footer {
  margin: 4px auto 0; text-align: center; font-size: 10px; line-height: 1.7;
  color: #647b9e !important; letter-spacing: .2px;
}
@media (max-width: 480px) {
  .stApp:has(.st-key-kw_auth_card) [data-testid="stMainBlockContainer"],
  .stApp:has(.st-key-kw_auth_card) .block-container { margin-top: 24px !important; }
  .stApp .st-key-kw_auth_card { padding: 20px; }
  .kw-auth-brand { width: 238px; margin-bottom: 20px; }
  .st-key-kw_auth_card h1.kw-auth-heading { font-size: 28px !important; }
}
@media (prefers-reduced-motion: reduce) {
  .st-key-kw_auth_card * { transition: none !important; }
}
</style>
"""


def inject_auth_css():
    st.markdown(_AUTH_CSS, unsafe_allow_html=True)
