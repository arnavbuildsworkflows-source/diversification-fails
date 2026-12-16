# Method choices (fixed before any real results)

Weights are illustrative research assumptions, not advice. Order and names are used by the code.

| Portfolio | ca_equity | us_equity | gov_bonds | gold | reit | cash |
|---|---|---|---|---|---|---|
| conservative | .10 | .10 | .50 | .05 | .05 | .20 |
| balanced | .25 | .20 | .35 | .08 | .07 | .05 |
| aggressive | .35 | .35 | .10 | .08 | .10 | .02 |

- Returns: daily log returns in CAD. Portfolio return is the weighted sum, rebalanced daily. This approximates the exact portfolio log return.
- FX: CAD per USD. Bank of Canada noon rate IEXE0101 up to 2016-12-31, daily average FXUSDCAD from 2017-01-03.
- Missing dates: only dates present for every series are used; dropped dates are listed. No price or FX rate is filled; a return then spans the gap. The one exception is the weekly bill yield, carried forward at most 10 days.
- A gap of more than 10 calendar days breaks the breach transition chain in the independence test.
- Cash: a T-bill yield quoted in percent per year accrues actual/365 from the previous used date: ln(1 + y/100 * days/365), using the previous date's quote.
- Quantile: linear interpolation (type 7). VaR and ES are signed returns. Breach: return < VaR.
- Window: exactly the 250 returns before the forecast date.
- Crisis windows: 2008 = 2008-09-01..2009-03-31; 2020 = 2020-02-20..2020-04-30; 2022 = 2022-01-01..2022-12-31.
