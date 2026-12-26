from types import SimpleNamespace as Case

from app.insights import missing


def test_missing_evidence():
    case = Case(dispute_type="item_not_received", removed=["tracking"],
                tracking_number="T", delivered_at=1, payments=[])
    assert missing(case) == ["tracking"]
