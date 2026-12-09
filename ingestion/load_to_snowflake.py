"""
Load one generated batch folder into Snowflake RAW (idempotent).

  python ingestion/load_to_snowflake.py --folder include/data/output/2026-01-01
  python ingestion/load_to_snowflake.py --folder include/data/output/2026-01-01 --dry-run   # print SQL only

Append tables (orders, items, payments): COPY INTO appends; Snowflake's load history skips
files that were already loaded, so a rerun does not duplicate rows.
Full-extract tables (customers, products, stores): DELETE + COPY (FORCE = TRUE) in one
transaction, so a rerun replaces the table instead of skipping the file.
Every file's result is written to RAW.LOAD_AUDIT.

Environment variables (never hard-code credentials):
  SNOWFLAKE_ACCOUNT, SNOWFLAKE_LOADER_USER,
  SNOWFLAKE_LOADER_PRIVATE_KEY_PATH, SNOWFLAKE_LOADER_PRIVATE_KEY_PASSPHRASE (optional)
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

log = logging.getLogger("loader")

APPEND_TABLES = {
    "raw_orders": ["order_id", "customer_id", "order_ts", "status", "store"],
    "raw_order_items": ["order_item_id", "order_id", "product_id", "quantity"],
    "raw_payments": ["payment_id", "order_id", "payment_method", "amount_cents", "created_at"],
}
FULL_TABLES = {
    "raw_customers": ["customer_id", "first_name", "last_name", "email", "city", "signup_date",
                      "loyalty_tier", "updated_at"],
    "raw_products": ["product_id", "product_name", "category", "unit_price", "is_active", "updated_at"],
    "raw_stores": ["store_name", "city", "opened_date"],
}
STAGE = "COFFEE_SHOP.RAW.LANDING"
FILE_FORMAT = "COFFEE_SHOP.RAW.CSV_FF"


def copy_sql(table: str, columns: list[str], batch: str, force: bool = False) -> str:
    """COPY with a transformation: adds the source file name and the load timestamp."""
    positions = ", ".join(f"${i}" for i in range(1, len(columns) + 1))
    return (
        f"copy into COFFEE_SHOP.RAW.{table.upper()} ({', '.join(columns)}, _file_name, _loaded_at)\n"
        f"from (select {positions}, metadata$filename, current_timestamp()\n"
        f"      from @{STAGE}/{batch}/{table}.csv.gz)\n"
        f"file_format = (format_name = '{FILE_FORMAT}')\n"
        f"on_error = 'abort_statement'"
        + ("\nforce = true" if force else "")
    )


def plan(folder: Path) -> list[tuple[str, str, str]]:
    """Return (table, kind, sql) steps for a batch folder; pure function, easy to test."""
    batch = folder.name
    steps = []
    for table in list(APPEND_TABLES) + list(FULL_TABLES):
        csv_path = folder / f"{table}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(csv_path)
        steps.append((table, "put",
                      f"put file://{csv_path.resolve().as_posix()} @{STAGE}/{batch}/ "
                      f"auto_compress = true overwrite = false"))
    for table, cols in APPEND_TABLES.items():
        steps.append((table, "copy", copy_sql(table, cols, batch)))
    for table, cols in FULL_TABLES.items():
        steps.append((table, "delete", f"delete from COFFEE_SHOP.RAW.{table.upper()}"))
        steps.append((table, "copy", copy_sql(table, cols, batch, force=True)))
    return steps


def connect():
    import snowflake.connector  # imported here so --dry-run works without the package

    params = dict(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_LOADER_USER"],
        private_key_file=os.environ["SNOWFLAKE_LOADER_PRIVATE_KEY_PATH"],
        role="LOADER", warehouse="LOADING_WH", database="COFFEE_SHOP", schema="RAW",
        session_parameters={"QUERY_TAG": "coffee_shop_loader"},
    )
    if os.environ.get("SNOWFLAKE_LOADER_PRIVATE_KEY_PASSPHRASE"):
        params["private_key_file_pwd"] = os.environ["SNOWFLAKE_LOADER_PRIVATE_KEY_PASSPHRASE"]
    return snowflake.connector.connect(**params)


def audit_rows(batch: str, table: str, result: list[tuple]) -> list[tuple]:
    """COPY returns one row per file; 'Copy executed with 0 files processed.' means skipped."""
    rows = []
    for r in result:
        if len(r) == 1:                       # nothing new: file already loaded earlier
            rows.append((batch, table, None, "SKIPPED_ALREADY_LOADED", 0, 0))
        else:                                 # file, status, rows_parsed, rows_loaded, ...
            rows.append((batch, table, r[0], r[1], r[2], r[3]))
    return rows


def run(folder: Path, dry_run: bool) -> None:
    steps = plan(folder)
    if dry_run:
        for table, kind, sql in steps:
            print(f"-- [{kind}] {table}\n{sql};\n")
        return

    batch = folder.name
    con = connect()
    cur = con.cursor()
    try:
        for table, kind, sql in steps:
            if kind == "delete":
                cur.execute("begin")          # delete + copy must succeed together
            log.info("%s %s", kind, table)
            cur.execute(sql)
            if kind == "copy":
                rows = audit_rows(batch, table, cur.fetchall())
                cur.executemany(
                    "insert into COFFEE_SHOP.RAW.LOAD_AUDIT "
                    "(batch_id, table_name, file_name, status, rows_parsed, rows_loaded) "
                    "values (%s, %s, %s, %s, %s, %s)", rows)
                if table in FULL_TABLES:
                    cur.execute("commit")
                for r in rows:
                    log.info("  %s: %s rows loaded (%s)", r[2] or table, r[5], r[3])
    except Exception:
        cur.execute("rollback")
        log.exception("Load failed for batch %s", batch)
        raise
    finally:
        cur.close()
        con.close()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser(description="Load a generated batch into Snowflake RAW.")
    p.add_argument("--folder", type=Path, required=True)
    p.add_argument("--dry-run", action="store_true", help="print SQL instead of executing it")
    a = p.parse_args()
    if not a.folder.is_dir():
        sys.exit(f"Folder not found: {a.folder}")
    run(a.folder, a.dry_run)


if __name__ == "__main__":
    main()
