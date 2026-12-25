import os
from datetime import date

import psycopg
from dotenv import load_dotenv

from app.rules import Case, decide, priority

TODAY = date(2026, 12, 25)
SQL = """
SELECT d.id, d.dispute_type, d.amount, d.deadline, o.amount,
       o.shipping_address, s.tracking_number, s.delivery_address,
       s.status, s.delivered_at, d.removed_evidence,
       ARRAY(SELECT p.amount FROM payments p
             WHERE p.order_id = o.id AND p.status = 'captured')
FROM disputes d
JOIN orders o ON o.id = d.order_id
LEFT JOIN shipments s ON s.order_id = o.id
WHERE d.visitor_id IS NULL
"""

load_dotenv()
with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    cases = [Case(*row) for row in conn.execute(SQL).fetchall()]

results = []
for case in cases:
    choice, reason = decide(case, TODAY)
    results.append((priority(case, choice, TODAY), case.id, choice, reason))

for score, case_id, choice, reason in sorted(results, reverse=True):
    print(case_id, choice, score, reason)