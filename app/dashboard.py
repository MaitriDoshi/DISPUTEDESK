import csv
from pathlib import Path


def all_on_time(cases, per_day):
    used = 0
    for case in sorted(cases, key=lambda c: c["days_left"]):
        used += case["minutes"]
        if used > (case["days_left"] + 1) * per_day:
            return False
    return True


def by_priority(cases, per_day):
    chosen = []
    for case in sorted(cases, key=lambda c: c["priority"], reverse=True):
        if case["days_left"] >= 0 and all_on_time(chosen + [case], per_day):
            chosen.append(case)
    return chosen


def first_come(cases, per_day):
    used, done = 0, []
    for case in sorted(cases, key=lambda c: c["id"]):
        finish = used + case["minutes"]
        if case["days_left"] >= 0 and finish <= (case["days_left"] + 1) * per_day:
            used = finish
            done.append(case)
    return done


def total(cases):
    return float(sum(c["amount"] for c in cases))


def prep_times():
    with Path("docs/prep_times.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        return None
    return {key: round(sum(float(r[key]) for r in rows) / len(rows), 1)
            for key in ("manual_minutes", "app_minutes")}


def report(cases, per_day, saved_minutes):
    plans = {"App priority": by_priority(cases, per_day),
             "First come, first served": first_come(cases, per_day)}
    accepted = [c for c in cases if c["recommendation"] == "ACCEPT"]
    causes = []
    for kind in sorted({c["type"] for c in cases}):
        group = [c for c in cases if c["type"] == kind]
        causes.append({"cause": kind, "count": len(group),
                       "value": total(group)})
    return {
        "disputed_value": total(cases),
        "fight_value": total(
            [c for c in cases if c["recommendation"] == "FIGHT"]),
        "minutes_avoided": len(accepted) * saved_minutes,
        "deadlines": [{"method": name, "met": len(done), "value": total(done)}
                      for name, done in plans.items()],
        "causes": sorted(causes, key=lambda c: c["value"], reverse=True),
    }