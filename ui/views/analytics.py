import json

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import analytics as an
from lib.api import api, load_queue
from lib.ui import header

COLORS = {"FIGHT": "#2457D6", "ACCEPT": "#7A879C", "NEEDS_PROOF": "#D08A1E",
          "Manual": "#A8B3C5", "DisputeDesk": "#2457D6",
          "App priority": "#2457D6", "First come, first served": "#A8B3C5"}
state = st.session_state
header("Insights", "Analytics", load_queue())


def show(fig, title):
    fig.update_layout(title=title, height=330, legend_title_text="",
                      margin=dict(l=8, r=8, t=48, b=8))
    st.plotly_chart(fig, config={"displayModeBar": False})


def bar(data, x, y, title, **kwargs):
    show(px.bar(data, x=x, y=y, color_discrete_map=COLORS,
                color_discrete_sequence=["#2457D6"], **kwargs), title)


def cards(items):
    for col, (name, value, note) in zip(st.columns(len(items)), items):
        col.metric(name, value, border=True, help=note)


if st.button("Refresh data", icon=":material/refresh:"):
    state.pop("analytics", None)
if "analytics" not in state:
    with st.spinner("Loading shared sample disputes"):
        shared = "analytics1"  # sees only the shared samples
        rows = api("GET", "/queue", visitor=shared)
        if not rows:
            st.info("No sample disputes found. Run the seed script.")
            st.stop()
        found = {r["id"]: api("GET", f"/cases/{r['id']}", visitor=shared)
                 for r in rows}
        if not all(found.values()):
            st.stop()
        state.analytics = an.case_frame(
            rows, {i: c["evidence"] for i, c in found.items()})
every = state.analytics

a, b, c = st.columns(3)
kinds = a.multiselect("Category", sorted(every["category"].unique()))
recs = b.multiselect("Recommendation", an.RECS)
first, last = every["deadline"].min(), every["deadline"].max()
span = c.slider("Deadline", first, last, (first, last))
df = every[every["category"].isin(kinds or every["category"])
           & every["recommendation"].isin(recs or an.RECS)
           & every["deadline"].between(*span)]
if df.empty:
    st.info("No disputes match these filters.")
    st.stop()

times = an.time_frame(pd.read_csv(an.ROOT / "docs/prep_times.csv"), df)
money = an.exposure(df)
cards([("Disputes", len(df), "Shared sample disputes"),
       ("Disputed value", f"{money['total']:,.2f}", "No currency is stored"),
       ("Average amount", f"{money['mean']:,.2f}",
        f"Median {money['median']:,.2f}"),
       ("Recommended to fight",
        f"{(df['recommendation'] == 'FIGHT').mean():.0%}", "Share of cases"),
       ("Need proof",
        f"{(df['recommendation'] == 'NEEDS_PROOF').mean():.0%}",
        "Share of cases")])
k = an.time_kpis(times) if len(times) else None
if k:
    cards([("Value to fight", f"{money['FIGHT']:,.2f}",
            "Not recovered money or a chance of winning"),
           ("Manual prep", f"{k['manual']:.1f} min", "Mean, self-timed"),
           ("App prep", f"{k['app'] * 60:.0f} sec", "Mean, self-timed"),
           ("Saved per case", f"{k['saved']:.1f} min", "Mean difference"),
           ("Time reduction", f"{k['reduction']:.0f}%",
            "Total saved divided by total manual time")])

eff, port, fin, pri, qual = st.tabs(
    ["Efficiency", "Portfolio", "Exposure", "Prioritization",
     "Decision quality"])

with eff:
    if not k:
        st.info("No timed cases match these filters.")
    else:
        long = times.rename(columns={"manual_minutes": "Manual",
                                     "app_minutes": "DisputeDesk"}).melt(
            ["case_id", "category", "recommendation"],
            ["Manual", "DisputeDesk"], "method", "minutes")
        long["case"] = "Case " + long["case_id"].astype(str)
        bar(long, "case", "minutes", "Preparation minutes by case",
            color="method", barmode="group")
        for col, key, name in zip(st.columns(2),
                                  ["category", "recommendation"],
                                  ["category", "recommendation"]):
            with col:
                g = times.groupby(key, as_index=False).agg(
                    saved=("saved", "mean"), n=("saved", "size"))
                bar(g, key, "saved", f"Mean minutes saved by {name}",
                    hover_data=["n"])
        st.info(f"Across {k['n']} timed cases, {k['hours'] * 60:.1f} minutes "
                f"({k['hours']:.2f} hours) were saved. Median saving: "
                f"{k['median_saved']:.1f} minutes per case.")
        st.caption("Method: one person timed each case by hand and with the "
                   "app. Saving = manual minus app time. A small self-test; "
                   "familiarity with a case can shorten the second attempt.")

