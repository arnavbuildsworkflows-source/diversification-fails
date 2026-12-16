# Real-data input specification

Files go in `data/raw/` (gitignored). `uv run python pipelines/preflight.py` reads them,
writes nothing and lists what is still missing. It exits 1 while anything blocks a run.

## Files
| File | Columns | Notes |
|---|---|---|
| prices.csv | date, series, price, currency | Long format, one row per series per session. ISO dates. CAD or USD, one currency per series |
| usdcad.csv | date, usdcad | CAD per USD. Present (Bank of Canada) |
| tbill.csv | date, yield_percent | Annual percent, weekly. Present (Bank of Canada) |
| closures.csv | date | Weekdays that are not joint sessions |
| sources.csv | series, basis, provider, terms_reviewed | One row per price series; `terms_reviewed` is `yes` only after you have read the terms |

## Price series
All daily, first observation no later than 2007-05-01, running to the latest common date.

| series | basis | currency | Meaning |
|---|---|---|---|
| ca_equity | total_return | CAD | Broad Canadian equity, dividends reinvested |
| us_equity | total_return | USD | US large cap, dividends reinvested |
| gov_bonds | total_return | CAD | Government of Canada or Canadian government index, coupons reinvested |
| gold | price | USD or CAD | One daily benchmark fix or close, used consistently. Gold pays no income |
| reit | total_return | CAD | Listed Canadian REITs, distributions reinvested. Not physical property |

A **price return** ignores dividends, coupons and distributions and understates performance.
An adjusted ETF close counts as total return only if the provider states that distributions
are reinvested. A net-of-fee ETF series is a proxy: record the fee in `sources.csv`'s provider
text and in the memo. Monthly series (Statistics Canada 10-10-0125-01, Shiller) are checks
only and are never interpolated into daily data.

## Joint trading calendar
Expected sessions are all weekdays not listed in closures.csv. A return is scored only between
two consecutive complete sessions; other returns are rejected and counted.

1. List TSX holidays and NYSE holidays from 2007-05 and take the union.
2. The Bank of Canada publishes no rate on some days when exchanges may trade (in the current
   file 30 September from recent years and 11 November). **Founder decision:** declare these as
   closures (recommended: the next return spans two days and no data is lost) or leave them
   undeclared (each costs two rejected returns).
3. A declared closure with some quotes is listed under `closures_with_quotes`. Review it.

A return spanning a one-country holiday contains two days of movement for the other market.
This is accepted and should be stated in the memo.

## Timing
FX is a noon rate to 2016 and a daily average from 2017 (data_sources.md). Equity closes and a
London gold fix are taken at other times of day, so same-date returns are not synchronous.

## Coverage required
At least 250 valid returns before 2008-09-01. From 2007-05-01 the margin is small (about
320 weekday sessions before holidays), so every rejected date before September 2008 matters.
Preflight reports prior returns, rejected dates, missing series and the longest calendar span
of a 250-return window for each crisis. No maximum span is imposed.

## Government bond total return: feasibility
Use only if no licensed index or ETF total-return series is obtained. **Not implemented.**

Method (constant-maturity approximation), with yield y in decimals, maturity n held constant,
Δt = calendar days / 365, rebalanced to maturity n at every session:

    r = y(t-1)·Δt                 carry
      - D·Δy                      duration
      + 0.5·C·Δy²                 convexity
      + D·s·Δt                    roll-down, s = slope of the curve in yield per year at n

D is the modified duration and C the convexity of a semi-annual par bond with coupon y(t-1).
Log return is ln(1 + r); the price series is its cumulative product.

Required inputs: daily yields at maturity n and at one shorter maturity (for s), from no later
than 2007-05. Candidates are the Bank of Canada benchmark or zero-coupon yields; the series
identifiers, coverage and whether they are par or zero yields are **not yet verified**. A zero
curve would need the duration and convexity of a zero instead.

Limits: one maturity cannot represent a ladder; provincial bonds (if the proxy holds them) are
absent; no fees or trading costs.

Acceptance, **provisional**, fixed before comparing, against XGB over all common dates:
daily return correlation at least 0.95, volatility ratio 0.9 to 1.1, annualised mean return
difference at most 0.5 percentage points. Maturity n is chosen once from the proxy's published
duration, not by searching for the best fit. A failure is reported and the series is not used.

## Check one day by hand
For one date, convert a USD price with that date's usdcad and compare the log return with
`output/production/backtest.csv`.

## Run
    uv run python pipelines/preflight.py
    uv run python pipelines/run.py          # needs a clean commit; output/production is private

## Publication
`output/production/` is private. `web/export_web.py` refuses to copy a real scene unless the
SHA-256 of that exact file is listed in `docs/cleared_outputs.txt`, which is empty. Only
`prices.csv` versions are kept in DuckDB; FX and bill files are identified by checksum in the
run manifest.
