"""Tests for the DOE energy-label catalog, the household dataset and the upgrade advisor."""
import pandas as pd
import pytest

from utils.ai_engine import answer, classify
from utils.benchmarks import peer_comparison, surveyed
from utils.catalog import (HP_TO_KW, aircon_upgrade, catalog_summary, fan_upgrade, load, parse_hp,
                           upgrade_options)

FC = {"kwh": 200, "low": 170, "high": 230}
APPS = [{"name": "Aircon (1.0 HP window)", "watts": 900, "qty": 1, "hours": 8},
        {"name": "Electric fan (stand)", "watts": 55, "qty": 2, "hours": 8},
        {"name": "Refrigerator", "watts": 150, "qty": 1, "hours": 24}]


def test_catalog_row_counts_match_the_doe_pdfs():
    counts = {c: len(pd.read_csv(f"data/catalog/{c}.csv")) for c in ("aircons", "fans", "washers", "lighting")}
    assert counts == {"aircons": 165, "fans": 153, "washers": 17, "lighting": 518}


def test_flagged_rows_are_excluded_from_lookups():
    raw = pd.read_csv("data/catalog/aircons.csv")
    assert raw.data_flag.notna().sum() == 4            # Hanabishi x3, Zero 09CVD: kWh contradicts watts
    assert len(load("aircons")) == len(raw) - 4
    assert catalog_summary()["aircons"] == 161


def test_parse_hp_and_size_table():
    assert parse_hp("Aircon (1.5 HP inverter)") == 1.5 and parse_hp("Refrigerator") is None
    assert HP_TO_KW[1.0] == 2.64


def test_aircon_upgrade_saves_energy_and_cites_a_label():
    option = aircon_upgrade("Aircon (1.0 HP window)", 900, 8, 1, 15.4)
    assert option["cspf_new"] > option["cspf_now"]
    assert 0 < option["saved_kwh"] < 900 * 8 * 30 / 1000
    assert option["control_no"].startswith("ACU-")


def test_inverter_owner_is_compared_with_a_better_baseline():
    plain = aircon_upgrade("Aircon (1.5 HP window)", 1100, 6, 1, 15)
    inverter = aircon_upgrade("Aircon (1.5 HP inverter)", 1100, 6, 1, 15)
    assert inverter["saved_kwh"] < plain["saved_kwh"] * 2   # not wildly optimistic for inverters


def test_fan_upgrade_never_suggests_more_watts():
    option = fan_upgrade("Electric fan (stand)", 55, 8, 2, 15)
    assert option["watts_new"] < 55 and option["saved_kwh"] > 0
    assert fan_upgrade("Electric fan (stand)", 20, 8, 1, 15) is None


def test_upgrade_options_sorted_by_peso_saving():
    options = upgrade_options(APPS, 15.4)
    assert options and [o["saved_php"] for o in options] == sorted([o["saved_php"] for o in options], reverse=True)


def test_advisor_answers_upgrade_questions_in_three_languages():
    for q in ("Should I replace my aircon?", "dapat ko bang palitan ang aircon ko", "angay ba nako ilisan akong aircon"):
        reply = answer(q, APPS, [], 15.4, FC)
        assert "DOE-labelled" in reply or "no clearly better" in reply
    assert classify("which aircon model is most efficient")[0] == "upgrade"


def test_households_dataset_matches_workbook():
    summary = pd.read_csv("data/households/households.csv")
    assert len(summary) == 22
    bills = pd.read_csv("data/households/household_bills.csv")
    assert len(bills) == 81 and bills.household_id.nunique() == 22
    old = pd.read_csv("data/real_household_bills.csv")
    merged = bills.merge(old, on=["household_id", "year", "month"])
    assert len(merged) == 81 and (merged.kwh_x == merged.kwh_y).all()


def test_peer_comparison_excludes_peso_derived_households():
    assert len(surveyed()) == 17
    result = peer_comparison(130)
    assert 0 <= result["percentile"] <= 100 and result["n"] == 17
    assert peer_comparison(0) is None


def test_appliance_estimate_error_is_reported_not_hidden():
    """Raw watts x hours is within ~40% for the typical household; we publish that, not a tuned fit."""
    s = pd.read_csv("data/households/households.csv")
    median_abs_pct = s.est_error_pct.abs().median()
    assert 15 < median_abs_pct < 45


# ---------- surveyed households are fed to the forecast model ----------

def test_surveyed_rows_are_in_the_training_table():
    from models.predictor import SYNTHETIC_SOURCE, is_synthetic, load_training_data
    data, source = load_training_data()
    assert source != SYNTHETIC_SOURCE and is_synthetic(source) and "59 real rows from 22" in source
    real = data[data.household_id.astype(str).str.startswith(("Household", "Main"))]
    assert len(real) == 59 and real.household_id.nunique() == 22
    assert data.household_id.map(type).eq(str).all()      # one id type, so the household split sees every row


def test_no_household_is_split_across_train_and_test():
    from models.predictor import _split_households, load_training_data
    data, _ = load_training_data()
    train, valid, test = _split_households(data)
    ids = [set(x.household_id) for x in (train, valid, test)]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    assert len(train) + len(valid) + len(test) == len(data)


def test_load_surveyed_household_and_label_model_into_session(monkeypatch):
    import streamlit as st
    from utils.catalog import appliance_from_label, search_models
    from utils.estimator import appliance_kwh
    from utils.state import load_surveyed_household
    monkeypatch.setattr(st, "session_state", {})
    load_surveyed_household("Household 7")
    assert len(st.session_state["appliances"]) == 4 and len(st.session_state["history"]) == 5
    assert st.session_state["rate"] == 18.0
    fridge = search_models("refrigerators", "ET2RN267IVB").iloc[0]
    app = appliance_from_label(fridge)
    kwh = appliance_kwh(app["watts"], app["qty"], app["hours"], 30, app["name"])
    assert kwh == pytest.approx(float(fridge.monthly_kwh), rel=0.02)   # reproduces the label's kWh
