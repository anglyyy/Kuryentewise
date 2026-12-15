"""Transparent time-of-use calculations; no default bands or implied savings."""
from utils.estimator import duty_cycle

SHIFTABLE_WORDS = ("washing machine", "washer", "iron", "water pump", "rice cooker", "ev", "charger", "charging")


def is_shiftable(name):
    folded = str(name).casefold()
    return any(word in folded for word in SHIFTABLE_WORDS)


def band_hours(band):
    start, end = float(band["start"]), float(band["end"])
    return ((end - start) % 24) or 24


def price_at(hour, bands, fallback):
    for band in bands:
        start, end = float(band["start"]), float(band["end"])
        if (start <= hour < end) if start < end else (hour >= start or hour < end):
            return float(band["rate"])
    return float(fallback)


def shift_savings(appliance, bands, fallback_rate=None):
    if not bands or not appliance.get("shiftable", is_shiftable(appliance["name"])):
        return None
    hours = float(appliance.get("hours", 0)); start = float(appliance.get("start_hour", 0))
    watts = float(appliance["watts"]) * int(appliance["qty"]) * duty_cycle(appliance["name"])
    fallback_rate = bands[0]["rate"] if fallback_rate is None else fallback_rate
    current = sum(watts * price_at((start + h) % 24, bands, fallback_rate) / 1000 for h in range(int(hours)))
    remaining = hours - int(hours)
    if remaining > 0:
        current += watts * remaining * price_at((start + int(hours)) % 24, bands, fallback_rate) / 1000
    cheapest = min(bands, key=lambda b: float(b["rate"]))
    best = watts * hours * float(cheapest["rate"]) / 1000
    return {"current_php_day": current, "best_php_day": best, "savings_php_month": max(0, current-best)*30,
            "cheapest_band": cheapest["name"]}


def hourly_profile(appliances, bands, fallback_rate):
    profile = []
    for hour in range(24):
        kwh = sum(float(a["watts"])*int(a["qty"])*duty_cycle(a["name"])/1000
                  for a in appliances if (hour - float(a.get("start_hour", 0))) % 24 < float(a["hours"]))
        profile.append({"hour": hour, "kwh": kwh, "rate": price_at(hour, bands, fallback_rate)})
    return profile