with port:
    x, y = st.columns(2)
    with x:
        show(px.pie(df, names="recommendation", hole=0.62,
                    color="recommendation", color_discrete_map=COLORS),
             "Recommendation mix")
    with y:
        g = df.groupby(["category", "recommendation"],
                       as_index=False).size()
        bar(g, "size", "category", "Disputes by category",
            color="recommendation", orientation="h")
    x, y = st.columns(2)
    with x:
        g = df.groupby(["band", "recommendation"], as_index=False,
                       observed=True).size()
        bar(g, "band", "size", "Recommendation by amount",
            color="recommendation")
    with y:
        twice = df[df["type"] == "charged_twice"]
        gaps = pd.DataFrame({
            "finding": ["Incomplete evidence", "Missing tracking",
                        "Address mismatch", "True double charge",
                        "Single charge only"],
            "cases": [df["incomplete"].sum(), df["no_tracking"].sum(),
                      df["address_mismatch"].sum(),
                      (twice["payments"] > 1).sum(),
                      (twice["payments"] == 1).sum()]})
        bar(gaps, "cases", "finding", "Evidence and charge checks",
            orientation="h")

with fin:
    x, y = st.columns(2)
    with x:
        g = df.groupby(["category", "recommendation"],
                       as_index=False)["amount"].sum()
        bar(g, "category", "amount", "Disputed value by category",
            color="recommendation")
    with y:
        g = df.groupby("category", as_index=False)["amount"].mean()
        bar(g, "category", "amount", "Average amount by category")
    x, y = st.columns(2)
    with x:
        show(px.histogram(df, x="amount", nbins=8), "Amount distribution")
    with y:
        st.dataframe(df.groupby("category")["amount"].describe().round(2))
        st.metric("Value with missing evidence", f"{money['missing']:,.2f}")
    st.caption("Values are disputed amounts, not losses or recoveries.")

with pri:
    budget = st.slider("Staff minutes per day", 5, 60, 15, step=5)
    plans = an.capacity(df, range(5, 65, 5))
    now = plans[plans["minutes"] == budget].set_index("method")
    cards([(m, int(now.loc[m, "met"]),
            f"Value handled: {now.loc[m, 'value']:,.2f}") for m in now.index])
    show(px.line(plans, x="minutes", y="met", color="method", markers=True,
                 color_discrete_map=COLORS, hover_data=["value"]),
         "Deadlines met at each daily capacity")
    ranked = df.sort_values("priority", ascending=False).assign(
        case=lambda d: "Case " + d["id"].astype(str))
    x, y = st.columns(2)
    with x:
        bar(ranked, "case", "priority", "Priority score",
            color="recommendation", hover_data=["days_left", "amount"])
    with y:
        bar(ranked, "case", "days_left", "Days left (below zero: expired)",
            color="recommendation")
    bar(ranked, "case", "minutes", "Assumed handling minutes, in priority order",
        color="recommendation")
    fight = an.rules_config.HANDLING_MINUTES
    avoided = (df["recommendation"] == "ACCEPT").sum() * (
        fight["FIGHT"] - fight["ACCEPT"])
    st.caption(f"Simulated: handling minutes are assumptions {fight}. "
               f"Accepting weak cases avoids {avoided} assumed minutes.")

with qual:
    results = json.loads((an.ROOT / "eval/results.json").read_text())
    ev = an.evaluation(pd.read_csv(an.ROOT / "eval/cases.csv"), results)
    q = an.evaluation_kpis(ev)
    cards([("Test cases", q["n"], "Separate from the dashboard filters"),
           ("Correct", f"{q['accuracy']:.0f}%",
            f"Fight everything: {q['baseline']:.0f}%"),
           ("Wrong FIGHT", q["wrong_fight"], None),
           ("Wrong ACCEPT", q["wrong_accept"], None),
           ("Drafts flagged", q["warned"], "Automatic checker only")])
    x, y = st.columns(2)
    with x:
        matrix = pd.crosstab(ev["expected"], ev["actual"]).reindex(
            index=an.RECS, columns=an.RECS, fill_value=0)
        show(px.imshow(matrix, text_auto=True, color_continuous_scale="Blues"),
             "Expected against actual")
    with y:
        g = ev.groupby("category", as_index=False).agg(
            accuracy=("correct", "mean"), n=("correct", "size"))
        bar(g, "category", "accuracy", "Accuracy by category (1 = 100%)",
            hover_data=["n"])
    g = ev["rank"].map({1: "First", 2: "Second", 3: "Third", 0: "Not found"}
                       ).value_counts().rename_axis("rank").reset_index()
    bar(g, "rank", "count", "Where the expected policy section ranked",
        category_orders={"rank": ["First", "Second", "Third", "Not found"]})
    st.info(f"Expected section ranked first in {q['top1']:.0f}% of cases and "
            f"in the top 3 in {q['top3']:.0f}%. Ranking is the clearest place "
            "to improve if the first figure is lower.")
    st.caption("Expected answers were AI-drafted by the assistant that helped "
               "write the rules, so accuracy shows consistency, not real-world "
               "performance. Unsupported claims were not manually reviewed.")
    st.dataframe(ev[["id", "category", "expected", "actual", "correct",
                     "rank"]], hide_index=True)
