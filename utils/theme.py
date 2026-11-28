"""KuryenteWise look: deep-blue stage, soft white app card, blue gradient banners, black text.
Inspired by smart-home dashboard UIs (rounded cards, pill chips, glossy blue banner)."""
import base64
from datetime import date
from html import escape

import streamlit as st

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
  background: #F3F8FF; border-radius: 32px; margin: 4.8rem 50px 1rem 50px !important;
  width: calc(100% - 100px) !important; max-width: calc(100% - 100px) !important;
                   padding: 2.2rem 2.4rem 3rem !important; box-shadow: 0 30px 80px rgba(0,10,40,.45); }
[data-testid="stSidebar"] { background: #FFFFFF; border-right: none; }
[data-testid="stSidebarNav"] a { border-radius: 14px; }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: linear-gradient(135deg, #2F80FF, #4FB3FF); color: #fff !important; font-weight: 600;
                                                      box-shadow: 0 8px 20px rgba(47,128,255,.35); }
[data-testid="stSidebarNav"] a[aria-current="page"] span { color: #fff !important; }
[data-testid="stSidebarNav"] a:hover { background: #E6F0FF; }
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
[data-testid="stSidebar"] p, [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span:not([data-testid="stIconMaterial"]),
[data-testid="stSidebar"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: #0A1B3D !important; }
[data-testid="stSidebarNav"] a[aria-current="page"], [data-testid="stSidebarNav"] a[aria-current="page"] * { color: #FFFFFF !important; }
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