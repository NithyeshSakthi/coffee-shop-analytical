"""
Profile generated CSVs with SQLite (logic check before loading to Snowflake).
Usage: python data_generator/profile_data.py include/data/output/history_2024-01-01_2025-12-31
"""
import csv
import sqlite3
import sys
from pathlib import Path

folder = Path(sys.argv[1])
con = sqlite3.connect(":memory:")
for f in folder.glob("raw_*.csv"):
    with f.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    cols = rows[0].keys()
    con.execute(f"create table {f.stem} ({', '.join(cols)})")
    con.executemany(f"insert into {f.stem} values ({', '.join('?' for _ in cols)})",
                    [tuple(r.values()) for r in rows])

checks = {
    "order rows": "select count(*) from raw_orders",
    "distinct orders": "select count(distinct order_id) from raw_orders",
    "duplicate order rows": "select count(*) - count(distinct order_id) from raw_orders",
    "guest orders (customer_id 0)": "select count(distinct order_id) from raw_orders where customer_id = '0'",
    "orders by clean status": """select group_concat(s || '=' || n, ', ') from (
        select lower(trim(status)) s, count(distinct order_id) n from raw_orders group by 1 order by 1)""",
    "messy status values (case/space)": "select count(*) from raw_orders where status <> lower(trim(status))",
    "order items": "select count(*) from raw_order_items",
    "payments": "select count(*) from raw_payments",
    "late payments (> 1 day)": """select count(*) from raw_payments p join (select distinct order_id, order_ts
        from raw_orders) o using (order_id) where julianday(p.created_at) - julianday(o.order_ts) > 1""",
    "payment mismatches": """
        with items as (
            select i.order_id, sum(i.quantity * round(pr.unit_price * 100)) cents
            from raw_order_items i join raw_products pr using (product_id) group by 1),
        pay as (select order_id, sum(amount_cents) cents from raw_payments group by 1)
        select count(*) from items join pay using (order_id) where items.cents <> pay.cents""",
    "customers": "select count(*) from raw_customers",
    "customers missing email": "select count(*) from raw_customers where email = ''",
    "customers by tier": """select group_concat(loyalty_tier || '=' || n, ', ') from (
        select loyalty_tier, count(*) n from raw_customers group by 1 order by 1)""",
}
for name, sql in checks.items():
    print(f"{name:34} {con.execute(sql).fetchone()[0]}")
