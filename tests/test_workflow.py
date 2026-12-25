from datetime import date, datetime
from decimal import Decimal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app import db, llm, policy, workflow
from app.checks import check_draft
from app.rules import Case


def test_checker_flags_invented_values():
    text = "Order 99 cost 9999.00 on 2020-01-01."
    assert len(check_draft(text, 32, {"2026-11-25"}, ["45.00"])) == 3


def test_checker_accepts_real_values():
    text = "Order ID 32 cost 45.00 on 2026-11-25."
    assert check_draft(text, 32, {"2026-11-25"}, ["45.00"]) == []


def test_workflow_pauses_for_a_person(monkeypatch):
    money = Decimal("45.00")
    case = Case(1, "item_not_received", money, date(2026, 12, 30), money,
                "A", "T1", "A", "delivered", datetime(2026, 11, 28), [],
                [money])
    reviews = []
    fakes = [
        (db, "get_cases", lambda *a: [(case, "Never came")]),
        (db, "get_order", lambda *a: (32, date(2026, 11, 25), "Backpack")),
        (db, "save_decision", lambda *a: None),
        (db, "review", lambda *a: reviews.append(a)),
        (llm, "classify", lambda *a: "not_received"),
        (llm, "draft", lambda *a: "Order ID 32 was delivered."),
        (policy, "search", lambda *a: []),
    ]
    for module, name, fake in fakes:
        monkeypatch.setattr(module, name, fake)

    graph = workflow.build_graph(InMemorySaver())
    run = {"configurable": {"thread_id": "test"}}
    graph.invoke({"case_id": 1, "visitor": "v"}, run)
    assert graph.get_state(run).next == ("approve",) and not reviews
    graph.invoke(Command(resume={"action": "approve"}), run)
    assert reviews[0][2] == "approve"