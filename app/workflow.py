import json
import os
from contextlib import contextmanager
from typing import TypedDict

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app import config, db, llm, policy
from app.checks import check_draft
from app.rules import decide


class State(TypedDict, total=False):
    case_id: int
    visitor: str
    category: str
    facts: dict
    policy: list
    recommendation: str
    reason: str
    draft: str
    warnings: list


def load(state):
    return db.get_cases(state["visitor"], state["case_id"])[0]


def classify(state):
    return {"category": llm.classify(load(state)[1])}


def fetch(state):
    case, _ = load(state)
    order_id, order_date, item = db.get_order(case.id)
    facts = {"order_id": order_id, "order_date": str(order_date),
             "item": item, "dispute_type": case.dispute_type,
             "amount": str(case.amount), "deadline": str(case.deadline)}
    if "tracking" not in case.removed:
        facts["tracking_number"] = case.tracking_number
    if "delivery" not in case.removed:
        facts.update(
            shipment_status=case.shipment_status,
            shipping_address=case.shipping_address,
            delivery_address=case.delivery_address,
            delivered_on=str(case.delivered_at.date())
            if case.delivered_at else None)
    if "payments" not in case.removed:
        facts["payment_amounts"] = [str(p) for p in case.payments]
    return {"facts": facts}


def retrieve(state):
    facts = state["facts"]
    question = facts["dispute_type"].replace("_", " ")
    if facts["deadline"] < str(config.TODAY):
        question += ", response deadline has passed"
    elif facts["dispute_type"] == "charged_twice":
        question += f", payments: {len(facts.get('payment_amounts', []))}"
    else:
        question += (f", tracking: {facts.get('tracking_number')}, "
                     f"status: {facts.get('shipment_status')}")
    rows = policy.search(question)
    return {"policy": [{"document": d, "section": s, "text": t}
                       for d, s, t in rows]}


def decide_step(state):
    choice, reason = decide(load(state)[0], config.TODAY)
    return {"recommendation": choice, "reason": reason}


def write(state):
    keys = ("facts", "policy", "recommendation", "reason")
    return {"draft": llm.draft(json.dumps({k: state[k] for k in keys}))}


def check(state):
    facts = state["facts"]
    dates = {facts["order_date"], facts["deadline"],
             facts.get("delivered_on")}
    amounts = [facts["amount"], *facts.get("payment_amounts", [])]
    return {"warnings": check_draft(
        state["draft"], facts["order_id"], dates, amounts)}


def save(state):
    db.save_decision(state["case_id"], state["visitor"],
                     state["recommendation"], state["reason"], state["draft"])
    return {}


def approve(state):
    answer = interrupt({"draft": state["draft"]})  # waits for a person
    action = answer["action"]
    final = {"approve": state["draft"],
             "edit": answer.get("final_reply")}.get(action)
    db.review(state["case_id"], state["visitor"], action, final)
    return {}


def build_graph(checkpointer):
    builder = StateGraph(State)
    previous = START
    for name, step in [
            ("classify", classify), ("fetch", fetch), ("retrieve", retrieve),
            ("decide", decide_step), ("write", write), ("check", check),
            ("save", save), ("approve", approve)]:
        builder.add_node(name, step)
        builder.add_edge(previous, name)
        previous = name
    builder.add_edge(previous, END)
    return builder.compile(checkpointer=checkpointer)


@contextmanager
def open_graph():
    url = os.environ["DATABASE_URL"]
    with PostgresSaver.from_conn_string(url) as saver:
        yield build_graph(saver)