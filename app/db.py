import os

import psycopg

from app.rules import Case

SELECT = """
SELECT d.id, d.dispute_type, d.amount, d.deadline, o.amount,
       o.shipping_address, s.tracking_number, s.delivery_address,
       s.status, s.delivered_at, d.removed_evidence,
       ARRAY(SELECT p.amount FROM payments p
             WHERE p.order_id = o.id AND p.status = 'captured'),
       d.customer_message
FROM disputes d
JOIN orders o ON o.id = d.order_id
LEFT JOIN shipments s ON s.order_id = o.id
WHERE (d.visitor_id IS NULL OR d.visitor_id = %s)
"""


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"])


def get_cases(visitor, case_id=None):
    sql, params = SELECT, [visitor]
    if case_id is not None:
        sql += " AND d.id = %s"
        params.append(case_id)
    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [(Case(*row[:12]), row[12]) for row in rows]


def copy_case(source_id, visitor, removed):
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO disputes (order_id, dispute_type, amount, "
            "customer_message, opened_on, deadline, visitor_id, "
            "removed_evidence) SELECT order_id, dispute_type, amount, "
            "customer_message, opened_on, deadline, %s, %s::text[] "
            "FROM disputes WHERE id = %s AND visitor_id IS NULL RETURNING id",
            (visitor, removed, source_id)).fetchone()
    return row[0] if row else None


def log(conn, case_id, visitor, event):
    conn.execute(
        "INSERT INTO audit_log (dispute_id, visitor_id, event) "
        "VALUES (%s, %s, %s)", (case_id, visitor, event))


def save_decision(case_id, visitor, recommendation, reason, draft=None):
    with connect() as conn:
        conn.execute(
            "INSERT INTO decisions (dispute_id, visitor_id, recommendation, "
            "reason, draft) VALUES (%s, %s, %s, %s, %s)",
            (case_id, visitor, recommendation, reason, draft))
        log(conn, case_id, visitor, "recommended")


def get_order(case_id):
    with connect() as conn:
        return conn.execute(
            "SELECT o.id, o.order_date, o.item FROM orders o "
            "JOIN disputes d ON d.order_id = o.id WHERE d.id = %s",
            (case_id,)).fetchone()

def review(case_id, visitor, action, final_reply):
    with connect() as conn:
        row = conn.execute(
            "UPDATE decisions SET human_action = %s, final_reply = %s, "
            "reviewed_at = now() WHERE id = (SELECT id FROM decisions "
            "WHERE dispute_id = %s AND visitor_id = %s "
            "ORDER BY id DESC LIMIT 1) AND human_action IS NULL RETURNING id",
            (action, final_reply, case_id, visitor)).fetchone()
        if row:
            log(conn, case_id, visitor, action)
    return row is not None