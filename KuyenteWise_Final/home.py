import streamlit as st
import pandas as pd

from utils.appliance_picker import appliance_picker, center_title, heading_with_remove
from utils.appliances import COMMON_APPLIANCES
from utils.estimator import appliance_kwh, build_table, duty_cycle, total_kwh
from utils.estimator_ui import _hours_from_kwh, _image_uri
from utils.state import load_demo
from utils.theme import STRETCH, summary_card, room
from utils.bulk_edit import totals, validate_appliances
from utils.state import import_guest_data

def _request_demo_confirmation():
    if st.session_state.get("appliances") or st.session_state.get("history"):
        st.session_state["confirm_demo"] = True
    else:
        load_demo()

def _unit_rows(name, qty, is_custom):
    """One row per unit, so different brands can have their own watts, hours and kWh."""
    for i in range(qty):
        watts_key, hours_key, kwh_key = (f"add_{field}_{name}_{i}" for field in ("watts", "hours", "kwh"))
        st.session_state.setdefault(watts_key, 0 if is_custom else int(COMMON_APPLIANCES[name]))
        st.session_state.setdefault(hours_key, 4.0)
        columns = st.columns([2, 1, 1, 1], vertical_alignment="bottom")
        columns[0].markdown(f"**{'Custom appliance' if is_custom else name}** — unit {i + 1}")
        watts = columns[1].number_input("Watts", min_value=0, max_value=10000, step=5, key=watts_key)
        hours = columns[2].number_input("Hours/day", min_value=0.0, max_value=24.0, step=0.5, key=hours_key)
        st.session_state[kwh_key] = float(appliance_kwh(watts, 1, hours, name=name))
        columns[3].number_input("kWh a month", min_value=0.0, step=1.0, format="%.1f", key=kwh_key,
                                disabled=not watts, on_change=_hours_from_kwh,
                                args=(name, watts_key, hours_key, kwh_key))


def _fill_typical_watts():
    """When another appliance is picked, show its typical watts (custom appliances start empty)."""
    name = st.session_state["add_name"]
    st.session_state["add_watts"] = 0 if name.startswith("Other") else int(COMMON_APPLIANCES[name])


def _add_appliance():
    """Runs when Add is pressed. Checks the inputs, saves the appliance, then clears the form."""
    s = st.session_state
    name = s["add_name"]
    is_custom = name.startswith("Other")
    custom = (s.get("add_custom") or "").strip()
    if is_custom and not custom:
        s["add_error"] = "Enter the appliance name in the Custom name box before adding."
        return
    qty = int(s["add_qty"])
    if qty == 1:
        units = [(int(s.get("add_watts") or 0), float(s["add_hours"]))]
    else:  # each unit has its own watts and hours
        units = [(int(s.get(f"add_watts_{name}_{i}") or 0), float(s.get(f"add_hours_{name}_{i}", 4.0)))
                 for i in range(qty)]
    if is_custom and not all(watts for watts, _ in units):
        s["add_error"] = "Enter the wattage for your custom appliance. Check its label or manual for the watts (W)."
        return
    for watts, hours in units:
        s["appliances"].append({
            "name": custom if is_custom else name,
            "watts": watts or COMMON_APPLIANCES[name],
            "qty": 1,
            "hours": hours,
        })
    for i in range(qty):
        for field in ("watts", "hours", "kwh"):
            s.pop(f"add_{field}_{name}_{i}", None)
    s["add_error"] = None
    s["just_added"] = qty
    s["add_name"] = list(COMMON_APPLIANCES)[0]
    s["add_custom"], s["add_watts"], s["add_qty"], s["add_hours"] = "", int(COMMON_APPLIANCES[s["add_name"]]), 1, 4.0


# Filled at the end of the page, so it always shows the latest rate and appliances.
with room("summary", "white"):
    summary = st.empty()

