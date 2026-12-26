"""Read-only details for the UI."""
from app import db

SQL = """
SELECT d.id, o.id, c.name, o.item, d.opened_on, x.id, x.human_action
FROM disputes d
JOIN orders o ON o.id = d.order_id
JOIN customers c ON c.id = o.customer_id
LEFT JOIN LATERAL (SELECT id, human_action FROM decisions
    WHERE dispute_id = d.id AND visitor_id = %s
    ORDER BY id DESC LIMIT 1) x ON true
WHERE d.visitor_id IS NULL OR d.visitor_id = %s
"""
STATUS = {"approve": "Approved", "edit": "Edited", "reject": "Rejected"}


def missing(case):
    gone = set(case.removed)
    if case.dispute_type == "charged_twice":
        return ["payments"] if "payments" in gone or not case.payments else []
    found = []
    if "tracking" in gone or not case.tracking_number:
        found.append("tracking")
    if "delivery" in gone or not case.delivered_at:
        found.append("delivery")
    return found


def details(visitor):
    with db.connect() as conn:
        rows = conn.execute(SQL, (visitor, visitor)).fetchall()
    return {r[0]: {"order_id": r[1], "customer": r[2], "item": r[3],
                   "opened_on": r[4],
                   "status": "Not run" if r[5] is None
                   else STATUS.get(r[6], "Awaiting review")} for r in rows}
