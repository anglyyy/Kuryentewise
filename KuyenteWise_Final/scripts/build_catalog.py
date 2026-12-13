"""Parse the DOE Philippine Energy Label (PELP) PDF lists into clean CSVs for KuryenteWise.

Usage:  python scripts/build_catalog.py <folder with the PDFs>
Output: data/catalog/{refrigerators,aircons,washers,fans,lighting}.csv

Every row is kept; suspicious rows get a `data_flag` instead of being deleted, so
nothing is silently hidden. Re-run whenever DOE publishes a newer list.
"""
import re
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

OUT = Path(__file__).resolve().parents[1] / "data" / "catalog"

SOURCES = {
    "refrigerators": ("Attachment_B_-_REF_EL", "DOE energy labels as of 2025-12-31"),
    "aircons": ("4_4_List_of_Issued_EL_ACUs", "DOE energy labels as of 2026-06-30"),
    "washers": ("Attachment_B_-_CWM_EL", "DOE energy labels as of 2025-12-31"),
    "fans": ("Attachment_B_-_EFU_EL", "DOE energy labels as of 2025-06-30"),
    "lighting": ("2nd_Bi-Annual_2023", "DOE energy labels issued 2023-07-01 to 2023-12-31"),
}


def clean(cell):
    return re.sub(r"\s+", " ", str(cell or "").replace("\n", " ")).strip()


def num(value):
    m = re.search(r"-?\d+(?:\.\d+)?", clean(value).replace(",", ""))
    return float(m.group()) if m else None


def read_tables(pdf_path):
    rows, header = [], None
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for raw in table:
                    cells = [clean(c) for c in raw]
                    if not any(cells):
                        continue
                    if cells[0].upper().startswith("NO"):
                        header = header or cells
                        continue
                    if re.fullmatch(r"\d+", cells[0]):
                        rows.append(cells)
    return header, rows


def build(kind, pdf_path):
    header, rows = read_tables(pdf_path)
    width = len(header)
    frame = pd.DataFrame([r[:width] + [""] * (width - len(r)) for r in rows], columns=header)
    frame.columns = [c.upper() for c in frame.columns]
    col = lambda *keys: next(c for c in frame.columns if all(k in c for k in keys))
    out = pd.DataFrame({
        "category": kind[:-1] if kind.endswith("s") else kind,
        "control_no": frame[col("CONTROL")].str.replace(" ", "") if any("CONTROL" in c for c in frame.columns) else "",
        "company": frame[col("COMPANY")],
        "brand": frame[col("BRAND")],
        "model": frame[col("MODEL")],
        "product_name": frame[col("PRODUCT NAME")] if any("PRODUCT NAME" in c for c in frame.columns) else "",
    })
    monthly = col("MONTHLY")
    out["monthly_kwh"] = frame[monthly].map(num)
    watts_cols = [c for c in frame.columns if "POWER" in c or "RATED" in c]
    if watts_cols:
        out["watts"] = frame[watts_cols[0]].map(num)
    if kind == "refrigerators":
        out["capacity"] = frame[col("VOLUME")].map(num)
        out["capacity_unit"] = "L"
        out["efficiency"] = frame[col("FACTOR")].map(num)
        out["star_rating"] = frame[col("PERFORMANCE")].map(num)
        out["subtype"] = frame[col("REFRIGERATOR TYPE")]
    elif kind == "aircons":
        out["capacity"] = frame[col("COOLING")].map(num)
        out["capacity_unit"] = "kW"
        out["efficiency"] = frame[col("CSPF")].map(num)
        out["star_rating"] = frame[col("PERFORMANCE")].map(lambda v: num(v))
        out["subtype"] = frame[col("INSTALLATION")]
        out["is_inverter"] = (out["product_name"] + " " + out["model"]).str.contains("inverter|dc inv|full dc|\\bINV\\b", case=False, regex=True)
    elif kind == "washers":
        out["capacity"] = frame[col("CAPACITY")].map(num)
        out["capacity_unit"] = "kg"
        out["efficiency"] = frame[col("EER")].map(num)
        out["washing_performance_ratio"] = frame[col("WASHING")].map(num)
    elif kind == "fans":
        out["capacity"] = frame[col("FLOW")].map(num)
        out["capacity_unit"] = "m3/min"
        out["efficiency"] = frame[col("EER")].map(num)
    elif kind == "lighting":
        out["capacity"] = frame[col("LIGHT")].map(num)
        out["capacity_unit"] = "lm"
        out["efficiency"] = frame[[c for c in frame.columns if c.endswith("(EER)")][0]].map(num)
        out["star_rating"] = frame[col("PERFORMANCE")].map(num)
    return out


def flag(df):
    """Flag rows whose monthly kWh disagrees with watts (typos in the source list)."""
    df["data_flag"] = ""
    if "watts" not in df:
        return df
    # implied hours/month = kWh / kW.  Labels use fixed usage assumptions per category.
    implied = df.monthly_kwh * 1000 / df.watts
    med = implied.median()
    bad = (implied > med * 2.5) | (implied < med / 2.5)
    df.loc[bad.fillna(False), "data_flag"] = "monthly_kwh_inconsistent_with_watts"
    return df


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    OUT.mkdir(parents=True, exist_ok=True)
    for kind, (prefix, source) in SOURCES.items():
        matches = sorted(folder.glob(f"{prefix}*.pdf"))
        if not matches:
            print(f"skip {kind}: no PDF starting with {prefix}")
            continue
        df = flag(build(kind, matches[0]))
        df["source"] = source
        df.to_csv(OUT / f"{kind}.csv", index=False)
        print(f"{kind}: {len(df)} rows, {int((df.data_flag != '').sum())} flagged")
