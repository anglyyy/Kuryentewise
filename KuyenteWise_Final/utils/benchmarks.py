"""Compare a household with the 22 surveyed Cebu households (data/households/)."""
from functools import lru_cache
from pathlib import Path

import pandas as pd

FILE = Path(__file__).resolve().parents[1] / "data" / "households" / "households.csv"


@lru_cache(maxsize=1)
def surveyed() -> pd.DataFrame:
    if not FILE.exists():
        return pd.DataFrame()
    df = pd.read_csv(FILE)
    # peso-derived households (1-5) rest on an assumed PHP 18 rate and assumed first reading
    return df[(df.reliability != "low") & df.actual_avg_kwh.notna()].reset_index(drop=True)


def peer_comparison(monthly_kwh: float):
    """Where a household's monthly kWh sits among surveyed households (None if no data)."""
    df = surveyed()
    if df.empty or monthly_kwh <= 0:
        return None
    pct = float((df.actual_avg_kwh < monthly_kwh).mean() * 100)
    return {"n": len(df), "percentile": round(pct), "median_kwh": float(df.actual_avg_kwh.median()),
            "note": "Self-reported tenant readings from 17 households (no meter photos); a rough guide, not a standard."}
