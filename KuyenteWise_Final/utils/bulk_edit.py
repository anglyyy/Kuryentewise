"""Validated, pure helpers for batch appliance updates."""
from utils.estimator import appliance_kwh


def validate_appliances(rows):
    errors = []
    cleaned = []
    for i, row in enumerate(rows):
        try:
            name = str(row["name"]).strip()
            watts, qty_raw, hours = float(row["watts"]), float(row["qty"]), float(row["hours"])
            if not qty_raw.is_integer(): raise ValueError("quantity must be a whole number")
            qty = int(qty_raw)
            if not name: raise ValueError("name is required")
            if not 1 <= watts <= 10000: raise ValueError("watts must be 1–10000")
            if not 1 <= qty <= 99: raise ValueError("quantity must be 1–99")
            if not 0 <= hours <= 24: raise ValueError("hours/day must be 0–24")
            cleaned.append({**row, "name": name, "watts": watts, "qty": qty, "hours": hours})
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f"Row {i + 1}: {exc}")
    return cleaned, errors


def bulk_update(rows, selected, action, value=None, defaults=None):
    updated = [dict(row) for row in rows]
    for i in selected:
        if i < 0 or i >= len(updated): continue
        if action == "hours": updated[i]["hours"] = float(value)
        elif action == "qty": updated[i]["qty"] = int(value)
        elif action == "watts_percent": updated[i]["watts"] *= float(value) / 100
        elif action == "reset": updated[i]["watts"] = defaults.get(updated[i]["name"], updated[i]["watts"])
    return updated


def totals(rows, rate):
    return [{"kwh_month": appliance_kwh(r["watts"], r["qty"], r["hours"], name=r["name"]),
             "php_month": appliance_kwh(r["watts"], r["qty"], r["hours"], name=r["name"]) * rate} for r in rows]
