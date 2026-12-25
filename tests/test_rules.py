from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.rules import Case, decide, priority

TODAY = date(2026, 12, 25)
FIFTY = Decimal("50.00")


def make(**changes):
    values = dict(
        id=1, dispute_type="item_not_received", amount=FIFTY,
        deadline=TODAY + timedelta(days=5), order_amount=FIFTY,
        shipping_address="A", tracking_number="T1", delivery_address="A",
        shipment_status="delivered", delivered_at=TODAY, removed=[],
        payments=[FIFTY])
    values.update(changes)
    return Case(**values)


TWICE = {"dispute_type": "charged_twice"}


@pytest.mark.parametrize("changes, expected", [
    ({}, "FIGHT"),
    ({"tracking_number": None}, "NEEDS_PROOF"),
    ({"removed": ["tracking"]}, "NEEDS_PROOF"),
    ({"removed": ["delivery"]}, "NEEDS_PROOF"),
    ({"delivery_address": "B"}, "NEEDS_PROOF"),
    ({"shipment_status": "shipped", "delivered_at": None}, "NEEDS_PROOF"),
    ({"shipment_status": "lost"}, "ACCEPT"),
    ({"order_amount": Decimal("40")}, "NEEDS_PROOF"),
    (TWICE, "FIGHT"),
    ({**TWICE, "payments": [FIFTY, FIFTY]}, "ACCEPT"),
    ({**TWICE, "payments": [FIFTY, Decimal("10")]}, "NEEDS_PROOF"),
    ({**TWICE, "payments": []}, "NEEDS_PROOF"),
    ({**TWICE, "removed": ["payments"]}, "NEEDS_PROOF"),
    ({"deadline": TODAY}, "FIGHT"),
    ({"deadline": TODAY - timedelta(days=1)}, "ACCEPT"),
])
def test_decide(changes, expected):
    assert decide(make(**changes), TODAY)[0] == expected


def test_expired_has_zero_priority():
    case = make(deadline=TODAY - timedelta(days=1))
    assert priority(case, "ACCEPT", TODAY) == 0


def test_sooner_deadline_ranks_higher():
    soon = make(deadline=TODAY + timedelta(days=1))
    assert priority(soon, "FIGHT", TODAY) > priority(make(), "FIGHT", TODAY)