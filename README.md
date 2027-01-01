# diversification-fails

Does a portfolio's 99% VaR model hold up in a crisis?

**No.** For a 60% US equity, 35% 10-year Treasury, 5% cash portfolio, the parametric normal 99% one-day VaR was
breached on 116 of 4,701 days (2.47%) between 2008-01-04 and 2026-10-30, against 1% promised. All four
models fail the Kupiec test. In 2022 the equity-bond correlation turned positive and both assets fell together.

![US study](docs/us_breaches.svg)

| Window | Equity | Treasury | Portfolio | Equity-bond correlation | normal | historical | MC normal | MC Student-t | EWMA (check) |
|---|---|---|---|---|---|---|---|---|---|
| 2008 | -36.5% | +11.7% | -20.8% | -0.39 | 18/144 | 12/144 | 18/144 | 25/144 | 6/144 |
| 2020 | -13.9% | +9.1% | -5.7% | -0.50 | 10/50 | 9/50 | 10/50 | 21/50 | 6/50 |
| 2022 | -20.0% | -16.4% | -17.8% | +0.17 | 17/249 | 13/249 | 17/249 | 13/249 | 8/249 |
| All days | | | | -0.33 (outside the three) | 116/4701 | 76/4701 | 117/4701 | 162/4701 | 113/4701 |

Model columns are breaches/days; 1% of days is the promise. Windows: 2008-09-01 to 2009-03-31, 2020-02-20 to
2020-04-30, 2022-01-01 to 2022-12-31. What this shows and why: [docs/concepts.md](docs/concepts.md).

Three things to take from it:
1. **A 250-day window reacts too slowly.** Breaches cluster when volatility jumps (independence test
   p < 0.001 for all four models). A variance that reacts within days (EWMA) cuts crisis breaches by about
   two thirds.
2. **Reacting faster does not fix the tail.** EWMA still breaches on 2.4% of all days, because
   daily returns have fatter tails than a normal distribution.
3. **The Student-t model is the worst, for a specific reason.** When the fitted degrees of freedom approach 2
   (the median was 2.0 in the 2020 window), matching the sample variance shrinks the 1% quantile to about a
   fifth of the normal one. The fit and the variance matching are inconsistent; it is reported, not tuned away.

## Data
US equities and cash: Kenneth R. French Data Library daily factors (market return and one-month bill). Treasury:
FRED series DGS10; daily returns are **rebuilt from the yield**, not observed (docs/method.md). Files are not
included; put `F-F_Research_Data_Factors_daily_CSV.zip` and `DGS10.csv` in one folder. Weights are illustrative.
The original six-asset Canadian design (docs/input_spec.md) is still supported but has no data.

## Run
    uv sync --locked
    uv run pytest -q
    uv run python pipelines/run.py --us ../open-data/raw   # real study, about 3 minutes, needs a clean commit
    uv run python pipelines/run.py --demo                  # synthetic, offline
    uv run python pipelines/chart.py us
    uv run streamlit run app/streamlit_app.py

Outputs go to output/us (or output/demo): backtest tables, scene1_market.json, memo.pdf (two pages), app data
and a manifest with input checksums.

## Method
Four one-day 99% VaR models (parametric normal, historical, Monte Carlo normal, Monte Carlo Student-t), 97.5%
Expected Shortfall, a 250-day window ending the day before each forecast, Kupiec and Christoffersen tests.
Ratings: pass if both tests p >= 0.05, fail if either p < 0.01, otherwise watch. Project choices, not
regulatory limits.

## Limitations
The Treasury return is a constant-maturity approximation without roll-down. Equity is the whole US market, not
an investable fund, and there are no costs. Weighted log returns approximate the portfolio return. Expected
Shortfall is not backtested. Crisis windows were chosen with hindsight. Nothing has been published or deployed,
and the data sources' terms have not been reviewed for redistribution.

## riskcore
The shared package in src/riskcore is used by who-pays-back and will-they-collide.
