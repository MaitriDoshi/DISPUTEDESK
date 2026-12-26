import json
import logging
import os
import secrets
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path as FilePath
from typing import Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Path, Query
from langgraph.types import Command
from pydantic import BaseModel, Field

from app import dashboard as stats
from app import insights

from app import config, db
from app.rules import decide, priority
from app.workflow import open_graph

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


def summary(case, cost=config.STAFF_COST_PER_HOUR):
    choice, reason = decide(case, config.TODAY)
    return {"id": case.id, "type": case.dispute_type, "amount": case.amount,
            "deadline": case.deadline, "recommendation": choice,
            "reason": reason,
            "priority": priority(case, choice, config.TODAY, cost)}


def thread(visitor, case_id):
    return {"configurable": {"thread_id": f"{visitor}:{case_id}"}}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/cases", dependencies=protected)
def list_cases(visitor: str = Depends(visitor_id),
               cost_per_hour: Decimal = Query(
                   config.STAFF_COST_PER_HOUR, ge=0, le=1000)):
    rows = [summary(case, cost_per_hour) for case, _ in db.get_cases(visitor)]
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


@app.post("/cases/{case_id}/run", dependencies=protected)
def run_case(case_id: int = CaseId, visitor: str = Depends(visitor_id)):
    find(case_id, visitor)
    try:
        with open_graph() as graph:
            run = thread(visitor, case_id)
            saved = graph.get_state(run)
            cached = ("warnings" in saved.values
                      and saved.next in ((), ("approve",)))
            if cached:
                state = saved.values
            elif db.use_ai_call(case_id, visitor):
                state = graph.invoke(
                    {"case_id": case_id, "visitor": visitor}, run)
            else:
                raise HTTPException(429, "AI limit reached. "
                                         "Try the saved example.")
    except HTTPException:
        raise
    except Exception:
        logging.exception("Workflow failed")
        raise HTTPException(503, "The AI step failed or hit its limit. "
                                 "Your case is safe, so try again later.")
    keys = ("category", "recommendation", "reason", "policy", "draft",
            "warnings")
    return {**{key: state.get(key) for key in keys}, "cached": cached}


@app.post("/cases/{case_id}/decision", dependencies=protected)
def record_decision(body: Review, case_id: int = CaseId,
                    visitor: str = Depends(visitor_id)):
    find(case_id, visitor)
    if body.action == "edit" and not (body.final_reply or "").strip():
        raise HTTPException(422, "An edit needs the edited reply")
    with open_graph() as graph:
        run = thread(visitor, case_id)
        if "approve" not in graph.get_state(run).next:
            raise HTTPException(409, "Run the case first, or it is reviewed")
        graph.invoke(Command(resume=body.model_dump()), run)
    return {"saved": True}


@app.post("/reset", dependencies=protected)
def reset(visitor: str = Depends(visitor_id)):
    with open_graph() as graph:
        for case_id in db.reset_visitor(visitor):
            graph.checkpointer.delete_thread(f"{visitor}:{case_id}")
    return {"reset": True}


@app.get("/example", dependencies=protected)
def example():
    path = FilePath("app/saved_example.json")
    return json.loads(path.read_text(encoding="utf-8"))

@app.get("/dashboard", dependencies=protected)
def dashboard(staff_minutes: int = Query(15, ge=1, le=480)):
    rows = []
    for case, _ in db.get_cases(""):  # shared samples only
        row = summary(case)
        row["days_left"] = (case.deadline - config.TODAY).days
        row["minutes"] = config.HANDLING_MINUTES[row["recommendation"]]
        rows.append(row)
    saved = (config.HANDLING_MINUTES["FIGHT"]
             - config.HANDLING_MINUTES["ACCEPT"])
    return {**stats.report(rows, staff_minutes, saved),
            "prep_times": stats.prep_times()}


@app.get("/queue", dependencies=protected)
def queue(visitor: str = Depends(visitor_id),
          cost_per_hour: Decimal = Query(
              config.STAFF_COST_PER_HOUR, ge=0, le=1000)):
    extra = insights.details(visitor)
    rows = [{**summary(case, cost_per_hour), **extra.get(case.id, {}),
             "days_left": (case.deadline - config.TODAY).days,
             "missing": insights.missing(case)}
            for case, _ in db.get_cases(visitor)]
    return sorted(rows, key=lambda r: r["priority"], reverse=True)


@app.get("/cases/{case_id}/workflow", dependencies=protected)
def workflow_state(case_id: int = CaseId,
                   visitor: str = Depends(visitor_id)):
    find(case_id, visitor)
    with open_graph() as graph:
        saved = graph.get_state(thread(visitor, case_id))
    keys = ("category", "policy", "draft", "warnings")
    return {**{key: saved.values.get(key) for key in keys},
            "started": bool(saved.values), "next": list(saved.next),
            "failed": any(task.error for task in saved.tasks)}
