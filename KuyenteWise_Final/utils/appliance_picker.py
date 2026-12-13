"""Clickable appliance cards: click one to select it, then press Remove."""
from html import escape

import streamlit as st

from utils.estimator_ui import _image_uri

_CSS = """<style>
.st-key-kw_tilegrid { display: grid !important; gap: 14px;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); margin: 8px 0 18px; }
.st-key-kw_tilegrid > * { width: auto !important; min-width: 0; }
[class*="st-key-kwtile_"] { position: relative; height: 100%; gap: 0; }
.st-key-kw_tilegrid .kw-tile { height: 100%; box-sizing: border-box; }
/* an invisible button covers the whole card, so clicking anywhere selects it */
[class*="st-key-kwtile_"] [data-testid="stElementContainer"]:has(button) {
  position: absolute; inset: 0; z-index: 2; width: 100% !important; height: 100%; opacity: 0; }
[class*="st-key-kwtile_"] .stButton, [class*="st-key-kwtile_"] .stButton > button {
  width: 100% !important; height: 100% !important; cursor: pointer; }
[class*="st-key-kwtile_sel_"] .kw-tile { outline: 4px solid #e5484d; outline-offset: 1px; }
[class*="st-key-kwtile_"]:focus-within .kw-tile { box-shadow: 0 0 0 3px #7FB2FF; }
</style>"""


def _selected_index():
    """Position of the selected appliance, or None if nothing valid is selected."""
    picked = st.session_state.get("picked_appliance")
    apps = st.session_state["appliances"]
    if picked and picked[0] < len(apps) and apps[picked[0]] == picked[1]:
        return picked[0]
    return None


def _toggle(index):
    if _selected_index() == index:
        st.session_state["picked_appliance"] = None
    else:
        st.session_state["picked_appliance"] = (index, dict(st.session_state["appliances"][index]))


def _remove():
    index = _selected_index()
    if index is not None:
        del st.session_state["appliances"][index]
    st.session_state["picked_appliance"] = None


def heading_with_remove():
    """The "Your appliances" title with the Remove button beside it."""
    left, right = st.columns([4, 1], vertical_alignment="bottom")
    left.subheader("Your appliances")
    if st.session_state["appliances"]:
        right.button("Remove", icon=":material/delete:", key="remove_selected", on_click=_remove,
                     disabled=_selected_index() is None)


def appliance_picker(table):
    """Draw one clickable card per appliance; the biggest consumer is highlighted in blue."""
    st.markdown(_CSS, unsafe_allow_html=True)
    st.caption("Click an appliance to select it, then press Remove.")
    costs = table["Cost (PHP)"].astype(float).tolist()
    top = costs.index(max(costs))
    selected = _selected_index()
    with st.container(key="kw_tilegrid"):
        for i, (_, r) in enumerate(table.iterrows()):
            name = str(r["Appliance"])
            uri = _image_uri(name)
            pic = f'<img src="{uri}" alt="">' if uri else "<span>⚡</span>"
            cls = "kw-tile top1" if i == top else "kw-tile"
            key = f"kwtile_sel_{i}" if i == selected else f"kwtile_{i}"
            with st.container(key=key):
                st.markdown(
                    f'<div class="{cls}"><div class="pic">{pic}</div><div class="nm">{escape(name)}</div>'
                    f'<div class="kw">{float(r["kWh/month"]):,.1f} <small>kWh/mo</small></div>'
                    f'<div class="ft">PHP {float(r["Cost (PHP)"]):,.0f} a month</div>'
                    f'<div class="ft">{r["Watts"]} W x {r["Qty"]}, {float(r["Hours/day"]):g} h/day</div></div>',
                    unsafe_allow_html=True)
                st.button(f"Select {name}", key=f"kwpick_{i}", on_click=_toggle, args=(i,))
