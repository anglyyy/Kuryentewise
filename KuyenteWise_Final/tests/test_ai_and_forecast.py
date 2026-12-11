"""Regression tests for the 0.3.0 fixes (forecast, advisor, anomalies, pages)."""
import numpy as np
import pandas as pd
import pytest
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest

import models.predictor as predictor
from models.predictor import _rows_from_series, _synthetic_data, evaluate_models, session_forecast
from utils.ai_engine import (UNSURE_REPLY, answer, appliance_kinds, chat_accuracy, classify,
                             detect_anomalies, find_appliance, recommendations, train_classifier)
from utils.state import DEMO_APPLIANCES, DEMO_HISTORY

FC = {"kwh": 200, "low": 170, "high": 230}
APPS = [{"name": "Aircon (1.0 HP window)", "watts": 900, "qty": 1, "hours": 6},
        {"name": "Refrigerator", "watts": 150, "qty": 1, "hours": 24},
        {"name": "Electric fan (stand)", "watts": 55, "qty": 2, "hours": 8}]


# ---------- 1. Forecast model ----------

def test_synthetic_appliance_estimate_is_its_own_noisy_column():
    raw = _synthetic_data(n_households=40)
    per_household = raw.groupby("household_id").agg(est=("appliance_est", "first"), mean=("kwh", "mean"))
    ratio = per_household.est / per_household["mean"]
    assert raw.groupby("household_id").appliance_est.nunique().eq(1).all()
    assert ratio.min() < .8 and ratio.max() > 1.2          # not a copy of actual usage
    raw["kwh_30d"] = raw.kwh * 30 / raw.days
    rows = _rows_from_series(raw)
    assert not np.allclose(rows.appliance_est, rows.avg3)   # no longer a duplicate of avg3


def test_collected_rows_use_optional_appliance_est_and_fall_back_to_mean():
    base = [{"household_id": "a", "year": 2026, "month": m, "kwh_30d": 100 + m} for m in (1, 2, 3, 4)]
    without = _rows_from_series(pd.DataFrame(base))
    assert without.iloc[0].appliance_est == pytest.approx(102)  # mean of 101, 102, 103
    with_est = _rows_from_series(pd.DataFrame([{**r, "appliance_est": 250} for r in base]))
    assert with_est.iloc[0].appliance_est == 250
    missing = _rows_from_series(pd.DataFrame([{**r, "appliance_est": np.nan} for r in base]))
    assert missing.iloc[0].appliance_est == pytest.approx(102)


def test_synthetic_households_trend_both_up_and_down():
    raw = _synthetic_data(n_households=60)
    seasonal = 1 + .12 * np.sin(2 * np.pi * raw.month / 12)
    raw["deseasoned"] = raw.kwh / seasonal
    slopes = [np.polyfit(range(len(g)), g.deseasoned / g.deseasoned.mean(), 1)[0]
              for _, g in raw.sort_values(["household_id", "year", "month"]).groupby("household_id")]
    assert min(slopes) < -.01 and max(slopes) > .01


def test_decreasing_history_forecast_stays_within_margin_of_latest_bill():
    history = [{"year": 2026, "month": m, "days": 30, "kwh": kwh, "bill": kwh * 13.2}
               for m, kwh in zip(range(5, 11), (370, 360, 350, 345, 342, 340))]
    forecast = session_forecast(history, 346.8)
    _, _, _, _, margin = evaluate_models()
    assert forecast["kwh"] <= history[-1]["kwh"] + margin
    assert forecast["kwh"] < 370                      # does not jump back above the oldest bill


def test_forecast_reports_when_training_data_is_synthetic():
    forecast = session_forecast(DEMO_HISTORY, 346.8)
    assert forecast["source"] == predictor.SYNTHETIC_SOURCE
    assert forecast["synthetic"] is True


# ---------- 2. Intent classifier ----------

def test_classifier_and_accuracy_are_trained_once():
    assert train_classifier() is train_classifier()
    first = chat_accuracy()
    assert chat_accuracy() == first and 0 < first <= 1


def test_low_confidence_question_asks_user_to_rephrase():
    assert answer("asdf qwer zxcv", APPS, [], 13, FC) == UNSURE_REPLY


def test_unknown_appliance_is_reported_instead_of_saving_tips():
    reply = answer("how much is my washing machine", APPS, [], 13, FC)
    assert reply == "I don't see that appliance in your list. Add it on Home first."


def test_biggest_without_appliances_asks_user_to_add_them():
    reply = answer("which appliance uses the most electricity", [], [], 13, FC)
    assert "Add your appliances" in reply


@pytest.mark.parametrize("question", ["pila akong bayad karong bulan", "magkano bill ko ngayong buwan",
                                      "how much is my bill this month", "magkano ang bill ko ngayong buwan"])
