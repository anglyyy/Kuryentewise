"""Validate source-backed appliance prices before the team uses them."""
import argparse
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.catalog import PRICE_COLUMNS


def validate_prices(path):
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [column for column in PRICE_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    for number, row in frame.iterrows():
        if str(row.category).upper() == "TEMPLATE":
            continue
        label = f"row {number + 2}"
        if not row.date_checked.strip() or not row.source_name.strip() or not row.source_url.strip():
            raise ValueError(f"{label}: date_checked, source_name and source_url are required")
        if any(row[k].strip().casefold() == "not supplied" for k in ("date_checked", "source_url")):
            raise ValueError(f"{label}: 'Not supplied' is not a real source link or check date")
        try:
            low, typical, high = (float(row[key]) for key in ("price_low", "price_typical", "price_high"))
        except ValueError:
            raise ValueError(f"{label}: price_low, price_typical and price_high must be numbers") from None
        if not low <= typical <= high:
            raise ValueError(f"{label}: require price_low <= price_typical <= price_high")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default="data/catalog/prices.csv")
    args = parser.parse_args()
    try:
        validate_prices(Path(args.path))
    except (ValueError, FileNotFoundError) as exc:
        raise SystemExit(f"Invalid prices file: {exc}")
    print("Price file is valid.")
