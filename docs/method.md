# Method choices (fixed before any real results)

Weights are illustrative research assumptions, not advice. Order and names are used by the code.

| Portfolio | ca_equity | us_equity | gov_bonds | gold | reit | cash |
|---|---|---|---|---|---|---|
| conservative | .10 | .10 | .50 | .05 | .05 | .20 |
| balanced | .25 | .20 | .35 | .08 | .07 | .05 |
| aggressive | .35 | .35 | .10 | .08 | .10 | .02 |

- Returns: daily log returns in CAD. Portfolio return is the weighted sum, rebalanced daily. This approximates the exact portfolio log return.
- FX: CAD per USD. Bank of Canada noon rate IEXE0101 up to 2016-12-31, daily average FXUSDCAD from 2017-01-03.
- Joint calendar: every weekday is an expected session unless listed in `closures.csv` (column `date`; a day on which any market or source is closed). A closure is declared by the researcher from exchange and publisher holiday calendars, never inferred from missing data. Without the file no closures are assumed. A closure on which some series still quoted is trusted as declared and listed in `manifest.json` (`closures_with_quotes`): check that list. A partial quote on a weekend is ignored.
- Missing data: a return is used only when its session and the previous expected session are both complete. Otherwise it is rejected and written to `rejected_intervals.csv`. No price or FX rate is filled. The one exception is the weekly bill yield, carried forward at most 10 days.
- Across a declared closure the return covers more than one calendar day (and, for a market that stayed open, more than one of its own sessions). Cash accrues over the calendar days.
- A rejected date, or a gap of more than 10 calendar days, breaks the breach transition chain in the independence test.
- Cash: a T-bill yield quoted in percent per year accrues actual/365 from the previous used date: ln(1 + y/100 * days/365), using the previous date's quote.
- Quantile: linear interpolation (type 7). VaR and ES are signed returns. Breach: return < VaR.
- Window: exactly the 250 valid returns before the forecast date. Rejected dates are skipped, not restarted from, so a window can cover more than 250 sessions and has no age limit; `window_start` in backtest.csv shows its first date.
- Crisis windows: 2008 = 2008-09-01..2009-03-31; 2020 = 2020-02-20..2020-04-30; 2022 = 2022-01-01..2022-12-31.

## US study (`pipelines/run.py --us FOLDER`), fixed before its first run
- Assets: us_equity (French Library market return = Mkt-RF + RF), us_treasury (10-year par bond repriced from FRED DGS10), cash (RF). USD, no currency conversion.
- Weights (equity, Treasury, cash): conservative .30/.60/.10; balanced .60/.35/.05; aggressive .85/.10/.05. Illustrative.
- Calendar: days on which both files have a value. Blank yields are holidays and are dropped, never filled. Returns are compounded across a day on which only one market traded.
- Treasury return: docs/concepts.md. Maturity is reset to 10 years each day; roll-down, fees and bid-ask are ignored.
- EWMA check: zero-mean normal VaR, variance decay 0.94 (RiskMetrics convention, not tuned), started from the first 250 returns. It is a side check on the balanced portfolio and does not enter the ratings.
