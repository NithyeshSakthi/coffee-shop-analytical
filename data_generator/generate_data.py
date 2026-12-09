"""
Synthetic data generator for the Coffee Shop portfolio project.

Two modes:
  history : one-off backfill for a date range (e.g. 2024-01-01 .. 2025-12-31)
  daily   : one new day of data, continuing from the saved state
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from dataclasses import dataclass, asdict, field
from datetime import date, datetime, timedelta
from pathlib import Path

FIRST_NAMES = ["Anna", "Ben", "Clara", "David", "Elif", "Felix", "Greta", "Hannah", "Ivan", "Julia",
               "Kai", "Lena", "Mehmet", "Nina", "Oskar", "Priya", "Quentin", "Rosa", "Sven", "Tara",
               "Umut", "Vera", "Wei", "Yara", "Zoe", "Arjun", "Leonie", "Paul", "Mia", "Noah"]
LAST_NAMES = ["Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker",
              "Schulz", "Hoffmann", "Koch", "Richter", "Klein", "Wolf", "Neumann", "Schwarz",
              "Kumar", "Yilmaz", "Nguyen", "Kowalski"]
CITIES = ["Berlin", "Potsdam", "Leipzig", "Halle", "Dresden"]
STORES = [  # store_name, city, opened_date
    ("Mitte", "Berlin", "2019-04-01"),
    ("Prenzlauer Berg", "Berlin", "2020-09-15"),
    ("Leipzig Zentrum", "Leipzig", "2022-03-01"),
]
PRODUCTS = [  # product_name, category, price EUR
    ("Espresso", "coffee", 2.40), ("Americano", "coffee", 2.90), ("Cappuccino", "coffee", 3.60),
    ("Latte", "coffee", 3.80), ("Flat White", "coffee", 3.90), ("Cold Brew", "coffee", 4.20),
    ("Chai Latte", "tea", 3.70), ("Green Tea", "tea", 2.60), ("Hot Chocolate", "other drinks", 3.40),
    ("Croissant", "bakery", 2.20), ("Pain au Chocolat", "bakery", 2.60), ("Bagel", "bakery", 3.20),
    ("Banana Bread", "bakery", 2.90), ("Coffee Beans 250g", "retail", 9.90),
]
TIERS = ["bronze", "silver", "gold"]
PAYMENT_METHODS = [("card", 0.62), ("app", 0.23), ("cash", 0.15)]
STATUS_WEIGHTS = [("completed", 0.915), ("cancelled", 0.045), ("returned", 0.04)]
HOUR_WEIGHTS = {7: 8, 8: 14, 9: 12, 10: 9, 11: 8, 12: 10, 13: 9, 14: 7, 15: 7, 16: 6, 17: 5, 18: 3, 19: 2}

# Daily incremental loading
@dataclass
class State:
    next_customer_id: int = 1
    next_order_id: int = 100001
    next_order_item_id: int = 1
    next_payment_id: int = 1
    last_date: str | None = None
    customers: dict = field(default_factory=dict)   # id -> current customer record
    products: dict = field(default_factory=dict)    # id -> current product record


def weighted(rng: random.Random, pairs):
    values, weights = zip(*pairs)
    return rng.choices(values, weights=weights, k=1)[0]

#creates data quality issues
def messy(rng: random.Random, text: str) -> str:
    """Return text with occasional casing / whitespace problems (source-system noise)."""
    r = rng.random()
    if r < 0.03:
        return text.upper()
    if r < 0.06:
        return text.lower()
    if r < 0.09:
        return f"  {text} "
    return text

#creates new customers
def new_customer(rng, state: State, signup: date, ts: datetime) -> dict:
    cid = state.next_customer_id
    state.next_customer_id += 1
    first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
    email = "" if rng.random() < 0.01 else f"{first}.{last}{cid}@example.com".lower()   # -> 1% data quality issues among customer mail
    rec = {
        "customer_id": cid,
        "first_name": messy(rng, first),
        "last_name": messy(rng, last),
        "email": email,
        "city": messy(rng, rng.choice(CITIES)),
        "signup_date": signup.isoformat(),
        "loyalty_tier": "bronze",
        "updated_at": ts.isoformat(sep=" "),
    }
    state.customers[str(cid)] = rec
    return rec

#creates init products tables
def init_products(state: State, ts: datetime):
    for pid, (name, cat, price) in enumerate(PRODUCTS, start=1):
        state.products[str(pid)] = {
            "product_id": pid, "product_name": name, "category": cat,
            "unit_price": f"{price:.2f}", "is_active": "true", "updated_at": ts.isoformat(sep=" "),
        }

#stimulate days
def simulate_day(rng: random.Random, state: State, day: date, base_orders: float, out: dict,
                 allow_price_changes: bool = True):
    """Append one day of orders, items and payments to `out`, and mutate customer/product state."""
    day_start = datetime.combine(day, datetime.min.time())

    # 1) New customers sign up (about 2 per day)
    for _ in range(rng.choices([0, 1, 2, 3, 4], weights=[10, 25, 30, 20, 15])[0]):
        new_customer(rng, state, day, day_start + timedelta(hours=rng.randint(7, 19)))

    # 2) Some existing customers change tier or city (drives SCD2 snapshots)
    ids = list(state.customers.keys())
    for cid in rng.sample(ids, k=min(len(ids), rng.randint(0, 3))):
        c = state.customers[cid]
        if c["loyalty_tier"] != "gold" and rng.random() < 0.8:
            c["loyalty_tier"] = TIERS[TIERS.index(c["loyalty_tier"]) + 1]
        else:
            c["city"] = messy(rng, rng.choice(CITIES))
        c["updated_at"] = (day_start + timedelta(hours=rng.randint(8, 20), minutes=rng.randint(0, 59))).isoformat(sep=" ")

    # 3) Rare price change (about once a month). Not during the history backfill:
    #    the backfill only exports the final product state, so a historical price
    #    change could never be captured by a snapshot.
    if allow_price_changes and rng.random() < 0.033:
        p = state.products[str(rng.randint(1, len(PRODUCTS)))]
        p["unit_price"] = f"{float(p['unit_price']) + rng.choice([0.10, 0.20, 0.30]):.2f}"
        p["updated_at"] = (day_start + timedelta(hours=6)).isoformat(sep=" ")

    # 4) Orders: weekends busier, December busier
    factor = (1.25 if day.weekday() >= 5 else 1.0) * (1.2 if day.month == 12 else 1.0)
    n_orders = max(1, int(rng.gauss(base_orders * factor, base_orders * 0.15)))
    customer_ids = [int(k) for k in state.customers.keys()]
    hours, hour_w = zip(*HOUR_WEIGHTS.items())

    for _ in range(n_orders):
        oid = state.next_order_id # -> Creates order id unique value
        state.next_order_id += 1
        ts = day_start + timedelta(hours=rng.choices(hours, weights=hour_w)[0],
                                   minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))
        status = weighted(rng, STATUS_WEIGHTS)
        customer_id = 0 if rng.random() < 0.08 else rng.choice(customer_ids)
        store = weighted(rng, [(STORES[0][0], 0.45), (STORES[1][0], 0.35), (STORES[2][0], 0.20)])
        order_row = {"order_id": oid, "customer_id": customer_id, "order_ts": ts.isoformat(sep=" "),
                     "status": messy(rng, status), "store": messy(rng, store)}
        out["raw_orders"].append(order_row)
        if rng.random() < 0.003:                      # duplicate event row
            out["raw_orders"].append(dict(order_row))

        items_total_cents = 0
        for _ in range(rng.choices([1, 2, 3, 4], weights=[45, 35, 15, 5])[0]):
            pid = rng.randint(1, len(PRODUCTS))
            qty = rng.choices([1, 2, 3], weights=[85, 12, 3])[0]
            out["raw_order_items"].append({"order_item_id": state.next_order_item_id, "order_id": oid,
                                           "product_id": pid, "quantity": qty})
            state.next_order_item_id += 1
            items_total_cents += round(float(state.products[str(pid)]["unit_price"]) * 100) * qty

        if status == "cancelled":
            continue                                  # cancelled orders are never paid
        amount = items_total_cents
        if rng.random() < 0.0015:                     # payment mismatch
            amount = max(50, amount + rng.choice([-250, -100, 100, 250]))
            out["_planted_mismatches"] += 1
        delay = timedelta(minutes=rng.randint(0, 5))
        if rng.random() < 0.02:                       # late-arriving payment
            delay = timedelta(days=rng.randint(1, 3), minutes=rng.randint(0, 600))
        out["raw_payments"].append({"payment_id": state.next_payment_id, "order_id": oid,
                                    "payment_method": weighted(rng, PAYMENT_METHODS),
                                    "amount_cents": amount, "created_at": (ts + delay).isoformat(sep=" ")})
        state.next_payment_id += 1


def write_csv(path: Path, rows: list[dict], columns: list[str]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


COLUMNS = {
    "raw_orders": ["order_id", "customer_id", "order_ts", "status", "store"],
    "raw_order_items": ["order_item_id", "order_id", "product_id", "quantity"],
    "raw_payments": ["payment_id", "order_id", "payment_method", "amount_cents", "created_at"],
    "raw_customers": ["customer_id", "first_name", "last_name", "email", "city", "signup_date",
                      "loyalty_tier", "updated_at"],
    "raw_products": ["product_id", "product_name", "category", "unit_price", "is_active", "updated_at"],
    "raw_stores": ["store_name", "city", "opened_date"],
}


def load_state(path: Path) -> State:
    if path.exists():
        return State(**json.loads(path.read_text(encoding="utf-8")))
    return State()


def save_state(path: Path, state: State):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(state), ensure_ascii=False), encoding="utf-8")


def run(mode: str, out_dir: Path, start: date, end: date, seed: int, base_orders: float) -> dict:
    state_path = out_dir / "_state.json"
    state = load_state(state_path) if mode == "daily" else State()
    if mode == "daily" and state.last_date is None:
        raise SystemExit("No state found. Run --mode history first.")
    if mode == "daily" and date.fromisoformat(state.last_date) >= start:
        raise SystemExit(f"{start} already generated (last date {state.last_date}). Choose a later date.")

    rng = random.Random(f"{seed}-{start.isoformat()}")   # deterministic per run
    if mode == "history":
        init_products(state, datetime.combine(start, datetime.min.time()))
        for _ in range(1200):                             # existing customer base
            new_customer(rng, state, start - timedelta(days=rng.randint(30, 900)),
                         datetime.combine(start, datetime.min.time()))

    out = {k: [] for k in ("raw_orders", "raw_order_items", "raw_payments")}
    out["_planted_mismatches"] = 0
    day = start
    while day <= end:
        simulate_day(rng, state, day, base_orders, out, allow_price_changes=(mode == "daily"))
        day += timedelta(days=1)
    state.last_date = end.isoformat()

    label = f"history_{start}_{end}" if mode == "history" else end.isoformat()
    target = out_dir / label
    for table in ("raw_orders", "raw_order_items", "raw_payments"):
        write_csv(target / f"{table}.csv", out[table], COLUMNS[table])
    # Full extracts of the "current state" tables (overwritten in the source system)
    write_csv(target / "raw_customers.csv", list(state.customers.values()), COLUMNS["raw_customers"])
    write_csv(target / "raw_products.csv", list(state.products.values()), COLUMNS["raw_products"])
    write_csv(target / "raw_stores.csv",
              [{"store_name": s, "city": c, "opened_date": d} for s, c, d in STORES], COLUMNS["raw_stores"])
    save_state(state_path, state)

    summary = {"folder": str(target),
               **{t: len(out[t]) for t in ("raw_orders", "raw_order_items", "raw_payments")},
               "raw_customers": len(state.customers), "raw_products": len(state.products),
               "planted_payment_mismatches": out["_planted_mismatches"]}
    return summary


def main():
    p = argparse.ArgumentParser(description="Generate synthetic coffee-shop data.")
    p.add_argument("--mode", choices=["history", "daily"], required=True)
    p.add_argument("--start", type=date.fromisoformat, help="history: first day (YYYY-MM-DD)")
    p.add_argument("--end", type=date.fromisoformat, help="history: last day (YYYY-MM-DD)")
    p.add_argument("--date", type=date.fromisoformat, help="daily: day to generate (YYYY-MM-DD)")
    p.add_argument("--out", type=Path, default=Path("data/output"))
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--orders-per-day", type=float, default=27.0)
    a = p.parse_args()

    if a.mode == "history":
        if not (a.start and a.end):
            p.error("--start and --end are required for history mode")
        summary = run("history", a.out, a.start, a.end, a.seed, a.orders_per_day)
    else:
        if not a.date:
            p.error("--date is required for daily mode")
        summary = run("daily", a.out, a.date, a.date, a.seed, a.orders_per_day)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()


# Scenario	- Where Generated	- What You Do in dbt
# Duplicate Orders -	rng.random() < 0.003 -	Deduplicate
# Guest Customers -	customer_id = 0	 - Convert to NULL / Guest Record
# Bad Casing - 	messy()	trim(), initcap()
# Missing Email	- email=""	 - Validation Tests
# SCD2 Customer Changes - 	loyalty tier/city updates	- Snapshots
# Product Price Changes - 	price updates	 - Snapshots
# Payment Mismatch - 	mismatch logic - 	Data Tests
# Late Payments	- delay logic	- Incremental Models
# Returned Orders -	status logic -	Business KPIs
# Seasonal Peaks	- weekends/December	 - Analytics
