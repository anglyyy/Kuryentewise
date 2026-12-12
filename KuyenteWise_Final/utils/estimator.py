"""Appliance-based estimate: Monthly kWh = (watts x qty x hours/day x days) / 1000."""
import re

import pandas as pd


# A refrigerator compressor switches on and off, so it draws its rated watts only part
# of the time. 42% is an assumed typical share (the same one used in our household survey).
FRIDGE_DUTY_CYCLE = 0.42
_FRIDGE = re.compile(r"\b(ref|refs|fridge|fridges|refrigerator|refrigerators)\b", re.IGNORECASE)


def duty_cycle(name: str) -> float:
    return FRIDGE_DUTY_CYCLE if _FRIDGE.search(str(name)) else 1.0


def appliance_kwh(watts: float, qty: int, hours_per_day: float, days: int = 30, name: str = "") -> float:
    return (watts * qty * hours_per_day * days * duty_cycle(name)) / 1000.0


def build_table(appliances: list[dict], rate: float, days: int = 30) -> pd.DataFrame:
    rows = []
    for a in appliances:
        kwh = appliance_kwh(a["watts"], a["qty"], a["hours"], days, a["name"])
        rows.append({"Appliance": a["name"], "Watts": a["watts"], "Qty": a["qty"],
                     "Hours/day": a["hours"], "kWh/month": round(kwh, 2),
                     "Cost (PHP)": round(kwh * rate, 2)})
    return pd.DataFrame(rows)


def total_kwh(appliances: list[dict], days: int = 30) -> float:
    return sum(appliance_kwh(a["watts"], a["qty"], a["hours"], days, a["name"]) for a in appliances)
