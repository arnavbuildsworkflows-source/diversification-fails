# Data sources

Checked 2026-12-15. Not legal advice. Raw files are gitignored.

## Bank of Canada (fetched by pipelines/download.py)
Terms: https://www.bankofcanada.ca/terms/ (general reuse with attribution, per a search summary; confirm before release).

| File | Series | Coverage seen | Frequency |
|---|---|---|---|
| usdcad.csv | IEXE0101 noon to 2016-12-31, FXUSDCAD from 2017-01-03 | 2007-05-01 onward | daily |
| tbill.csv | V80691344, 3-month bill | 2000-01-05 onward | weekly |

The bill yield is carried to later dates for at most 10 days; older gaps exclude the date. V122531 is monthly and not used.

### FX transition
82 common days, 2017-01-03 to 2017-04-28. ln(FXUSDCAD / noon): mean -0.97 bp, sd 11.9 bp, largest 59 bp. Daily returns: correlation 0.93, sd of difference 16.6 bp against 43 bp return sd. The two measure different times of day, so CAD returns of foreign assets differ in timing before and after the splice.

## Price series: NOT APPROVED, founder action
Needed: total-return daily prices from no later than 2007-05 for ca_equity, us_equity, gov_bonds, gold, reit.

| Asset | Candidate | History | Open question |
|---|---|---|---|
| ca_equity | XIC or S&P/TSX total-return index | XIC inception not verified | provider, redistribution |
| us_equity | SPY (USD) | listed 1993 | total-return basis, redistribution |
| gov_bonds | XGB or FTSE Canada government index | XGB inception not verified; must precede 2007-05 | provider, redistribution |
| gold | GLD (USD) | listed 2004-11 | redistribution |
| reit | XRE or index | XRE inception not verified | provider, redistribution |

No free source with confirmed redistribution rights was found. BlackRock Canada's terms were not located; other iShares sites prohibit automated copying. The practical options are a Bloomberg export through university access (check republication rules; scene1 publishes daily asset returns) or a licensed vendor. 2008, 2020 and 2022 coverage cannot be confirmed until a source is chosen.
