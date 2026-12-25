from app.dashboard import by_priority, first_come


def case(number, days_left, priority):
    return {"id": number, "days_left": days_left, "priority": priority,
            "minutes": 30, "amount": 10}


def test_urgent_case_is_not_left_behind():
    cases = [case(1, 5, 1), case(2, 0, 2)]
    assert len(by_priority(cases, 30)) == 2
    assert len(first_come(cases, 30)) == 1


def test_expired_case_is_never_met():
    cases = [case(1, -1, 9)]
    assert by_priority(cases, 30) == [] and first_come(cases, 30) == []


def test_impossible_case_is_skipped():
    assert by_priority([case(1, 0, 1)], 10) == []