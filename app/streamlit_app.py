import json
import os
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
runs = [ROOT / f"output/{name}/app_market.json" for name in ("us", "demo")]
path = Path(os.environ.get("APP_DATA", next((p for p in runs if p.is_file()), runs[-1])))
st.title("Does VaR hold up in a crisis?")
if not path.is_file():
    st.error("No results yet. Run: uv run python pipelines/run.py --demo")
    st.stop()
data = json.loads(path.read_text())
if data.get("schema") != "app_market/1.0":
    st.error("Results file has an unsupported version.")
    st.stop()
(st.warning if "SAMPLE" in data["note"] else st.info)(data["note"])

daily, periods = pd.DataFrame(data["daily"]), pd.DataFrame(data["periods"])
portfolio = st.selectbox("Portfolio", ["balanced", "conservative", "aggressive"])
model = st.radio("Model", ["normal", "hist", "mc_norm", "mc_t"], horizontal=True)
headline_column, selected_column = st.columns(2)
headline_column.metric("Headline rating (balanced portfolio, full period)", data["ratings"][model])
selected_rating = data.get("portfolio_ratings", {}).get(portfolio, {}).get(model, "unavailable")
selected_column.metric(f"Selected rating ({portfolio} portfolio, full period)", selected_rating)
view = daily[(daily.portfolio == portfolio) & (daily.model == model)]
hits = view[view.breach]

figure = go.Figure()
figure.add_scatter(x=view.date, y=view.ret, mode="markers", name="return", marker={"size": 3})
figure.add_scatter(x=view.date, y=view["var"], mode="lines", name="99% VaR")
figure.add_scatter(x=view.date, y=view.es, mode="lines", name="97.5% ES")
figure.add_scatter(x=hits.date, y=hits.ret, mode="markers", name="breach", marker={"color": "red"})
figure.update_layout(yaxis_tickformat=".1%", yaxis_title="daily return")
st.plotly_chart(figure)

selected = periods[(periods.portfolio == portfolio) & (periods.model == model)]
st.subheader("Backtest by period")
st.caption("Crisis and year rows overlap; do not add them.")
st.dataframe(selected.drop(columns=["portfolio", "model"]), hide_index=True)

st.subheader("Diversification")
share = pd.DataFrame(data["diversification"]).set_index("date")
st.caption("Line: trailing 250-day windows by end date. Table: only the returns inside each period.")
st.line_chart(share.rename(columns={"rho": "equity-bond correlation", "first_share": "largest eigenvalue share"}))
st.dataframe(pd.DataFrame(data["regimes"]), hide_index=True)
