# Data sources

## Bank of Canada FX transition (measured 2026-12-15)
82 common days, 2017-01-03 to 2017-04-28. ln(FXUSDCAD / noon): mean -0.97 bp, sd 11.9 bp, largest 59 bp. Daily returns of the two series: correlation 0.93; sd of difference 16.6 bp against 43 bp return sd.
The series measure different times of day, so the splice date carries one noon-to-average step, and foreign-asset CAD returns differ in timing before and after it. The memo must say so.
Noon history in Valet starts 2007-05-01, giving more than 250 observations before 2008-09-01.

## T-bills
V122531 and V80691344 appear in the Valet series list as 3-month Treasury bill series. Frequency and start date still to be checked.