with room("add", "blue"):
    for key, default in (("add_watts", int(next(iter(COMMON_APPLIANCES.values())))), ("add_qty", 1), ("add_hours", 4.0)):
        st.session_state.setdefault(key, default)
    center_title("Add appliance")
    with st.container(key="add_card"):
        first = st.columns(2)
        name = first[0].selectbox("Appliance", list(COMMON_APPLIANCES) + ["Other (custom)"], key="add_name",
                                 on_change=_fill_typical_watts)
        is_custom = name.startswith("Other")
        # Always show the typical watts for the chosen appliance (even for a stale 0 from before),
        # and refill whenever the appliance changes. Custom appliances start empty.
        if st.session_state.get("_add_watts_for") != name:
            st.session_state["add_watts"] = 0 if is_custom else int(COMMON_APPLIANCES[name])
            st.session_state["_add_watts_for"] = name
        if is_custom:  # the name box only appears for "Other (custom)"
            first[1].text_input("Custom name (required for Other)", max_chars=50, key="add_custom",
                                placeholder="e.g. Electric griddle")
        qty = int(st.session_state["add_qty"])
        columns = st.columns(4, vertical_alignment="bottom")
        if qty == 1:
            columns[0].number_input(
                "Watts", min_value=0, max_value=10000, key="add_watts",
                help="Enter the watts from the label or manual." if is_custom
                else f"Typical is {COMMON_APPLIANCES[name]:,} W. Change it to match your appliance's label.")
        columns[1].number_input("Quantity", min_value=1, max_value=50, key="add_qty")
        if qty == 1:
            columns[2].number_input("Hours/day", min_value=0.0, max_value=24.0, step=0.5, key="add_hours")
            columns[3].button("Add", type="primary", on_click=_add_appliance, **STRETCH)
        else:
            _unit_rows(name, qty, is_custom)
            st.button("Add appliances", type="primary", on_click=_add_appliance, **STRETCH)
        if st.session_state.get("add_error"):
            st.error(st.session_state["add_error"])

def _recommendation(name):
    """One practical way to use less electricity for this appliance."""
    n = name.lower()
    if "aircon" in n:
        if "inverter" in n:
            return "Set it to 24–25°C, clean the filter every 2 weeks, and use a timer."
        return ("When you replace it, consider an **inverter split-type** of the right HP for your room. "
                "For now, set it to 24–25°C and clean the filter every 2 weeks.")
    if "refrigerator" in n:
        return "Consider an **inverter refrigerator**. Check the door seal and avoid leaving the door open."
    if "fan" in n:
        return "Turn it off when no one is in the room and keep the blades clean."
    if "bulb" in n or "light" in n:
        return "Use **LED bulbs** and switch them off when not needed."
    if "tv" in n:
        return "Lower the brightness and unplug it or switch off the power strip when not in use."
    if "washing" in n:
        return "Wash full loads and air-dry clothes when you can."
    if "rice cooker" in n:
        return "Unplug it after cooking instead of leaving it on warm."
    if "desktop" in n or "laptop" in n or "computer" in n:
        return "Turn on sleep mode. A **laptop** usually uses less than a desktop."
    if "heater" in n or "kettle" in n:
        return "Heat only the water you need and shorten the heating time."
    return "Use it for fewer hours and unplug it when not in use."


# The pop-up appears after Add when the estimated monthly total reaches this amount (PHP).
HIGH_BILL_PHP = 1000
# It also appears when the added appliance uses at least this many kWh in one hour.
HIGH_KWH_PER_HOUR = 0.7


def _best_time(name):
    """Better time to use an appliance, from earlier VECO advice on peak demand."""
    n = name.lower()
    if "refrigerator" in n:
        return "Keep it running. Do not switch it off routinely."
    if "aircon" in n:
        return "Use it efficiently and avoid unnecessary use from 12:00 noon to 3:00 p.m."
    if "rice cooker" in n:
        return "Cook before the peak period when practical. Keep-warm mode also uses electricity."
    if "water heater" in n:
        return "Heat water outside 9:00 a.m. to 6:00 p.m. if your routine allows."
    if any(word in n for word in ("oven", "stove", "induction")):
        return "Prefer early morning, evening or weekends."
    if any(word in n for word in ("washing", "dryer", "iron")):
        return "Before 9:00 a.m. or after 6:00 p.m."
    return "Use it before 9:00 a.m., after 6:00 p.m. or on weekends when practical."


