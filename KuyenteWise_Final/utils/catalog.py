"""Lookups against the DOE Philippine Energy Label (PELP) catalog.

The CSVs in data/catalog/ are built by scripts/build_catalog.py from the official DOE
lists. Everything here is plain pandas: no Streamlit, no external AI, easy to test.
Rows flagged `data_flag != ""` (label kWh that contradicts the label watts) are never
used for recommendations.
"""
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

CATALOG_DIR = Path(__file__).resolve().parents[1] / "data" / "catalog"
PRICE_COLUMNS = ["category", "type", "brand", "capacity", "price_low", "price_high", "price_typical",
                 "currency", "source_name", "source_url", "date_checked", "notes"]


def price_estimate(category: str, type: str, capacity=None, path=None):
    """Return source-backed price bounds. Capacity uses an exact match when available;
    otherwise matching category/type rows are summarized by their median."""
    import pandas as pd
    file = Path(path) if path else CATALOG_DIR / "prices.csv"
    if not file.exists():
        return None
    df = pd.read_csv(file).dropna(subset=["category", "type", "price_low", "price_typical", "price_high"])
    if df.empty:
        return None
    category_mask = df.category.astype(str).str.casefold() == str(category).casefold()
    query_type = str(type).casefold().strip()
    query_tokens = set(re.findall(r"[a-z0-9]+", query_type))
    def type_matches(value):
        folded = str(value).casefold()
        tokens = set(re.findall(r"[a-z0-9]+", folded))
        if ("inverter" in tokens) != ("inverter" in query_tokens):
            return False
        return query_type in folded or folded in query_type or len(tokens & query_tokens) >= min(2, len(query_tokens))
    type_mask = df.type.astype(str).apply(type_matches)
    same = df[category_mask & type_mask]
    if same.empty:
        return None
    exact = same[same.capacity.astype(str).str.casefold() == str(capacity).casefold()] if capacity is not None else same.iloc[0:0]
    selected = exact if not exact.empty else same
    row = selected.iloc[0] if not exact.empty else None
    value = lambda field: float(row[field]) if row is not None else float(selected[field].median())
    return {"low": value("price_low"), "typical": value("price_typical"), "high": value("price_high"),
            "date_checked": str(row.date_checked) if row is not None else "; ".join(sorted(selected.date_checked.dropna().astype(str).unique())),
            "source_name": str(row.source_name) if row is not None else "; ".join(sorted(selected.source_name.dropna().astype(str).unique())),
            "source_url": str(row.source_url) if row is not None else "; ".join(sorted(selected.source_url.dropna().astype(str).unique())),
            "notes": str(row.notes) if row is not None else "; ".join(sorted(selected.notes.dropna().astype(str).unique())),
            "currency": "PHP", "fallback": row is None}


def compare_appliances(first, second, hours, rate, years, price_first=None, price_second=None):
    """DOE-label comparison and cumulative ownership cost; missing prices remain explicit."""
    from utils.estimator import appliance_kwh
    entries = []
    reference_cspf = float(first.get("efficiency", 1) or 1)
    for item, price in ((first, price_first), (second, price_second)):
        if item.get("category") == "refrigerator":
            kwh = float(item["monthly_kwh"])
        elif item.get("category") == "aircon":
            kwh = appliance_kwh(item["watts"], 1, hours, 30, item.get("product_name", "")) * reference_cspf / float(item.get("efficiency", 1) or 1)
        else:
            kwh = appliance_kwh(item["watts"], 1, hours, 30, item.get("product_name", ""))
        entries.append({"kwh_month": kwh, "cost_month": kwh * rate, "price": None if price is None else float(price)})
    savings = entries[0]["cost_month"] - entries[1]["cost_month"]
    if any(x["price"] is None for x in entries):
        breakeven = None
    elif savings <= 0:
        breakeven = None
    else:
        breakeven = (entries[1]["price"] - entries[0]["price"]) / savings if entries[1]["price"] > entries[0]["price"] else 0
    for item in entries:
        item["total_cost"] = None if item["price"] is None else item["price"] + item["cost_month"] * years * 12
    return {"items": entries, "savings_month": savings, "breakeven_month": breakeven,
            "price_missing": any(x["price"] is None for x in entries), "years": years}

# Cooling capacity (kW) printed on DOE labels for each common "horsepower" size.
HP_TO_KW = {0.5: 1.47, 0.6: 1.67, 0.75: 2.05, 1.0: 2.64, 1.5: 3.52, 2.0: 5.28, 2.5: 6.6, 3.0: 8.8}


