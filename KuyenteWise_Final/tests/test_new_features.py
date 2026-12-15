import pandas as pd
import pytest

from scripts.build_prices import validate_prices
from utils.bulk_edit import bulk_update, totals, validate_appliances
from utils.catalog import compare_appliances, price_estimate
from utils.estimator import appliance_kwh
from utils.state import merge_guest_data
from utils.tou import shift_savings
from utils.ai_engine import answer, classify
from models.predictor import session_forecast


def test_bulk_update_only_changes_selected_and_uses_estimator():
    rows = [{"name": "Refrigerator", "watts": 150, "qty": 1, "hours": 24},
            {"name": "Fan", "watts": 50, "qty": 1, "hours": 8}]
    changed = bulk_update(rows, [1], "hours", 4)
    assert changed[0] == rows[0] and changed[1]["hours"] == 4
    assert totals(changed, 13)[0]["kwh_month"] == pytest.approx(appliance_kwh(150, 1, 24, name="Refrigerator"))


def test_bulk_editor_rejects_invalid_fields():
    good, errors = validate_appliances([{"name": " ", "watts": 10001, "qty": 0, "hours": 25}])
    assert not good and len(errors) == 1


def test_guest_import_merges_bills_by_month_and_deduplicates_appliances():
    app = {"name": "Fan", "watts": 50, "qty": 1, "hours": 4}
    account_bills = [{"year": 2026, "month": 1, "kwh": 100}]
    guest_bills = [{"year": 2026, "month": 1, "kwh": 999}, {"year": 2026, "month": 2, "kwh": 110}]
    apps, bills = merge_guest_data([app], account_bills, [app, {"name": "Iron", "watts": 800, "qty": 1, "hours": 1}], guest_bills)
    assert len(apps) == 2 and len(bills) == 2 and bills[0]["kwh"] == 100


def test_guest_state_never_calls_database_and_forecast_falls_back_with_short_history(monkeypatch):
    import streamlit as st
    from utils import db
    from utils.state import init_state, autosave
    monkeypatch.setattr(st, "session_state", {"guest_mode": True, "appliances": [], "history": [], "rate": 13})
    def forbidden(*args, **kwargs): raise AssertionError("guest flow called database")
    monkeypatch.setattr(db, "load_profile", forbidden); monkeypatch.setattr(db, "save_profile", forbidden)
    init_state(); autosave()
    short = session_forecast([{"year": 2026, "month": 4, "kwh": 100}, {"year": 2026, "month": 6, "kwh": 90}], 85)
    assert short["method"] == "Naive last-month baseline"
    assert "Synthetic" not in short["method"]
    full = session_forecast([{"year": 2026, "month": month, "days": 30, "kwh": value}
                             for month, value in ((1, 100), (2, 105), (3, 103))], 102)
    assert full["kwh"] >= 0 and full["range_label"] == "80% residual range"


def test_no_savings_without_tou_and_correct_sample_tou_savings():
    app = {"name": "Washing machine", "watts": 1000, "qty": 1, "hours": 1, "start_hour": 18, "shiftable": True}
    assert shift_savings(app, []) is None
    bands = [{"name": "Peak", "start": 17, "end": 22, "rate": 20},
             {"name": "Off-peak", "start": 22, "end": 7, "rate": 10}]
    result = shift_savings(app, bands, 15)
    assert result["savings_php_month"] == pytest.approx(300)
    assert classify("what time is best to use the washing machine")[0] == "best_time"
    reply = answer("what time is best to use the washing machine", [app], [], 15, {}, [])
    assert "estimated peso savings" in reply and "Estimated time-of-use saving" not in reply


def _price_frame(rows):
    return pd.DataFrame(rows, columns=["category", "type", "brand", "capacity", "price_low", "price_high",
                                      "price_typical", "currency", "source_name", "source_url", "date_checked", "notes"])


def test_price_validator_accepts_source_rows_and_rejects_bad_ranges(tmp_path):
    good = _price_frame([["aircon", "window", "Brand", "1 HP", "20000", "30000", "25000", "PHP", "Store", "https://store.test", "2026-11-01", ""]])
    path = tmp_path / "prices.csv"; good.to_csv(path, index=False)
    assert validate_prices(path)
    good.loc[0, "price_typical"] = "35000"; good.to_csv(path, index=False)
    with pytest.raises(ValueError, match="price_low <= price_typical <= price_high"):
        validate_prices(path)


def test_price_lookup_exact_median_fallback_and_empty(tmp_path):
    frame = _price_frame([["aircon", "window", "A", "1 HP", 200, 400, 300, "PHP", "Store A", "https://a.test", "2026-01-01", ""],
                          ["aircon", "window", "B", "1.5 HP", 400, 600, 500, "PHP", "Store B", "https://b.test", "2026-02-01", ""]])
    path = tmp_path / "prices.csv"; frame.to_csv(path, index=False)
    assert price_estimate("aircon", "window", "1 HP", path)["typical"] == 300
    assert price_estimate("aircon", "window", "2 HP", path)["typical"] == 400
    assert price_estimate("fan", "stand", path=path) is None


def test_comparison_break_even_cheaper_winner_and_missing_price():
    first = {"category": "aircon", "watts": 1000, "efficiency": 4.0}
    second = {"category": "aircon", "watts": 1000, "efficiency": 5.0}
    result = compare_appliances(first, second, 8, 15, 5, 30000, 40000)
    assert result["breakeven_month"] is not None and result["items"][1]["total_cost"] < result["items"][0]["total_cost"]
    assert compare_appliances(first, second, 2, 15, 1, 30000, 40000)["items"][0]["total_cost"] < compare_appliances(first, second, 2, 15, 1, 30000, 40000)["items"][1]["total_cost"]
    assert compare_appliances(first, second, 8, 15, 5, None, 40000)["price_missing"]
