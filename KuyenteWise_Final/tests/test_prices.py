from pathlib import Path

from scripts.build_prices import validate_prices
from utils.catalog import PRICE_COLUMNS, price_line


def test_shipped_price_file_is_valid():
    assert validate_prices(Path("data/catalog/prices.csv"))


def test_price_line(tmp_path):  # made-up numbers, for tests only
    path = tmp_path / "prices.csv"
    path.write_text(",".join(PRICE_COLUMNS) + "\naircon,window type,X,1.0 HP,1,3,2,PHP,Test,https://x.test,2026-01-01,\n")
    assert "PHP 1-3" in price_line("Aircon (1.0 HP window)", path)
    assert price_line("Aircon (1.0 HP window inverter)", path) == "Store price: not added yet"
    assert price_line("Rice cooker", path) == "Store price: not added yet"
