"""Draw the README chart (balanced portfolio, historical VaR) from the demo run."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
table = pd.read_csv(ROOT / "output/demo/backtest.csv")
rows = table[(table.portfolio == "balanced") & (table.model == "hist")].reset_index(drop=True)
low, high = rows[["ret", "var"]].min().min(), rows.ret.max()
x = lambda i: 40 + 720 * i / (len(rows) - 1)
y = lambda v: 30 + 240 * (high - v) / (high - low)

dots = "".join(
    f'<circle cx="{x(i):.1f}" cy="{y(r.ret):.1f}" r="{3 if r.breach else 1.5}" '
    f'fill="{"#c0392b" if r.breach else "#555"}"/>'
    for i, r in rows.iterrows()
)
line = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(rows["var"]))
svg = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 300" font-family="sans-serif">'
    '<rect width="800" height="300" fill="white"/>'
    '<text x="40" y="18" font-size="13">SYNTHETIC SAMPLE: daily returns, 99% historical VaR '
    f"(line), breaches in red</text>{dots}"
    f'<polyline points="{line}" fill="none" stroke="#1f5f8b"/></svg>'
)
(ROOT / "docs/demo_breaches.svg").write_text(svg)
