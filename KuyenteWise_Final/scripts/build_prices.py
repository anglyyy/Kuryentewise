"""Validate data/catalog/prices.csv. Run: python scripts/build_prices.py"""
import sys
from pathlib import Path

import pandas as pd

PATH = Path(__file__).resolve().parents[1] / "data" / "catalog" / "prices.csv"
COLUMNS = ["category", "type", "brand", "capacity", "price_low", "price_high", "price_typical",
           "currency", "source_name", "source_url", "date_checked", "notes"]


def validate(df):
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        return [f"Missing columns: {', '.join(missing)}"]
    errors = []
    for i, row in df[df.category != "TEMPLATE"].iterrows():
        line = f"Line {i + 2}"
        low, typical, high = (pd.to_numeric(row[c], errors="coerce") for c in ("price_low", "price_typical", "price_high"))
        if not 0 < low <= typical <= high:
            errors.append(f"{line}: need 0 < price_low <= price_typical <= price_high.")
        for column in ("category", "type", "source_name", "date_checked"):
            if pd.isna(row[column]) or not str(row[column]).strip():
                errors.append(f"{line}: {column} is required.")
        if pd.notna(row.date_checked) and pd.isna(pd.to_datetime(row.date_checked, format="%Y-%m-%d", errors="coerce")):
            errors.append(f"{line}: date_checked must be YYYY-MM-DD.")
        if row.currency != "PHP":
            errors.append(f"{line}: currency must be PHP.")
    return errors


if __name__ == "__main__":
    problems = validate(pd.read_csv(PATH))
    print("\n".join(problems) or "prices.csv is valid.")
    sys.exit(bool(problems))
