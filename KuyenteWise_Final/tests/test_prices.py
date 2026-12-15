import pandas as pd

from scripts.build_prices import COLUMNS, validate
from utils.catalog import price_estimate


def table(*rows):  # made-up numbers, for tests only
    return pd.DataFrame([["aircon", "window", "X", cap, low, high, mid, "PHP", "Test", "", "2026-01-01", ""]
                         for cap, low, mid, high in rows], columns=COLUMNS)


def test_validator():
    assert validate(table((1.0, 1, 2, 3))) == []
    assert validate(table((1.0, 3, 2, 1)))


def test_exact_fallback_and_none():
    prices = table((1.0, 1, 2, 3), (1.5, 5, 6, 7))
    assert price_estimate("aircon", "window", 1.5, prices)["typical"] == 6
    assert price_estimate("aircon", "window", 2.0, prices)["typical"] == 4
    assert price_estimate("fan", "stand", 16, prices) is None
