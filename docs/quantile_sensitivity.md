# Historical VaR: finite-sample effect of the quantile estimator

Controlled simulation: `sensitivity.expected_coverage`, n = 250, target 1%, 200,000 iid samples per distribution, seed 0. The figure is the mean true probability of falling below the estimated quantile. Standard errors are about 0.002 percentage points.

| Estimator | Uniform | Normal | Student-t(5) |
|---|---|---|---|
| linear (primary) | 1.39% | 1.37% | 1.36% |
| lower, hazen, inverted_cdf | 1.20% | 1.20% | 1.20% |
| higher | 1.59% | 1.59% | 1.60% |
| median_unbiased | 1.13% | 1.11% | 1.10% |
| weibull | 1.00% | 0.97% | 0.96% |

Analytic check (uniform): E[U(k)] = k/(n+1), giving 3.49/251 = 1.39% for linear and 2.51/251 = 1.00% for Weibull.

These are iid results. Real returns have clustering and changing volatility, so 1.4% is not the breach rate to expect on market data. The primary estimator and the 99% objective are unchanged. Observed breach rates by estimator are written to quantile_sensitivity.csv on every run.
