"""Public estimator: add appliances one by one, see a picture card for each."""
import base64
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

from utils.appliances import COMMON_APPLIANCES, DEFAULT_RATE_PER_KWH
from utils.estimator import appliance_kwh, duty_cycle

IMG_DIR = Path(__file__).resolve().parent.parent / "assets" / "appliances"
IMAGES = {
    "Aircon (1.0 HP window)": "aircon_window.png",
    "Aircon (1.5 HP inverter)": "aircon_inverter.png",
    "Refrigerator": "refrigerator.png",
    "Electric fan (stand)": "fan_stand.png",
    "Ceiling fan": "ceiling_fan.png",
    "LED TV (32-43 in)": "led_tv.png",
    "Rice cooker": "rice_cooker.png",
    "Washing machine": "washing_machine.png",  # older saved and survey entries
    "Washing machine (without dryer)": "washing_machine.png",
    "Washing machine (with dryer)": "washing_machine_dryer.png",
    "Electric iron": "iron.png",
    "Water dispenser": "water_dispenser.png",
    "Laptop": "laptop.png",
    "Desktop computer": "desktop.png",
    "LED light bulb": "led_bulb.png",
    "Cellphone": "cellphone.png",
    "Microwave oven": "microwave.png",
    "Electric kettle": "kettle.png",
    "Induction cooker": "induction.png",
    "Water heater (shower)": "water_heater.png",
}
PER_ROW = 4
MAX_PICK = 5

CSS = """
<style>
/* Full screen: no blue sides */
.stApp, .stApp [data-testid="stAppViewContainer"] { background:#f3f8ff !important; }
.stApp [data-testid="stMainBlockContainer"], .stApp .block-container { max-width:100% !important; width:100% !important; margin:0 !important; border-radius:0 !important; box-shadow:none !important; }

.kw-section-title { text-align:center; font-size:1.8rem; font-weight:700; color:#0b4a8b; background:linear-gradient(180deg,#dceaff,#c7dcff); border-radius:22px; padding:1.5rem 1rem; margin:5rem 0 1rem; }
.kw-total { display:flex; align-items:center; justify-content:space-between; gap:1rem; flex-wrap:wrap; background:linear-gradient(120deg,#0f5cab,#1768dd); color:#fff; border-radius:22px; padding:1.1rem 1.5rem; box-shadow:0 16px 34px #1768dd40; margin:.6rem 0 1rem; }
.kw-total small { display:block; letter-spacing:.08em; font-size:.75rem; opacity:.9; }
.kw-total b { font-size:clamp(1.8rem,4vw,2.6rem); font-weight:800; line-height:1.15; }
.kw-total span { font-size:.9rem; opacity:.95; }
.kw-ap { text-align:center; }
.kw-ap-arch { height:190px; box-sizing:border-box; padding:22px 16px 12px; display:flex; align-items:center; justify-content:center; border-radius:999px 999px 28px 28px; background:linear-gradient(180deg,#e3eeff,#cfe1ff); }
.kw-ap-arch img { max-width:100%; max-height:100%; object-fit:contain; filter:drop-shadow(0 10px 12px #0a2d5c40); }
.kw-ap-arch .ph { font-size:3rem; }
.kw-ap h4 { margin:.6rem 0 .1rem; font-size:1rem; }
.kw-ap small { color:#4a5878; }
.kw-ap .price { font-weight:800; color:#0b4a8b; font-size:1.1rem; margin-top:.1rem; }
.kw-empty { background:#fff; border:1px dashed #b9d6ff; border-radius:22px; padding:1.6rem 1rem; text-align:center; color:#4a5878; margin:.6rem 0 1rem; }
.stApp .st-key-public_appliances, .stApp .st-key-public_rate { margin-top: 1.5rem; }
.stApp .st-key-public_add { margin: 1.5rem 0; }
</style>
"""


@lru_cache(maxsize=None)
def _image_uri(name: str) -> str:
    path = IMG_DIR / IMAGES.get(name, "")
    if name in IMAGES and path.exists():
        return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()
    return ""


def _remove(index: int) -> None:
    items = st.session_state.get("public_items", [])
    if 0 <= index < len(items):
        items.pop(index)


def _clear() -> None:
    st.session_state["public_items"] = []


def _hours_from_kwh(name: str, watts_key: str, hours_key: str, kwh_key: str) -> None:
    """A typed kWh changes the daily hours, so watts, hours and kWh always agree."""
    full_day = appliance_kwh(st.session_state[watts_key], 1, 24, name=name)
    st.session_state[hours_key] = min(24.0, 24.0 * st.session_state[kwh_key] / full_day)


def _card(name: str, qty: int, watts: int, hours: float, kwh: float, cost: float) -> str:
    uri = _image_uri(name)
    inner = f'<img src="{uri}" alt="{escape(name)}">' if uri else '<span class="ph">⚡</span>'
    return (
        f'<div class="kw-ap"><div class="kw-ap-arch">{inner}</div>'
        f"<h4>{escape(name)}</h4>"
        f"<small>{qty} × {watts:,} W · {round(hours, 2):g} h/day · {kwh:,.1f} kWh</small>"
        f'<div class="price">PHP {cost:,.2f}</div></div>'
    )


