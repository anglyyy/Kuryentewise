"""Hero card: nav bar, centred headline, a photo in a blue arch that overlaps the title,
and staggered notes on both sides.

The two Streamlit buttons (keys "top_cta" and "hero_cta") are drawn by landing.py inside
st.container(key="hero_wrap"). The CSS below pins them onto this card, because a button
cannot live inside raw HTML. If you rename those keys, rename them here too.
"""
import base64
from pathlib import Path

import streamlit as st

_PHOTO = Path(__file__).resolve().parents[1] / "assets" / "hero.webp"  # transparent cut-out

_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&display=swap');

/* ---- pin the real Streamlit buttons onto the card ---- */
.st-key-hero_wrap{position:relative;gap:0 !important}
.st-key-hero_wrap .st-key-top_cta{position:absolute;top:20px;right:28px;z-index:6;width:auto !important}
.st-key-hero_wrap .st-key-hero_cta{position:absolute;left:calc(50% + 224px);bottom:26px;z-index:6;width:auto !important}

/* ---- card ---- */
.kw-arch{--overlap:26px;position:relative;overflow:hidden;border-radius:24px;background:#fff;box-shadow:0 20px 50px #0a2d5c1f;text-align:center;color:#0b2f57}
.kw-arch:before{content:"";position:absolute;left:-110px;bottom:-130px;width:340px;height:340px;border-radius:50%;background:#e6f1fd;z-index:0}
.kw-arch:after{content:"";position:absolute;left:70px;bottom:150px;width:110px;height:110px;border-radius:50%;background:#eef5fe;z-index:0}

/* ---- nav row inside the card ---- */
.kw-arch .nav{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;padding:20px 28px 0;position:relative;z-index:4;text-align:left}
.kw-arch .nav img{height:34px;display:block}
.kw-arch .links{display:flex;gap:26px;font-size:.85rem;font-weight:600}
.kw-arch .links a{color:#0b2f57 !important;text-decoration:none !important}
.kw-arch .links a:hover{color:#1a6cc0 !important}

/* ---- headline ---- */
.kw-arch .kick{margin-top:18px;color:#1a6cc0;font-weight:700;letter-spacing:.14em;font-size:.85rem;position:relative;z-index:2}
.kw-arch .title{font-family:'DM Serif Display',Georgia,serif;font-size:clamp(2rem,4.8vw,3.9rem);line-height:1.05;position:relative;z-index:1;padding:0 12px}

/* ---- three columns: note | photo | note ---- */
.kw-arch .body{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,360px) minmax(0,1fr);gap:18px;height:430px;margin-top:calc(var(--overlap) * -1);position:relative}
.kw-arch .fig{position:relative;height:100%;z-index:3}
.kw-arch .fig:before{content:"";position:absolute;left:0;right:0;bottom:0;top:42px;background:linear-gradient(#b8d8fa,#d9ebfd);border-radius:999px 999px 0 0}
.kw-arch .fig img{position:absolute;bottom:0;left:50%;transform:translateX(-50%);height:100%;max-width:none}
.kw-arch .note{position:relative;z-index:2;text-align:left;color:#5d6b80;font-size:.95rem;padding:0 26px}
.kw-arch .note.l{align-self:start;margin-top:72px}
.kw-arch .note.r{align-self:end;padding-bottom:84px}
.kw-arch .card{display:inline-block;margin-top:14px;background:#f3f8ff;border-radius:16px;padding:12px 18px;font-size:.78rem}
.kw-arch .card b{display:block;font-size:1.6rem;color:#0b4a8b}

/* ---- mobile ---- */
@media(max-width:760px){
.kw-arch{padding-bottom:78px}
.kw-arch:after{display:none}
.kw-arch .nav{grid-template-columns:1fr auto;padding:14px 14px 0}
.kw-arch .nav img{height:28px}
.kw-arch .links{display:none}
.kw-arch .body{display:flex;flex-direction:column;height:auto;gap:14px}
.kw-arch .fig{order:-1;width:min(300px,90%);height:340px;align-self:center}
.kw-arch .note.l,.kw-arch .note.r{align-self:auto;margin-top:0;padding:0 18px;text-align:center}
.st-key-hero_wrap .st-key-top_cta{top:10px;right:12px}
.st-key-hero_wrap .st-key-hero_cta{left:50%;transform:translateX(-50%);bottom:20px}
}
</style>"""


def hero_stage(bill, kwh, rate, label, title="Alamin ang bill bago ang bill.", logo_svg=""):
    photo = ""
    if _PHOTO.exists():
        data = base64.b64encode(_PHOTO.read_bytes()).decode()
        photo = f'<img src="data:image/webp;base64,{data}" alt="A woman surprised by her electricity bill">'
    logo = ""
    if logo_svg:
        svg = base64.b64encode(logo_svg.encode("utf-8")).decode()
        logo = f'<img src="data:image/svg+xml;base64,{svg}" alt="KuryenteWise">'

    st.markdown(_CSS, unsafe_allow_html=True)  # separate: the theme hides blocks holding styles
    # one unbroken string with no blank lines, so markdown keeps it as a single HTML block
    st.markdown(
        '<div class="kw-arch">'
        f'<div class="nav"><div>{logo}</div>'
        '<div class="links"><a href="#three-ways-it-helps">How it helps</a>'
        '<a href="#poke-around">Poke around</a>'
        '<a href="#free-to-try-account-to-keep">Account</a></div><div></div></div>'
        '<div class="kick">YOUR HOME, YOUR KURYENTE</div>'
        f'<div class="title">{title}</div>'
        '<div class="body">'
        '<div class="note l">Your aircon, ref, and rice cooker are quietly spending your pesos. '
        'See which one spends the most.'
        f'<br><span class="card">{label}<b>{bill}</b></span></div>'
        f'<div class="fig">{photo}</div>'
        '<div class="note r">Get a short list of habit changes, ranked by how many pesos each one saves.'
        f'<br><span class="card">A typical household<b>{kwh} kWh</b>at PHP {rate} per kWh</span></div>'
        '</div></div>',
        unsafe_allow_html=True,
    )