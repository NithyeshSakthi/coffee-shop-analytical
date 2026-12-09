"""Tests for the loader's SQL planning (no Snowflake connection needed)."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_generator"))
import generate_data as g  # noqa: E402
import load_to_snowflake as loader  # noqa: E402


def test_plan_has_put_copy_and_delete(tmp_path):
    summary = g.run("history", tmp_path, date(2025, 1, 1), date(2025, 1, 7), 42, 27)
    steps = loader.plan(Path(summary["folder"]))
    kinds = [k for _, k, _ in steps]
    assert kinds.count("put") == 6
    assert kinds.count("copy") == 6
    assert kinds.count("delete") == 3            # only full-extract tables are replaced
    customers_copy = next(s for t, k, s in steps if t == "raw_customers" and k == "copy")
    assert "force = true" in customers_copy
    orders_copy = next(s for t, k, s in steps if t == "raw_orders" and k == "copy")
    assert "metadata$filename" in orders_copy and "_loaded_at" in orders_copy


def test_audit_rows_handles_skipped_files():
    rows = loader.audit_rows("2026-01-01", "raw_orders", [("Copy executed with 0 files processed.",)])
    assert rows[0][3] == "SKIPPED_ALREADY_LOADED"