def test_current_bill_questions_get_the_latest_bill(question):
    history = [{"year": 2026, "month": 9, "days": 30, "kwh": 342, "bill": 4514.4},
               {"year": 2026, "month": 10, "days": 31, "kwh": 350, "bill": 4620}]
    assert classify(question)[0] == "bill"
    reply = answer(question, APPS, history, 13, FC)
    assert "2026 October" in reply and "4,620.00" in reply


@pytest.mark.parametrize("question,expected", [
    ("how much does my ac use", "Aircon"), ("how much does my AC use", "Aircon"),
    ("konsumo ng air con", "Aircon"), ("pila konsumo sa aircon", "Aircon"),
    ("how much is my fridge", "Refrigerator"), ("pila konsumo REF", "Refrigerator")])
def test_appliance_aliases_match_case_insensitively(question, expected):
    assert find_appliance(question, APPS)["name"].startswith(expected)
    assert expected in answer(question, APPS, [], 13, FC)


# ---------- 3. Anomaly detection ----------

def test_zero_mad_ignores_tiny_differences_and_never_prints_inf():
    rows = [{"year": 2026, "month": m, "days": 30, "kwh": 300, "bill": 3900} for m in range(1, 6)]
    tiny = rows + [{"year": 2026, "month": 6, "days": 30, "kwh": 301, "bill": 3913}]
    assert detect_anomalies(tiny, [], 13) == []
    big = rows + [{"year": 2026, "month": 6, "days": 30, "kwh": 400, "bill": 5200}]
    alerts = detect_anomalies(big, [], 13)
    assert alerts == ["2026 June: usage is 33% above your typical bill."]
    assert not any("inf" in a for a in alerts)


def test_anomaly_messages_use_year_and_month_names():
    rows = [{"year": 2026, "month": m, "days": 30, "kwh": 200 + m, "bill": (200 + m) * 13} for m in range(1, 6)]
    rows.append({"year": 2026, "month": 6, "days": 30, "kwh": 205, "bill": 205 * 18})  # price jump
    rows.append({"year": 2026, "month": 7, "days": 30, "kwh": 600, "bill": 600 * 13})  # usage spike
    alerts = detect_anomalies(rows, [], 13)
    assert "2026 June: PHP per kWh differs by more than 15% from your median." in alerts
    assert any(a.startswith("2026 July: usage is unusual") for a in alerts)
    assert not any("month " in a.lower() for a in alerts)


# ---------- 4. Smaller bugs ----------

@pytest.mark.parametrize("name", ["AC", "ac unit", "Air con", "Aircon (inverter)", "air conditioner"])
def test_aircon_names_get_the_aircon_tip(name):
    tip = recommendations([{"name": name, "watts": 900, "qty": 1, "hours": 6}], 13)[0]
    assert "thermostat" in tip["action"]
    assert appliance_kinds(name) == {"aircon"}


def _app(path, **state):
    at = AppTest.from_file(path, default_timeout=60)
    for key, value in state.items():
        at.session_state[key] = value
    return at


def test_custom_appliance_with_zero_watts_shows_error():
    at = _app("home.py", appliances=[], history=[], rate=13.0)
    at.run()
    at.selectbox[0].select("Other (custom)")
    at.text_input[0].input("Water heater")
    submit = next(b for b in at.button if b.label == "Add")
    submit.click().run()
    assert any("wattage" in e.value for e in at.error)
    assert at.session_state["appliances"] == []


def test_bill_history_days_and_synthetic_warning():
    forecast = session_forecast(DEMO_HISTORY, 346.8)
    at = _app("pages/1_Bill_History_and_Prediction.py", history=list(DEMO_HISTORY), rate=13.2, forecast=forecast)
    at.run()
    days = next(n for n in at.number_input if n.label == "Billing days")
    assert (days.min, days.max) == (25, 35)
    assert any("simulated" in w.value for w in at.warning)


def test_report_ignores_stale_ai_tips_and_html_has_range_and_source(monkeypatch):
    downloads = {}
    real = DeltaGenerator.download_button

    def record(self, label, data, *args, **kwargs):
        downloads[label] = data
        return real(self, label, data, *args, **kwargs)

    # The page calls download_button on columns, so record it on DeltaGenerator.
    monkeypatch.setattr(DeltaGenerator, "download_button", record)
    forecast = session_forecast(DEMO_HISTORY, 346.8)
    at = _app("pages/5_Report.py", appliances=DEMO_APPLIANCES, history=DEMO_HISTORY, rate=13.2,
              forecast=forecast, ai_tips="STALE TIPS")
    at.run()
    assert not at.exception
    page = downloads["Download report (HTML)"]
    assert f"{forecast['low']:,.1f}–{forecast['high']:,.1f} kWh" in page
    assert "Training source: Synthetic training data" in page
    assert "STALE TIPS" not in page and "STALE TIPS" not in downloads["Download report (Markdown)"]