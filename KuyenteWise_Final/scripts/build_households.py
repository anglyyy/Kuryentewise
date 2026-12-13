"""Turn the interview workbook (KuryenteWise_real_household_data.xlsx) into tidy CSVs.

Output (data/households/):
  households.csv           one row per household: data type, rate, quality, estimate vs actual
  household_appliances.csv one row per appliance per household (watts, qty, hours, duty cycle)
  household_bills.csv      one row per billing period (days, kWh, PHP)
Quality flags are kept so the model can weigh or exclude weak rows (assumed readings,
rates copied from another household, interview-only data with no photo proof).
"""
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

OUT = Path(__file__).resolve().parents[1] / "data" / "households"
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def period_end_month(text):
    """'Aug 10 - Sep 10, 2026' / 'September 2026' -> (year, month) of the period end."""
    t = str(text).lower()
    found = re.findall(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", t)
    year = re.search(r"(20\d\d)", t)
    return (int(year.group(1)) if year else 2026), MONTHS[found[-1]] if found else None


def parse_household_sheet(name, ws):
    data = rows(ws)
    appliances, bills = [], []
    mode = None
    for r in data:
        first = str(r[0] or "").strip()
        if first == "Appliance":
            mode = "app"; continue
        if first == "Billing period":
            mode = "bill"; continue
        if first in ("Total", "Average", "") and mode == "app" and first == "Total":
            mode = None; continue
        if mode == "app" and first and is_num(r[1]):
            appliances.append({"name": first, "watts": r[1], "qty": r[2], "hours": r[3], "duty_cycle": r[4]})
        elif mode == "bill" and first and first != "Average" and is_num(r[1]):
            bills.append({"period": first, "bill_php": r[1], "kwh": r[2], "php_per_kwh": r[3],
                          "source_note": str(r[-1] if r[-1] else r[4] if len(r) > 4 else "")})
        elif mode == "bill" and first == "Average":
            mode = None
    return appliances, bills


def main(path):
    wb = load_workbook(path, data_only=True)
    OUT.mkdir(parents=True, exist_ok=True)
    H, A, B = [], [], []

    # ---- main household (VECO bills) ----
    main_app = [r for r in rows(wb["Appliance Estimate"])[1:] if r[0] and is_num(r[1])]
    for r in main_app:
        A.append({"household_id": "Main household", "appliance": r[0], "watts": r[1], "qty": r[2], "hours_per_day": r[3], "duty_cycle": r[4]})
    for r in rows(wb["Bills"])[1:]:
        if r[0] and is_num(r[5]) and r[0] != "Average":
            y, m = period_end_month(r[0])
            B.append({"household_id": "Main household", "year": y, "month": m, "days": r[2], "kwh": r[5],
                      "bill_php": r[6], "php_per_kwh": r[8], "source": "veco_bill"})
    for r in rows(wb["Monthly kWh"])[1:]:
        if is_num(r[0]) and is_num(r[1]) and is_num(r[2]) and "actual" not in str(r[3]).lower():
            B.append({"household_id": "Main household", "year": int(r[0]), "month": int(r[1]), "days": 30, "kwh": r[2],
                      "bill_php": None, "php_per_kwh": None, "source": "bill_chart_estimate"})

    # ---- households 1-11 (one sheet each) ----
    for ws in wb.worksheets:
        m = re.match(r"Household (\d+)\b", ws.title)
        if not m or int(m.group(1)) > 11:
            continue
        hid = f"Household {m.group(1)}"
        apps, bills = parse_household_sheet(hid, ws)
        for a in apps:
            A.append({"household_id": hid, "appliance": a["name"], "watts": a["watts"], "qty": a["qty"],
                      "hours_per_day": a["hours"], "duty_cycle": a["duty_cycle"]})
        src = "derived_from_peso" if int(m.group(1)) <= 5 else "interview_meter_reading"
        for b in bills:
            y, mo = period_end_month(b["period"])
            days = 30  # billing dates were only given for some tenants; one month assumed
            B.append({"household_id": hid, "year": y, "month": mo, "days": days, "kwh": b["kwh"], "bill_php": b["bill_php"],
                      "php_per_kwh": b["php_per_kwh"], "source": src})

    # ---- households 12-21 ----
    for r in rows(wb["Households 12-21 (interview)"])[1:]:
        hid = str(r[0] or "")
        if re.fullmatch(r"Household (1[2-9]|2[01])", hid) and is_num(r[5]):
            y, mo = period_end_month(r[1] + " 2026")
            B.append({"household_id": hid, "year": y, "month": mo, "days": 30, "kwh": r[5], "bill_php": r[8],
                      "php_per_kwh": r[6], "source": "interview_meter_reading_veco_rate_assumed"})
    in_table = False
    for r in rows(wb["Households 12-21 Appliances"]):
        if r[0] == "Household" and r[1] == "Appliance":
            in_table = True; continue
        if in_table and re.fullmatch(r"Household \d+", str(r[0] or "")) and is_num(r[3]):
            A.append({"household_id": r[0], "appliance": r[1], "watts": r[4], "qty": r[2], "hours_per_day": r[3], "duty_cycle": r[5]})

    apps = pd.DataFrame(A)
    bills = pd.DataFrame(B).drop_duplicates(["household_id", "year", "month"], keep="last")
    bills = bills.sort_values(["household_id", "year", "month"], key=lambda s: s.map(lambda v: (len(str(v)), v)) if s.name == "household_id" else s)
    apps["kwh_month_est"] = (apps.watts * apps.qty * apps.hours_per_day * 30 * apps.duty_cycle / 1000).round(2)

    # household summary from the Data Status sheet
    ds = pd.DataFrame(rows(wb["Data Status"])[1:], columns=[str(c) for c in rows(wb["Data Status"])[0]])
    ds = ds[ds["Household"].astype(str).str.match(r"(Main household|Household \d+)$") & ds["Data type"].notna()]
    summary = pd.DataFrame({
        "household_id": ds["Household"].str.strip(),
        "data_type": ds["Data type"], "rate_used": ds["Rate used"], "proof": ds["Proof available"],
        "issues": ds["To confirm / issues"].fillna(""),
    })
    est = apps.groupby("household_id").kwh_month_est.sum().rename("appliance_est_kwh")
    act = bills[bills.source != "bill_chart_estimate"].groupby("household_id").kwh.mean().rename("actual_avg_kwh")
    n = bills.groupby("household_id").size().rename("n_bills")
    summary = summary.merge(est, on="household_id", how="left").merge(act, on="household_id", how="left").merge(n, on="household_id", how="left")
    summary["est_error_pct"] = ((summary.appliance_est_kwh - summary.actual_avg_kwh) / summary.actual_avg_kwh * 100).round(1)
    summary["reliability"] = summary.data_type.map(lambda t: "high" if "Bill-based" in t else "low" if "peso" in t else "medium")

    summary.to_csv(OUT / "households.csv", index=False)
    apps.to_csv(OUT / "household_appliances.csv", index=False)
    bills.to_csv(OUT / "household_bills.csv", index=False)
    print(len(summary), "households;", len(apps), "appliance rows;", len(bills), "bills")


if __name__ == "__main__":
    main(sys.argv[1])
