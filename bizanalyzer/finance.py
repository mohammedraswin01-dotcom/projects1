"""Financial modelling: break-even, 24-month cash projection, charts."""
import json
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def parse_model(text: str) -> dict | None:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def projection(model: dict, months: int = 24) -> pd.DataFrame:
    budget = float(model.get("budget", 0))
    fixed = float(model.get("monthly_fixed_costs", 0))
    var = float(model.get("variable_cost_pct", 0.35))
    rows = []
    for scenario, rev in model.get("monthly_revenue", {}).items():
        ramp = np.minimum(1, (np.arange(1, months + 1)) / 6)  # 6-month ramp-up
        revenue = float(rev) * ramp
        profit = revenue * (1 - var) - fixed
        cumulative = -budget + np.cumsum(profit)
        for i in range(months):
            rows.append({"month": i + 1, "scenario": scenario, "revenue": revenue[i], "profit": profit[i], "cumulative": cumulative[i]})
    return pd.DataFrame(rows)


def break_even(df: pd.DataFrame) -> dict[str, int | None]:
    out = {}
    for sc, g in df.groupby("scenario"):
        hit = g[g["cumulative"] >= 0]
        out[sc] = int(hit["month"].iloc[0]) if len(hit) else None
    return out


def allocation_chart(model: dict):
    df = pd.DataFrame(model.get("allocation", []))
    if df.empty:
        return None
    fig = px.pie(df, names="item", values="amount", hole=0.55,
                 color_discrete_sequence=["#1F6B52", "#F2A93B", "#4E9C82", "#C9703A", "#8DB8A6", "#E8C27A", "#2F4F45"])
    fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), legend=dict(orientation="h"))
    return fig


def cumulative_chart(df: pd.DataFrame, currency: str):
    fig = go.Figure()
    colors = {"conservative": "#C9703A", "expected": "#1F6B52", "optimistic": "#F2A93B"}
    for sc, g in df.groupby("scenario"):
        fig.add_trace(go.Scatter(x=g["month"], y=g["cumulative"], name=sc.title(), line=dict(color=colors.get(sc), width=3)))
    fig.add_hline(y=0, line_dash="dot", line_color="#888")
    fig.update_layout(yaxis_title=f"Cumulative cash ({currency})", xaxis_title="Month", margin=dict(t=10, b=10, l=10, r=10))
    return fig
