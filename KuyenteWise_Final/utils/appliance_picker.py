"""Clickable appliance cards: click one to select it, then press Edit or Remove."""
from html import escape

import streamlit as st

from utils.catalog import price_line
from utils.estimator_ui import _image_uri

_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Raleway:wght@800&display=swap');
.stApp .kw-apps-title { font-family: 'Raleway', sans-serif !important;
  font-size: 1.8rem; font-weight: 800; text-transform: uppercase; margin: 0; }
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
[class*="st-key-kwtile_"]:has(button:focus-visible) .kw-tile { box-shadow: 0 0 0 3px #7FB2FF; }
/* Edit and Remove: same look as the Get started button */
.stApp .st-key-edit_selected button, .stApp .st-key-remove_selected button {
  background: linear-gradient(180deg, #4da3ef, #1a6cc0 52%, #0a4688) !important;
  border: 1px solid #ffffffa0 !important; border-radius: 999px !important;
  padding: .55rem 1.5rem !important; font-weight: 700 !important; opacity: 1 !important;
  box-shadow: inset 0 2px 3px #ffffffa0, 0 8px 20px #1a6cc030 !important; }
.stApp .st-key-edit_selected .stButton > button *, .stApp .st-key-remove_selected .stButton > button * {
  color: #fff !important; }
.stApp .st-key-edit_selected button:hover:enabled, .stApp .st-key-remove_selected button:hover:enabled {
  filter: brightness(1.08); }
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


@st.dialog("Edit appliance")
def _edit_dialog(index):
    item = st.session_state["appliances"][index]
    with st.form("edit_appliance"):
        name = st.text_input("Name", value=str(item["name"]))
        watts = st.number_input("Watts", min_value=0.0, value=float(item["watts"]))
        qty = st.number_input("Quantity", min_value=1, value=int(item["qty"]))
        hours = st.number_input("Hours/day", min_value=0.0, max_value=24.0, value=float(item["hours"]))
        saved = st.form_submit_button("Save changes", type="primary")
    if saved:
        if not name.strip() or watts <= 0:
            st.error("Enter a name and watts above 0.")
            return
        st.session_state["appliances"][index] = {
            **item, "name": name.strip(), "watts": watts, "qty": int(qty), "hours": hours}
        st.session_state["picked_appliance"] = None
        st.rerun()


def heading_with_remove():
    """The "Your appliances" title with the Edit and Remove buttons beside it."""
    left, middle, right = st.columns([4, 1, 1], vertical_alignment="bottom")
    left.markdown('<div class="kw-apps-title">Your appliances</div>', unsafe_allow_html=True)
    if st.session_state["appliances"]:
        index = _selected_index()
        if middle.button("Edit", icon=":material/edit:", key="edit_selected",
                         disabled=index is None, width="stretch"):
            _edit_dialog(index)
        right.button("Remove", icon=":material/delete:", key="remove_selected", on_click=_remove,
                     disabled=index is None, width="stretch")


def appliance_picker(table):
    """Draw one clickable card per appliance; the selected card is highlighted in blue."""
    st.markdown(_CSS, unsafe_allow_html=True)
    st.caption("Click an appliance to select it, then press Edit or Remove.")
    selected = _selected_index()
    with st.container(key="kw_tilegrid"):
        for i, (_, r) in enumerate(table.iterrows()):
            name = str(r["Appliance"])
            uri = _image_uri(name)
            pic = f'<img src="{uri}" alt="">' if uri else "<span>⚡</span>"
            cls = "kw-tile top1" if i == selected else "kw-tile"
            key = f"kwtile_sel_{i}" if i == selected else f"kwtile_{i}"
            with st.container(key=key):
                st.markdown(
                    f'<div class="{cls}"><div class="pic">{pic}</div><div class="nm">{escape(name)}</div>'
                    f'<div class="kw">{float(r["kWh/month"]):,.1f} <small>kWh/mo</small></div>'
                    f'<div class="ft">PHP {float(r["Cost (PHP)"]):,.0f} a month</div>'
                    f'<div class="ft">{float(r["Watts"]):g} W x {r["Qty"]}, {float(r["Hours/day"]):g} h/day</div>'
                    f'<div class="ft">{escape(price_line(name))}</div></div>',
                    unsafe_allow_html=True)
                st.button(f"Select {name}", key=f"kwpick_{i}", on_click=_toggle, args=(i,))


def center_title(text, caps=False):
    """Centered heading: Playfair Display, or bold all-caps Raleway when caps=True."""
    st.markdown(
        "<style>@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=Raleway:wght@800&display=swap');"
        ".stApp .kw-center-title { font-family: 'Playfair Display', serif !important;"
        " font-size: 2rem; font-weight: 700; text-align: center; margin: 1.4rem 0 0; }"
        ".stApp .kw-center-title.kw-caps { font-family: 'Raleway', sans-serif !important;"
        " font-size: 1.8rem; font-weight: 800; text-transform: uppercase; }</style>",
        unsafe_allow_html=True)
    cls = "kw-center-title kw-caps" if caps else "kw-center-title"
    st.markdown(f'<div class="{cls}">{escape(text)}</div>', unsafe_allow_html=True)