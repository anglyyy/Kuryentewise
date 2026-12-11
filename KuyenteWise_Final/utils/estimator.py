"""Appliance-based estimate: Monthly kWh = (watts x qty x hours/day x days) / 1000."""
import pandas as pd


def appliance_kwh(watts: float, qty: int, hours_per_day: float, days: int = 30) -> float:
    return (watts * qty * hours_per_day * days) / 1000.0


def build_table(appliances: list[dict], rate: float, days: int = 30) -> pd.DataFrame:
    rows = []
    for a in appliances:
        kwh = appliance_kwh(a["watts"], a["qty"], a["hours"], days)
        rows.append({"Appliance": a["name"], "Watts": a["watts"], "Qty": a["qty"],
                     "Hours/day": a["hours"], "kWh/month": round(kwh, 2),
                     "Cost (PHP)": round(kwh * rate, 2)})
    return pd.DataFrame(rows)


def total_kwh(appliances: list[dict], days: int = 30) -> float:
    return sum(appliance_kwh(a["watts"], a["qty"], a["hours"], days) for a in appliances)
