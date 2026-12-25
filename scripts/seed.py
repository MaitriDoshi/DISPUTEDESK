"""Loads MADE-UP data only. No real people or companies."""
import os
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import psycopg
from dotenv import load_dotenv
from tricky_cases import add_tricky_cases

SEED = 42
TODAY = date(2026, 12, 25)  # fixed, so results never drift
ITEMS = ["Headphones", "Desk lamp", "Backpack", "Keyboard", "Water bottle"]
STREETS = ["Sample Street", "Demo Road", "Example Lane"]


def seed(conn):
    rng = random.Random(SEED)

    # Deletes existing sample data so reruns give the same result
    conn.execute(
        "TRUNCATE customers, orders, payments, shipments, disputes, "
        "decisions, audit_log RESTART IDENTITY CASCADE"
    )

    customers = []
    for n in range(1, 16):
        customer_id = conn.execute(
            "INSERT INTO customers (name, email) VALUES (%s, %s) RETURNING id",
            (f"Test Customer {n}", f"customer{n}@example.com"),
        ).fetchone()[0]
        address = f"{rng.randint(1, 99)} {rng.choice(STREETS)}, Testville"
        customers.append((customer_id, address))

    for n in range(1, 31):
        customer_id, address = rng.choice(customers)
        order_date = TODAY - timedelta(days=rng.randint(20, 90))
        amount = Decimal(rng.randint(500, 20000)) / 100

        order_id = conn.execute(
            "INSERT INTO orders (customer_id, order_date, item, amount, "
            "shipping_address) VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (customer_id, order_date, rng.choice(ITEMS), amount, address),
        ).fetchone()[0]

        paid_at = datetime.combine(order_date, time(rng.randint(8, 20), 0))
        conn.execute(
            "INSERT INTO payments (order_id, amount, paid_at, "
            "transaction_ref, status) VALUES (%s, %s, %s, %s, %s)",
            (order_id, amount, paid_at, f"TEST-TXN-{n:04d}", "captured"),
        )
        conn.execute(
            "INSERT INTO shipments (order_id, tracking_number, "
            "delivery_address, status, delivered_at) "
            "VALUES (%s, %s, %s, %s, %s)",
            (order_id, f"TEST-TRK-{n:04d}", address, "delivered",
             paid_at + timedelta(days=rng.randint(2, 7))),
        )
     
    add_tricky_cases(conn, TODAY)
if __name__ == "__main__":
    load_dotenv()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        seed(conn)
        for table in ("customers", "orders", "payments", "shipments", "disputes"):
            count = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            print(table, count)
        total = conn.execute("SELECT sum(amount) FROM orders").fetchone()[0]
        print("Total order value:", total)