def _price_for(name):
    """Estimated (not verified) price of the energy-saving option, or None."""
    n = name.lower()
    if "aircon" in n and "inverter" not in n:
        return ("Split-type inverter aircon, 1.0 HP: **PHP 18,999 – 29,600**\n\n"
                "Window inverter aircon, 0.75–1.0 HP (Kolin, LG): **PHP 20,946 – 29,700**")
    if "refrigerator" in n:
        return "Two-door inverter refrigerator: **PHP 15,993 – 18,995**"
    if "fan" in n:
        return "Stand or desk fan: **PHP 1,000 – 4,750**"
    return None


@st.dialog("High electricity use")
def _high_bill_popup(name, total_php, hour_kwh, hour_php):
    st.warning(f"{name} uses about {hour_kwh:.2f} kWh (PHP {hour_php:,.2f}) per hour. "
               f"All your appliances are estimated at PHP {total_php:,.0f} a month.")
    st.markdown(f"**Recommendation for {name}:** {_recommendation(name)}")
    st.markdown(f"**Better time to use:** {_best_time(name)}")
    st.caption("Peak-time advice earlier given by VECO, not cheaper billing hours. On 30 Sept 2026, NGCP said "
               "Visayas supply is tighter in the evening and asked consumers to move heavy tasks, such as ironing, "
               "to daytime. Never leave irons, dryers or ovens unattended.")
    price = _price_for(name)
    if price:
        st.markdown(price)
        st.caption("Estimate only, not verified. Check the store before buying.")
    if st.button("Got it", type="primary"):
        st.rerun()


# Name, picture and estimated price range (PHP) of each energy-saving option.
PRICE_OPTIONS = (
    ("Split-type inverter aircon, 1.0 HP", "Aircon (1.5 HP inverter)", "18,999 – 29,600"),
    ("Window inverter aircon, 0.75–1.0 HP (Kolin, LG)", "Aircon (1.0 HP window)", "20,946 – 29,700"),
    ("Stand or desk fan", "Electric fan (stand)", "1,000 – 4,750"),
    ("Two-door inverter refrigerator", "Refrigerator", "15,993 – 18,995"),
)


def _matching_options(names):
    """Only the price options that fit the appliances the user chose."""
    names = [n.lower() for n in names]
    wanted = {
        "Aircon": any("aircon" in n and "inverter" not in n for n in names),
        "Electric": any("fan" in n for n in names),
        "Refrigerator": any("refrigerator" in n for n in names),
    }
    return [option for option in PRICE_OPTIONS if wanted[option[1].split()[0]]]


def _price_cards(options):
    """The energy-saving options as cards, styled like the appliance cards."""
    cards = "".join(
        f'<div class="kw-tile"><div class="pic"><img src="{_image_uri(image)}" alt=""></div>'
        f'<div class="nm">{name}</div>'
        f'<div class="kw" style="font-size:1.25rem">PHP {price}</div>'
        f'<div class="ft">Estimated price</div></div>'
        for name, image, price in options)
    st.markdown(f'<div class="kw-tiles">{cards}</div>', unsafe_allow_html=True)


