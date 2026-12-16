# diversification-fails

Does a portfolio's 99% VaR model hold up in a crisis?

**No finding on real markets yet: approved market data has not been loaded.** The figures below come from a synthetic generator and show only that the pipeline works.

> SAMPLE (synthetic data): in the balanced portfolio, parametric normal 99% VaR was breached on 5 of 350 days (1.43%) against 1% promised. All four models pass both tests on this sample.

![Synthetic sample](docs/demo_breaches.svg)

## Run
    uv sync --locked
    uv run python pipelines/run.py --demo      # synthetic, offline
    uv run python pipelines/run.py             # needs data/raw/ (below)
    uv run python pipelines/chart.py
    uv run streamlit run app/streamlit_app.py
    uv run pytest -q

Outputs go to output/demo or output/production: internal tables, scene1_market.json, memo.pdf (two pages), app data and a manifest.

## Method
Four one-day 99% VaR models (parametric normal, historical, Monte Carlo normal, Monte Carlo Student-t), 97.5% Expected Shortfall, a 250-day window ending the day before each forecast, Kupiec and Christoffersen tests. Details and fixed choices: docs/method.md. Portfolio weights are illustrative assumptions.

## Real inputs (not included)
data/raw/prices.csv (`date,series,price,currency` for ca_equity, us_equity, gov_bonds, gold, reit), usdcad.csv (`date,usdcad`), tbill.csv (`date,yield_percent`) and closures.csv (`date`, days with no joint session; docs/method.md). Sources and terms: docs/data_sources.md. Downloads are manual until each source's terms are approved.

## Ratings
Pass: both tests p >= 0.05. Fail: either p < 0.01. Otherwise watch. Project choices, not regulatory limits.

## Limitations
Synthetic results only. Weighted log returns approximate the portfolio return. Expected Shortfall is not backtested. Historical VaR depends on the quantile estimator (see quantile_sensitivity.csv). CI and release workflows have never run. The app is not deployed.

## riskcore
The shared package in src/riskcore is used by who-pays-back and will-they-collide.
