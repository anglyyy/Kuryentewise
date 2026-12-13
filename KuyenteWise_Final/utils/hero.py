"""Centred headline with a photo standing in a blue arch, short notes on both sides."""
import base64
from pathlib import Path

import streamlit as st

_PHOTO = Path(__file__).resolve().parents[1] / "assets" / "hero.webp"  # transparent cut-out

_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&display=swap');
.kw-arch{position:relative;overflow:hidden;border-radius:24px;background:#fff;box-shadow:0 20px 50px #0a2d5c1f;text-align:center;padding-top:30px;color:#0b2f57}
.kw-arch .kick{color:#1a6cc0;font-weight:700;letter-spacing:.14em;font-size:.85rem}
.kw-arch .title{font-family:'DM Serif Display',Georgia,serif;font-size:clamp(2.3rem,6vw,4.9rem);line-height:1.05;position:relative;z-index:2;padding:0 12px}
.kw-arch .body{display:grid;grid-template-columns:1fr minmax(0,360px) 1fr;gap:18px;align-items:center;height:430px;margin-top:6px}
.kw-arch .fig{position:relative;height:100%}
.kw-arch .fig:before{content:"";position:absolute;left:0;right:0;bottom:0;top:42px;background:linear-gradient(#b8d8fa,#d9ebfd);border-radius:999px 999px 0 0}
.kw-arch .fig img{position:absolute;bottom:0;left:50%;transform:translateX(-50%);height:100%;max-width:none}
.kw-arch .note{text-align:left;color:#5d6b80;font-size:.95rem;padding:0 26px}
.kw-arch .card{display:inline-block;margin-top:14px;background:#f3f8ff;border-radius:16px;padding:12px 18px;font-size:.78rem}
.kw-arch .card b{display:block;font-size:1.6rem;color:#0b4a8b}
@media(max-width:760px){.kw-arch .body{display:flex;flex-direction:column;height:auto;gap:14px}
.kw-arch .fig{order:-1;width:min(300px,90%);height:340px}.kw-arch .note{text-align:center;padding:0 18px 6px}}
</style>"""


def hero_stage(bill, kwh, rate, label):
    photo = ""
    if _PHOTO.exists():
        data = base64.b64encode(_PHOTO.read_bytes()).decode()
        photo = f'<img src="data:image/webp;base64,{data}" alt="A woman surprised by her electricity bill">'
    st.markdown(_CSS, unsafe_allow_html=True)  # separate: the theme hides blocks holding styles
    st.markdown(
        '<div class="kw-arch"><div class="kick">YOUR HOME, YOUR KURYENTE</div>'
        '<div class="title">No More Bill Shock</div><div class="body">'
        '<div class="note">See which appliance uses the most power and estimate next month’s bill before it arrives.'
        f'<br><span class="card">{label}<b>{bill}</b></span></div>'
        f'<div class="fig">{photo}</div>'
        '<div class="note">Find practical ways to save, ranked by how many pesos they could cut.'
        f'<br><span class="card">Usage<b>{kwh} kWh</b>at PHP {rate} per kWh</span></div>'
        '</div></div>', unsafe_allow_html=True)