@lru_cache(maxsize=None)
def load(category: str) -> pd.DataFrame:
    """Load one catalog ('aircons', 'refrigerators', 'fans', 'washers', 'lighting'), clean rows only."""
    path = CATALOG_DIR / f"{category}.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path, dtype={"data_flag": str}, keep_default_na=True)
    df["data_flag"] = df["data_flag"].fillna("")
    return df[df["data_flag"] == ""].reset_index(drop=True)


def catalog_summary() -> dict:
    return {c: len(load(c)) for c in ("aircons", "refrigerators", "fans", "washers", "lighting")}


def parse_hp(name: str):
    m = re.search(r"(\d+(?:\.\d+)?)\s*hp", str(name).casefold())
    return float(m.group(1)) if m else None


def _nearest_hp(hp: float) -> float:
    return min(HP_TO_KW, key=lambda k: abs(k - hp))


def aircon_upgrade(name: str, watts: float, hours: float, qty: int, rate: float, days: int = 30):
    """Best labelled aircon of the same size and type, and what swapping to it would save.

    kWh scales with 1/CSPF at equal cooling capacity, so
    new_kwh = current_kwh * CSPF_current / CSPF_new.  The current unit's CSPF is taken as the
    median of 1-star labelled units of the same type (3-star if the user says "inverter").
    """
    df = load("aircons")
    hp = parse_hp(name)
    if df.empty or hp is None or hours <= 0:
        return None
    kind = "Window Type" if "window" in name.casefold() else "Split Type - Wall Mounted"
    kw = HP_TO_KW[_nearest_hp(hp)]
    same = df[(df.subtype == kind) & (df.capacity.between(kw * 0.85, kw * 1.15))]
    inverter = "inverter" in name.casefold()
    old = df[(df.subtype == kind) & (df.star_rating == (3 if inverter else 1))]
    if same.empty or old.empty:
        return None
    best = same.sort_values(["efficiency", "monthly_kwh"], ascending=[False, True]).iloc[0]
    cspf_now = float(old.efficiency.median())
    if best.efficiency <= cspf_now:
        return None
    current = watts * qty * hours * days / 1000
    saved = current * (1 - cspf_now / float(best.efficiency))
    return {"kind": "aircon", "brand": best.brand, "model": best.model, "control_no": best.control_no,
            "stars": int(best.star_rating), "cspf_new": float(best.efficiency), "cspf_now": cspf_now,
            "saved_kwh": round(saved, 1), "saved_php": round(saved * rate, 2),
            "note": f"Assumes your unit performs like a typical {'3' if inverter else '1'}-star {kind.lower()} (CSPF {cspf_now:.2f})."}


def fan_upgrade(name: str, watts: float, hours: float, qty: int, rate: float, days: int = 30):
    """Most efficient labelled fan of the same kind (stand/desk/wall/ceiling) that draws fewer watts."""
    df = load("fans")
    folded = name.casefold()
    kind = next((k for k in ("ceiling", "wall", "desk", "stand", "orbit", "box") if k in folded), "stand")
    names = df.product_name.fillna("").str.casefold()
    same = df[names.str.contains(kind)]
    # like for like: at least the airflow a typical labelled fan of this kind delivers,
    # and fewer watts than the user's fan. Pick the lowest-watt such model.
    same = same[(same.capacity >= same.capacity.median()) & (same.watts < watts)]
    if same.empty or hours <= 0:
        return None
    best = same.sort_values(["watts", "efficiency"], ascending=[True, False]).iloc[0]
    saved = float((watts - best.watts) * qty * hours * days / 1000)
    return {"kind": "fan", "brand": best.brand, "model": best.model, "control_no": best.control_no,
            "watts_new": float(best.watts), "eer": float(best.efficiency), "saved_kwh": round(saved, 1),
            "saved_php": round(saved * rate, 2),
            "note": f"Lowest-wattage labelled {kind} fan with at least typical airflow ({best.capacity:.0f} m3/min)."}


