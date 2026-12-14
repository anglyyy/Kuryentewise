from streamlit.testing.v1 import AppTest

from models.predictor import real_data_check, session_forecast
from utils.ai_engine import answer
from utils.estimator import appliance_kwh, total_kwh
from utils.state import DEMO_APPLIANCES, DEMO_HISTORY

FC = {"kwh": 200, "low": 170, "high": 230}


def test_demo_data_asks_before_replacing_saved_data():
    mine = [{"name": "Laptop", "watts": 65, "qty": 1, "hours": 2.0}]
    at = AppTest.from_file("home.py", default_timeout=60)
    at.session_state["appliances"], at.session_state["history"], at.session_state["rate"] = list(mine), [], 13.0
    at.run()
    next(b for b in at.button if b.label == "Load Demo Data").click().run()
    assert at.session_state["appliances"] == mine
    next(b for b in at.button if b.label == "Keep my data").click().run()
    assert at.session_state["appliances"] == mine


def test_refrigerator_uses_duty_cycle():
    assert round(appliance_kwh(150, 1, 24, name="Refrigerator"), 2) == 45.36
    assert appliance_kwh(900, 1, 6, name="Aircon") == 162
    assert round(total_kwh(DEMO_APPLIANCES), 2) == 284.16


def test_long_saving_question_and_many_appliances():
    long = "how to save the bills if all my appliences are running for 24hrs a day"
    assert "Estimated saving" in answer(long, DEMO_APPLIANCES, [], 13, FC)
    reply = answer("we have inverter aircon, electric fan 2, laptop 2 and pc 6", DEMO_APPLIANCES, [], 13, FC)
    assert "Aircon" in reply and "Electric fan" in reply and "Laptop" in reply
    assert "desktop computer" in reply


def test_range_label_matches_method():
    assert session_forecast([], 100)["range_label"] == "Rough ±20% range"
    assert session_forecast(DEMO_HISTORY, 284)["range_label"] == "80% residual range"


def test_real_data_check_runs():
    check = real_data_check()
    # surveyed rows are now trained on, so the check is leave-one-household-out over all 22
    assert check["households"] == 22 and check["tested"] == 22 and check["predictions"] == 59 and check["loho"] is True
    # the 3-bill average is a second simple baseline shown beside the last-bill baseline
    assert check["avg3_mae"] > 0
