import csv
import json
import time
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

from app import config, db, llm, workflow
from app.rules import Case

load_dotenv()
rows = list(csv.DictReader(open("eval/cases.csv", encoding="utf-8")))
if any(not r["expected"] or not r["expected_section"] for r in rows):
    raise SystemExit("Fill in every expected answer first.")

cache_file = Path("eval/results.json")
cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
db.get_order = lambda i: (i, date(2026, 11, 25), "Backpack")

for r in rows:
    if r["id"] in cache:
        continue
    case = Case(
        int(r["id"]), r["type"], Decimal(r["amount"]),
        config.TODAY + timedelta(days=int(r["days_left"])),
        Decimal(r["order_amount"]), "A",
        "T1" if r["tracking"] == "yes" else None,
        "A" if r["address"] == "match" else "B", r["status"],
        datetime(2026, 11, 28) if r["status"] == "delivered" else None, [],
        [] if r["payments"] == "none"
        else [Decimal(p) for p in r["payments"].split("|")])
    workflow.load = lambda s: (case, "")
    state = {"case_id": case.id}
    for step in (workflow.fetch, workflow.retrieve, workflow.decide_step,
                 workflow.write, workflow.check):
        state.update(step(state))
    cache[r["id"]] = state
    cache_file.write_text(json.dumps(state and cache, indent=2))
    print("done", r["id"])
    time.sleep(10)  # stay under free limits

total = len(rows)
pairs = [(cache[r["id"]]["recommendation"], r["expected"]) for r in rows]
print("Correct:", sum(a == b for a, b in pairs), "of", total)
print("Fight everything:", sum(b == "FIGHT" for _, b in pairs), "of", total)
for choice in ("FIGHT", "ACCEPT"):
    print("Wrong", choice, sum(a == choice != b for a, b in pairs))
hits = sum(r["expected_section"] in
           [p["section"] for p in cache[r["id"]]["policy"]] for r in rows)
print("Policy in top 3:", hits, "of", total)
print("Drafts with checker warnings:",
      sum(bool(cache[r["id"]]["warnings"]) for r in rows))
Path("eval/drafts.txt").write_text("\n\n".join(
    f"--- {r['id']} ---\n{cache[r['id']]['draft']}" for r in rows),
    encoding="utf-8")