"""Page banner: the same rounded card as Bill History, with the text on the left and a picture on the right.

Usage: banner("Dashboard", "See appliance costs...", "banner_dashboard.jpg")
Leave `image` empty for a text-only banner (the Report page does this).
The pictures in assets/ are transparent cut-outs (WebP), so they sit directly on the banner colour.
"""
import base64
from html import escape
from pathlib import Path

import streamlit as st

_ASSETS = Path(__file__).resolve().parents[1] / "assets"

_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&display=swap');
.kw-pagebanner{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,var(--imgw,440px));align-items:center;background:linear-gradient(120deg,#e3eeff,#f7faff);border-radius:28px;overflow:hidden}
.kw-pagebanner.noimg{grid-template-columns:1fr}
.kw-pagebanner .txt{padding:2rem 2.2rem}
.stApp .kw-pagebanner .big{font-family:'DM Serif Display',Georgia,serif !important;font-size:clamp(2rem,4.5vw,3.4rem);line-height:1.1;color:#0b1b3a}
.kw-pagebanner p{margin:.8rem 0 0;color:#4a5878;font-size:1.05rem}
.kw-pagebanner img{width:100%;height:340px;object-fit:contain;object-position:center bottom;display:block}
@media(max-width:700px){.kw-pagebanner{grid-template-columns:1fr}.kw-pagebanner img{height:220px}}
</style>"""


def banner(title: str, subtitle: str = "", image: str = "", img_w: int = 440, alt: str = ""):
    photo = ""
    cls = "kw-pagebanner noimg"
    path = _ASSETS / image if image else None
    if path and path.exists():
        data = base64.b64encode(path.read_bytes()).decode()
        mime = "image/webp" if path.suffix.lower() == ".webp" else "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
        photo = f'<img src="data:{mime};base64,{data}" alt="{escape(alt or title)}">'
        cls = "kw-pagebanner"
    st.markdown(_CSS, unsafe_allow_html=True)  # separate call: the theme hides blocks that hold styles
    st.markdown(
        f'<div class="{cls}" style="--imgw:{int(img_w)}px"><div class="txt">'
        f'<div class="big">{escape(title)}</div><p>{escape(subtitle)}</p></div>{photo}</div>',
        unsafe_allow_html=True,
    )
