import os
import secrets
from dataclasses import asdict
from typing import Literal

import logging

from langgraph.types import Command

from app.workflow import open_graph

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Path
from pydantic import BaseModel, Field

from app import config, db
from app.rules import decide, priority

load_dotenv()
app = FastAPI(title="DisputeDesk (made-up data)")


def require_key(x_api_key: str = Header("")):
    expected = os.environ.get("API_KEY", "")
    if not expected or not secrets.compare_digest(
            x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Invalid API key")


def visitor_id(x_visitor_id: str = Header(pattern=r"^[A-Za-z0-9_-]{8,64}$")):
    return x_visitor_id


CaseId = Path(gt=0, le=2147483647)
protected = [Depends(require_key)]


class NewCase(BaseModel):
    source_case_id: int = Field(gt=0, le=2147483647)
    removed_evidence: list[Literal["tracking", "delivery", "payments"]] = []


class Review(BaseModel):
    action: Literal["approve", "edit", "reject"]
    final_reply: str | None = Field(None, max_length=5000)


def find(case_id, visitor):
    found = db.get_cases(visitor, case_id)
    if not found:
        raise HTTPException(404, "Case not found")
    return found[0]


def summary(case):
    choice, reason = decide(case, config.TODAY)
    return {"id": case.id, "type": case.dispute_type, "amount": case.amount,
            "deadline": case.deadline, "recommendation": choice,
            "reason": reason,
            "priority": priority(case, choice, config.TODAY)}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/cases", dependencies=protected)
def list_cases(visitor: str = Depends(visitor_id)):
    rows = [summary(case) for case, _ in db.get_cases(visitor)]
    return sorted(rows, key=lambda r: r["priority"], reverse=True)


@app.get("/cases/{case_id}", dependencies=protected)
def view_case(case_id: int = CaseId, visitor: str = Depends(visitor_id)):
    case, message = find(case_id, visitor)
    evidence = asdict(case)
    if "tracking" in case.removed:
        evidence["tracking_number"] = None
    if "delivery" in case.removed:
        evidence.update(delivery_address=None, shipment_status=None,
                        delivered_at=None)
    if "payments" in case.removed:
        evidence["payments"] = []
    return {**summary(case), "customer_message": message,
            "evidence": evidence}


@app.post("/cases", status_code=201, dependencies=protected)
def create_case(body: NewCase, visitor: str = Depends(visitor_id)):
    new_id = db.copy_case(body.source_case_id, visitor, body.removed_evidence)
    if new_id is None:
        raise HTTPException(404, "Sample case not found")
    return {"id": new_id}


def thread(visitor, case_id):
    return {"configurable": {"thread_id": f"{visitor}:{case_id}"}}


@app.post("/cases/{case_id}/run", dependencies=protected)
def run_case(case_id: int = CaseId, visitor: str = Depends(visitor_id)):
    find(case_id, visitor)
    try:
        with open_graph() as graph:
            state = graph.invoke({"case_id": case_id, "visitor": visitor},
                                 thread(visitor, case_id))
    except Exception:
        logging.exception("Workflow failed")
        raise HTTPException(503, "The AI step failed or hit its limit. "
                                 "Your case is safe, so try again later.")
    keys = ("category", "recommendation", "reason", "policy", "draft",
            "warnings")
    return {key: state.get(key) for key in keys}


@app.post("/cases/{case_id}/decision", dependencies=protected)
def record_decision(body: Review, case_id: int = CaseId,
                    visitor: str = Depends(visitor_id)):
    find(case_id, visitor)
    if body.action == "edit" and not (body.final_reply or "").strip():
        raise HTTPException(422, "An edit needs the edited reply")
    with open_graph() as graph:
        config_ = thread(visitor, case_id)
        if "approve" not in graph.get_state(config_).next:
            raise HTTPException(409, "Run the case first, or it is reviewed")
        graph.invoke(Command(resume=body.model_dump()), config_)
    return {"saved": True}