def fridge_benchmark(current_kwh: float, rate: float):
    """Compare an estimated fridge kWh/month with labelled 4-5-star models."""
    df = load("refrigerators")
    good = df[df.star_rating >= 4]
    if good.empty or current_kwh <= 0:
        return None
    typical = float(good.monthly_kwh.median())
    saved = max(current_kwh - typical, 0)
    best = good[good.capacity.between(200, 350)].sort_values("monthly_kwh").iloc[0]
    return {"kind": "refrigerator", "brand": best.brand, "model": best.model, "control_no": best.control_no,
            "label_kwh": float(best.monthly_kwh), "typical_label_kwh": typical,
            "saved_kwh": round(saved, 1), "saved_php": round(saved * rate, 2),
            "note": "Label kWh are measured under standard test conditions; real use is usually a little higher."}


def led_for_lumens(lumens: float):
    """Lowest-watt 4-5-star LED bulb that gives at least `lumens`."""
    df = load("lighting")
    leds = df[df.product_name.fillna("").str.contains("LED", case=False) & (df.star_rating >= 4) & (df.capacity >= lumens)]
    if leds.empty:
        return None
    return leds.sort_values(["watts", "efficiency"], ascending=[True, False]).iloc[0]


def upgrade_options(appliances: list[dict], rate: float, days: int = 30) -> list[dict]:
    """Label-backed replacement ideas for the user's own appliances, biggest PHP saving first."""
    out = []
    for app in appliances:
        name, folded = app["name"], app["name"].casefold()
        args = (name, float(app["watts"]), float(app["hours"]), int(app["qty"]), rate)
        if re.search(r"\b(aircon|air[\s-]?con|ac)\b", folded):
            option = aircon_upgrade(*args, days=days)
        elif "fan" in folded:
            option = fan_upgrade(*args, days=days)
        elif re.search(r"\b(ref|fridge|refrigerator)\b", folded):
            from utils.estimator import appliance_kwh
            option = fridge_benchmark(appliance_kwh(app["watts"], app["qty"], app["hours"], days, name), rate)
        else:
            option = None
        if option and option["saved_php"] > 0:
            out.append({"appliance": name, **option})
    return sorted(out, key=lambda o: o["saved_php"], reverse=True)


def search_models(category: str, query: str = "", limit: int = 25) -> pd.DataFrame:
    """Search labelled models by brand/model/name text (category: aircons, refrigerators, fans)."""
    df = load(category)
    if df.empty:
        return df
    if query.strip():
        hay = (df.brand.fillna("") + " " + df.model.fillna("") + " " + df.product_name.fillna("")).str.casefold()
        df = df[hay.str.contains(re.escape(query.strip().casefold()))]
    return df.head(limit)


def appliance_from_label(row, qty: int = 1, hours: float = 4.0) -> dict:
    """Turn a catalog row into the app's appliance dict, so the estimate starts from a DOE label.

    Refrigerators: the app applies a 42% duty cycle, so watts are back-solved to reproduce the
    label's monthly kWh instead of using the (peak) rated watts.
    """
    label = f"{row['brand']} {row['model']}"
    if row["category"] == "refrigerator":
        return {"name": f"Refrigerator ({label})", "watts": round(float(row["monthly_kwh"]) * 1000 / (30 * 24 * 0.42)),
                "qty": int(qty), "hours": 24.0}
    if row["category"] == "aircon":
        return {"name": f"Aircon ({label})", "watts": round(float(row["watts"])), "qty": int(qty), "hours": float(hours)}
    return {"name": f"Electric fan ({label})", "watts": round(float(row["watts"])), "qty": int(qty), "hours": float(hours)}


def price_line(name: str, path=None) -> str:
    """One line for an appliance card, from source-backed rows in prices.csv."""
    folded = name.casefold()
    inverter = " inverter" if "inverter" in folded else ""
    found = None
    if re.search(r"\b(aircon|air[\s-]?con)\b", folded):
        hp = parse_hp(name)
        kind = "split" if "split" in folded else "window"
        found = price_estimate("aircon", kind + " type" + inverter, f"{hp:.1f} HP" if hp else None, path)
    elif "fan" in folded:
        kind = next((k for k in ("ceiling", "wall", "desk", "stand") if k in folded), "stand")
        found = price_estimate("fan", kind + " fan", path=path)
    elif re.search(r"\b(ref|fridge|refrigerator)\b", folded):
        found = price_estimate("refrigerator", "refrigerator" + inverter, path=path)
    if not found:
        return "Store price: not added yet"
    return (f"Est. store price PHP {found['low']:,.0f}-{found['high']:,.0f}, "
            f"checked {found['date_checked']}. Check the store.")