with room("list", "white"):
    apps = st.session_state["appliances"]
    if st.session_state.get("guest_import_pending"):
        st.info("Your guest appliances and bills are ready to import into this account.")
        if st.button("Import guest data", type="primary"):
            import_guest_data()
            st.rerun()
    heading_with_remove()
    if not apps:
        st.info("No appliances yet. Add one above, or load the demo data below.")
    else:
        tiles = st.container()
        live = totals(apps, float(st.session_state["rate"]))
        edit_df = pd.DataFrame([{"name": a["name"], "watts": a["watts"], "qty": a["qty"],
                                 "hours": a["hours"], "kWh/month": live[i]["kwh_month"],
                                 "PHP/month": live[i]["php_month"]} for i, a in enumerate(apps)])
        edited = st.data_editor(edit_df, key="bulk_appliance_editor", num_rows="fixed", hide_index=True,
            column_config={"name": st.column_config.TextColumn("Name", required=True),
                           "watts": st.column_config.NumberColumn("Watts", min_value=1, max_value=10000),
                           "qty": st.column_config.NumberColumn("Qty", min_value=1, max_value=99, step=1),
                           "hours": st.column_config.NumberColumn("Hours/day", min_value=0, max_value=24),
                           "kWh/month": st.column_config.NumberColumn("Estimated kWh/month", disabled=True),
                           "PHP/month": st.column_config.NumberColumn("Estimated PHP/month", disabled=True)},
            **STRETCH)
        candidate, errors = validate_appliances(edited[["name", "watts", "qty", "hours"]].to_dict("records"))
        if errors:
            for error in errors: st.error(error)
        else:
            candidate = [{**apps[i], **row} for i, row in enumerate(candidate)]
        if not errors and candidate != apps:
            st.session_state["appliances"] = candidate
            st.rerun()
        with st.container(border=True):
            st.markdown("**Recommendations to use less electricity**")
            for app_name in dict.fromkeys(a["name"] for a in apps):
                st.markdown(f"**{app_name}:** {_recommendation(app_name)}")
            options = _matching_options(a["name"] for a in apps)
            if options:
                st.markdown("**Estimated prices of energy-saving options**")
                _price_cards(options)
                st.caption("Estimate only, not verified. Check the store before buying.")

with room("rate", "blue"):
    center_title("Rate and data", caps=True)
    controls = st.columns([2, 1, 1], vertical_alignment="bottom")
    st.session_state["rate"] = controls[0].number_input(
        "Electricity rate (PHP per kWh)", min_value=1.0, max_value=100.0,
        value=float(st.session_state["rate"]), step=0.1,
    )
    controls[1].button("Load Demo Data", on_click=_request_demo_confirmation, **STRETCH)
    if controls[2].button("Clear All", **STRETCH):
        st.session_state["confirm_clear"] = True
    if st.session_state.get("confirm_demo"):
        st.warning("Demo data will replace your saved appliances, bills and rate. Continue?")
        replace, keep = st.columns(2)
        if replace.button("Yes, replace with demo data", type="primary"):
            load_demo()
            st.session_state["confirm_demo"] = False
            st.rerun()
        if keep.button("Keep my data"):
            st.session_state["confirm_demo"] = False
            st.rerun()
    if st.session_state.get("confirm_clear"):
        st.warning("Clear all appliances and bills from this account?")
        yes, no = st.columns(2)
        if yes.button("Yes, clear all", type="primary"):
            st.session_state["appliances"] = []
            st.session_state["history"] = []
            st.session_state["confirm_clear"] = False
            st.rerun()
        if no.button("Cancel"):
            st.session_state["confirm_clear"] = False
            st.rerun()

with room("data", "white"):
    if not apps:
        with summary:
            summary_card(0.0, st.session_state["rate"], 0, "None yet")
        st.stop()

    table = build_table(apps, st.session_state["rate"])
    with tiles:
        appliance_picker(table)
    with summary:
        summary_card(total_kwh(apps), st.session_state["rate"], len(apps),
                     table.sort_values("kWh/month").iloc[-1]["Appliance"])
    st.caption("Estimate uses 30 days. Bill = kWh × your rate. Add billed readings in History for forecasting.")

added = st.session_state.pop("just_added", None)
if added:
    rate = float(st.session_state["rate"])
    new_apps = st.session_state["appliances"][-added:]
    hour_kwh = sum(a["watts"] * a["qty"] * duty_cycle(a["name"]) for a in new_apps) / 1000
    monthly = sum(row["php_month"] for row in totals(st.session_state["appliances"], rate))
    if monthly >= HIGH_BILL_PHP or hour_kwh >= HIGH_KWH_PER_HOUR:
        _high_bill_popup(new_apps[0]["name"], monthly, hour_kwh, hour_kwh * rate)