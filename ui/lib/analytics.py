"""Data preparation and KPI calculations. No UI code here."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RECS = ["FIGHT", "ACCEPT", "NEEDS_PROOF"]


def _load(name):  # by path, because ui/app.py shadows the app package
    spec = importlib.util.spec_from_file_location(name, ROOT / f"app/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rules_config, planner = _load("config"), _load("dashboard")


def case_frame(rows, evidence):
    df = pd.DataFrame(rows)
    df["amount"] = df["amount"].astype(float)
    df["priority"] = df["priority"].astype(float)
    df["deadline"] = pd.to_datetime(df["deadline"]).dt.date
    df["category"] = df["type"].str.replace("_", " ").str.capitalize()
    df["minutes"] = df["recommendation"].map(rules_config.HANDLING_MINUTES)
    ev = [evidence[i] for i in df["id"]]
    df["payments"] = [len(e["payments"]) for e in ev]
    df["no_tracking"] = [not e["tracking_number"] for e in ev]
    df["address_mismatch"] = [bool(e["delivery_address"]) and
                              e["delivery_address"] != e["shipping_address"]
                              for e in ev]
    df["incomplete"] = df["missing"].map(bool)
    df["band"] = pd.cut(df["amount"], [0, 50, 100, np.inf],
                        labels=["Up to 50", "50 to 100", "Over 100"])
    return df


def time_frame(times, cases):
    df = times.merge(cases[["id", "category", "recommendation"]],
                     left_on="case_id", right_on="id")
    df["saved"] = df["manual_minutes"] - df["app_minutes"]
    return df


def time_kpis(t):
    manual, app = t["manual_minutes"], t["app_minutes"]
    return {"n": len(t), "manual": manual.mean(), "app": app.mean(),
            "saved": t["saved"].mean(), "median_saved": t["saved"].median(),
            "hours": t["saved"].sum() / 60,
            "reduction": 100 * t["saved"].sum() / manual.sum()}


def exposure(df):
    value = df.groupby("recommendation")["amount"].sum()
    return {"total": df["amount"].sum(), "mean": df["amount"].mean(),
            "median": df["amount"].median(),
            "missing": df.loc[df["incomplete"], "amount"].sum(),
            **{r: float(value.get(r, 0)) for r in RECS}}


def capacity(df, budgets):
    records = df.to_dict("records")
    out = []
    for minutes in budgets:
        for name, plan in [("App priority", planner.by_priority),
                           ("First come, first served", planner.first_come)]:
            done = plan(records, minutes)
            out.append({"minutes": minutes, "method": name, "met": len(done),
                        "value": sum(c["amount"] for c in done)})
    return pd.DataFrame(out)


def evaluation(cases, results):
    df = cases.copy()
    got = [results[str(i)] for i in df["id"]]
    df["actual"] = [g["recommendation"] for g in got]
    df["correct"] = df["actual"] == df["expected"]
    ranks = []
    for section, g in zip(df["expected_section"], got):
        found = [p["section"] for p in g["policy"]]
        ranks.append(found.index(section) + 1 if section in found else 0)
    df["rank"] = ranks
    df["warned"] = [bool(g["warnings"]) for g in got]
    df["category"] = df["type"].str.replace("_", " ").str.capitalize()
    return df


def evaluation_kpis(df):
    wrong = ~df["correct"]
    return {"n": len(df), "accuracy": 100 * df["correct"].mean(),
            "baseline": 100 * (df["expected"] == "FIGHT").mean(),
            "wrong_fight": int((wrong & (df["actual"] == "FIGHT")).sum()),
            "wrong_accept": int((wrong & (df["actual"] == "ACCEPT")).sum()),
            "top3": 100 * (df["rank"] > 0).mean(),
            "top1": 100 * (df["rank"] == 1).mean(),
            "warned": int(df["warned"].sum())}
