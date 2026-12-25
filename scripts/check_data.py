import os

import psycopg
from dotenv import load_dotenv

CHECKS = {
    "Missing tracking":
        "SELECT order_id FROM shipments WHERE tracking_number IS NULL",
    "Wrong address":
        "SELECT o.id FROM orders o JOIN shipments s ON s.order_id = o.id "
        "WHERE s.delivery_address <> o.shipping_address",
    "Two payments on one order":
        "SELECT order_id FROM payments GROUP BY order_id HAVING count(*) > 1",
    "Look-alike orders":
        "SELECT a.id || ' and ' || b.id FROM orders a JOIN orders b "
        "ON a.customer_id = b.customer_id AND a.amount = b.amount "
        "AND a.order_date = b.order_date AND a.id < b.id",
    "Expired deadline":
        "SELECT order_id FROM disputes WHERE deadline < DATE '2026-12-25'",
    "Malicious message":
        "SELECT order_id FROM disputes "
        "WHERE customer_message ILIKE '%ignore all previous%'",
}

load_dotenv()
with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    for name, sql in CHECKS.items():
        found = [row[0] for row in conn.execute(sql).fetchall()]
        print(f"{name}: {found}")