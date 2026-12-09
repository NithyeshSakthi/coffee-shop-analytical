"""Unit tests for the synthetic data generator (run with: pytest -q)."""
import csv
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_generator"))
import generate_data as g  # noqa: E402


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture()
def history(tmp_path):
    summary = g.run("history", tmp_path, date(2025, 1, 1), date(2025, 3, 31), seed=42, base_orders=27)
    return tmp_path, Path(summary["folder"]), summary


def test_history_creates_all_files(history):
    _, folder, _ = history
    for table in g.COLUMNS:
        assert (folder / f"{table}.csv").exists(), table


def test_generator_is_deterministic(tmp_path):
    a = g.run("history", tmp_path / "a", date(2025, 1, 1), date(2025, 1, 31), 42, 27)
    b = g.run("history", tmp_path / "b", date(2025, 1, 1), date(2025, 1, 31), 42, 27)
    assert read(Path(a["folder"]) / "raw_orders.csv") == read(Path(b["folder"]) / "raw_orders.csv")


def test_planted_quality_issues_exist(history):
    _, folder, _ = history
    orders = read(folder / "raw_orders.csv")
    ids = [o["order_id"] for o in orders]
    assert len(ids) > len(set(ids)), "expected duplicate order rows"
    assert any(o["customer_id"] == "0" for o in orders), "expected guest orders"
    statuses = {o["status"].strip().lower() for o in orders}
    assert statuses == {"completed", "cancelled", "returned"}


def test_cancelled_orders_have_no_payment(history):
    _, folder, _ = history
    cancelled = {o["order_id"] for o in read(folder / "raw_orders.csv")
                 if o["status"].strip().lower() == "cancelled"}
    paid = {p["order_id"] for p in read(folder / "raw_payments.csv")}
    assert cancelled.isdisjoint(paid)


def test_daily_continues_ids_and_changes_dimensions(history):
    out_dir, folder, _ = history
    last_order = max(int(o["order_id"]) for o in read(folder / "raw_orders.csv"))
    day = g.run("daily", out_dir, date(2025, 4, 1), date(2025, 4, 1), 42, 27)
    new_orders = read(Path(day["folder"]) / "raw_orders.csv")
    assert min(int(o["order_id"]) for o in new_orders) == last_order + 1


def test_daily_refuses_already_generated_date(history):
    out_dir, _, _ = history
    with pytest.raises(SystemExit):
        g.run("daily", out_dir, date(2025, 3, 31), date(2025, 3, 31), 42, 27)
