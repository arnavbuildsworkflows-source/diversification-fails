"""Draw a README chart of the balanced portfolio: `chart.py` (synthetic demo) or `chart.py us`."""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
run = sys.argv[1] if len(sys.argv) > 1 else "demo"
demo = run == "demo"
model, label = ("hist", "SYNTHETIC SAMPLE: daily returns, 99% historical VaR") if demo else (
    "normal", "US 60/35/5 portfolio, 2008 to 2026: daily returns, 99% normal VaR")
table = pd.read_csv(ROOT / f"output/{run}/backtest.csv")
rows = table[(table.portfolio == "balanced") & (table.model == model)].reset_index(drop=True)
low, high = rows[["ret", "var"]].min().min(), rows.ret.max()
x = lambda i: 40 + 720 * i / (len(rows) - 1)
y = lambda v: 30 + 240 * (high - v) / (high - low)

if demo:
    dots = "".join(
        f'<circle cx="{x(i):.1f}" cy="{y(r.ret):.1f}" r="{3 if r.breach else 1.5}" '
        f'fill="{"#c0392b" if r.breach else "#555"}"/>'
        for i, r in rows.iterrows()
    )
else:  # thousands of days: one grey line for returns, a dot only where VaR was breached
    path = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(rows.ret))
    dots = f'<polyline points="{path}" fill="none" stroke="#999" stroke-width="0.4"/>' + "".join(
        f'<circle cx="{x(i):.1f}" cy="{y(r.ret):.1f}" r="2" fill="#c0392b"/>'
        for i, r in rows[rows.breach].iterrows()
    )
line = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(rows["var"]))
svg = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 300" font-family="sans-serif">'
    '<rect width="800" height="300" fill="white"/>'
    f'<text x="40" y="18" font-size="13">{label} '
    f"(line), breaches in red</text>{dots}"
    f'<polyline points="{line}" fill="none" stroke="#1f5f8b"/></svg>'
)
(ROOT / f"docs/{run}_breaches.svg").write_text(svg)