def render_estimator(open_auth) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    # Drop entries for appliances that are no longer in the list.
    items = [i for i in st.session_state.get("public_items", []) if i["name"] in COMMON_APPLIANCES]
    st.session_state["public_items"] = items

    st.markdown('<div class="kw-section-title">Try it now — no account needed</div>', unsafe_allow_html=True)
    top, rate_column = st.columns([4, 1])
    names = top.multiselect("Choose appliances (up to 5)", list(COMMON_APPLIANCES), default=[next(iter(COMMON_APPLIANCES))],
                            max_selections=MAX_PICK, key="public_appliances")
    rate = rate_column.number_input("Your PHP/kWh rate", min_value=1.0, max_value=100.0, value=float(DEFAULT_RATE_PER_KWH), step=0.1, key="public_rate")

    # One row per unit, so two aircons can have different watts, hours and kWh.
    picked = []
    for name in names:
        is_fridge = duty_cycle(name) < 1
        quantity = 1
        unit = 0
        while unit < quantity:
            columns = st.columns([2, 1, 1, 1, 1], vertical_alignment="bottom")
            if unit == 0:
                quantity = int(columns[1].number_input("How many?", min_value=1, max_value=20, value=1, key=f"public_qty_{name}"))
            columns[0].markdown(f"**{name}**" + (f" — unit {unit + 1}" if quantity > 1 else ""))
            watts_key, hours_key, kwh_key = (f"public_{field}_{name}_{unit}" for field in ("watts", "hours", "kwh"))
            watts = columns[2].number_input("Watts", min_value=1, max_value=10000,
                                            value=int(COMMON_APPLIANCES[name]), step=5, key=watts_key)
            st.session_state.setdefault(hours_key, 24.0 if is_fridge else 4.0)
            hours = columns[3].number_input("Hours plugged in daily" if is_fridge else "Hours used daily",
                                            min_value=0.0, max_value=24.0, step=0.5, key=hours_key)
            st.session_state[kwh_key] = float(appliance_kwh(watts, 1, hours, name=name))
            columns[4].number_input("kWh a month", min_value=0.0, step=1.0, format="%.1f", key=kwh_key,
                                    on_change=_hours_from_kwh, args=(name, watts_key, hours_key, kwh_key))
            picked.append({"name": name, "qty": 1, "watts": int(watts), "hours": float(hours)})
            unit += 1

    label = "Add appliances" if len(picked) > 1 else "Add appliance"
    if st.button(label, type="primary", icon=":material/add:", key="public_add", disabled=not picked):
        items.extend(picked)

    if not items:
        st.markdown('<div class="kw-empty">Add your first appliance to see your estimate.</div>', unsafe_allow_html=True)
        return

    rows = []
    for item in items:
        watts = item.get("watts", COMMON_APPLIANCES[item["name"]])
        kwh = appliance_kwh(watts, item["qty"], item["hours"], name=item["name"])
        rows.append((item, watts, kwh, kwh * rate))
    total_kwh = sum(r[2] for r in rows)
    total_cost = sum(r[3] for r in rows)

    st.markdown(
        f'<div class="kw-total"><div><small>ESTIMATED MONTHLY COST</small><b>PHP {total_cost:,.2f}</b></div>'
        f"<span>{len(rows)} appliance{'s' if len(rows) != 1 else ''} · {total_kwh:,.1f} kWh a month</span></div>",
        unsafe_allow_html=True,
    )

    for start in range(0, len(rows), PER_ROW):
        cols = st.columns(PER_ROW)
        for col, (index, (item, watts, kwh, cost)) in zip(cols, enumerate(rows[start:start + PER_ROW], start)):
            with col:
                st.markdown(_card(item["name"], item["qty"], watts, item["hours"], kwh, cost), unsafe_allow_html=True)
                st.button("Remove", key=f"public_rm_{index}", type="tertiary", icon=":material/close:", on_click=_remove, args=(index,), width="stretch")

    savable = [r for r in rows if duty_cycle(r[0]["name"]) >= 1]
    if savable:
        item, watts, _, _ = max(savable, key=lambda r: r[3])
        saved = appliance_kwh(watts, item["qty"], min(1.0, item["hours"])) * rate
        st.success(f"Use your {item['name'].lower()} one hour less per day and save about PHP {saved:,.2f} per month.")
    else:
        st.success("Keep it plugged in. Save by opening the door less, checking the door seal and not putting in hot food.")
    st.caption("Quick estimate from wattage and hours. Actual bills vary with appliance cycling and provider charges.")
    st.button("Clear all", key="public_clear", type="secondary", on_click=_clear)

    nudge, nudge_button = st.columns([3, 1.2], vertical_alignment="center")
    nudge.markdown(f"**That's PHP {total_cost * 12:,.0f} a year from these appliances.** Add your household to see the full picture.")
    with nudge_button:
        open_auth("Save my household", "estimate_cta", "signup", primary=False, full=True)