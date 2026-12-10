"""SQLite re-implementation of the core dbt logic, to predict mart results before running on Snowflake.
Usage: python data_generator/expected_marts.py include/data/output/history_2024-01-01_2025-12-31 include/data/output/2026-01-01
"""
import csv, sqlite3, sys
con = sqlite3.connect(":memory:")
for folder in sys.argv[1:]:
    for t in ["raw_orders", "raw_order_items", "raw_payments", "raw_customers", "raw_products", "raw_stores"]:
        rows = list(csv.DictReader(open(f"{folder}/{t}.csv", encoding="utf-8")))
        cols = list(rows[0].keys())
        con.execute(f"create table if not exists {t} ({', '.join(cols)})")
        if t in ("raw_customers", "raw_products", "raw_stores"):
            con.execute(f"delete from {t}")                      # full extracts are replaced
        con.executemany(f"insert into {t} values ({', '.join('?' * len(cols))})", [tuple(r.values()) for r in rows])
con.executescript("""
create table stg_orders as
  select order_id, nullif(cast(customer_id as int), 0) as customer_id, substr(order_ts, 1, 10) as order_date,
         lower(trim(status)) as order_status, upper(trim(store)) as store
  from (select *, row_number() over (partition by order_id order by order_ts desc) rn from raw_orders) where rn = 1;
create table items as
  select i.order_id, cast(i.quantity as int) * cast(p.unit_price as real) as line_amount, cast(i.quantity as int) as quantity,
         o.order_status, o.store, o.order_date, o.customer_id
  from raw_order_items i join stg_orders o using (order_id) join raw_products p using (product_id);
create table item_totals as select order_id, sum(line_amount) as items_total from items group by 1;
create table pay_totals as select order_id, sum(cast(amount_cents as int)) / 100.0 as paid_total from raw_payments group by 1;
create table fct_orders as
  select o.*, coalesce(it.items_total, 0) as items_total, coalesce(pt.paid_total, 0) as paid_total
  from stg_orders o left join item_totals it using (order_id) left join pay_totals pt using (order_id);
""")
q = lambda s: con.execute(s).fetchall()
checks = {
  "fct_orders rows": "select count(*) from fct_orders",
  "orders by status": "select group_concat(order_status || '=' || n, ', ') from (select order_status, count(*) n from fct_orders group by 1 order by 1)",
  "fct_order_items rows": "select count(*) from items",
  "payment mismatches (not cancelled, > 0.01)": "select count(*) from fct_orders where order_status <> 'cancelled' and abs(paid_total - items_total) > 0.0100001",
  "  of which completed (singular test rows)": "select count(*) from fct_orders where order_status = 'completed' and abs(paid_total - items_total) > 0.0100001",
  "revenue, completed (EUR)": "select round(sum(line_amount), 2) from items where order_status = 'completed'",
  "completed orders": "select count(*) from fct_orders where order_status = 'completed'",
  "AOV (EUR)": "select round((select sum(line_amount) from items where order_status='completed') / count(*), 2) from fct_orders where order_status = 'completed'",
  "units sold": "select sum(quantity) from items where order_status = 'completed'",
  "revenue by store": "select group_concat(store || ' ' || r, ' | ') from (select store, round(sum(line_amount), 0) r from items where order_status = 'completed' group by 1 order by 2 desc)",
  "return rate": "select round(sum(order_status = 'returned') * 1.0 / sum(order_status in ('completed', 'returned')), 4) from fct_orders",
  "customers in mart_customer_ltv": "select count(distinct customer_id) from fct_orders where order_status = 'completed' and customer_id is not null",
  "repeat customer rate": "select round(sum(n >= 2) * 1.0 / count(*), 4) from (select customer_id, count(*) n from fct_orders where order_status = 'completed' and customer_id is not null group by 1)",
}
for name, sql in checks.items():
    print(f"{name:44} {q(sql)[0][0]}")
