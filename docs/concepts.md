# Concepts: what this study shows

## Question
A 99% one-day Value at Risk says: "on 99 days in 100, the loss will be smaller than this." Is that promise kept,
especially in a crisis, and does holding bonds beside equities still protect the portfolio when it matters?

## The two ideas

**1. Value at Risk.** With portfolio weights w, mean vector mu and covariance matrix S estimated from the last
250 days:

    sigma_p = sqrt(w' S w)          VaR(99%) = mu_p + z * sigma_p,   z = -2.326

The covariance term is where diversification lives: `w' S w` is small when assets move in opposite directions
(negative correlation) and large when they fall together.

**2. Backtesting.** A breach is a day whose return is below that day's VaR. If the model is right, breaches
happen on 1% of days and do not cluster. Kupiec's test compares the breach count x in T days with p = 1%:

    LR = -2 ln[(1-p)^(T-x) p^x] + 2 ln[(1-x/T)^(T-x) (x/T)^x]     reject at 5% if LR > 3.84

Christoffersen's test asks a different question: does a breach today make a breach tomorrow more likely?

## One day by hand: 15 October 2008
- The 250 portfolio returns before that day have mean -0.00087 and standard deviation 0.00979.
- VaR = -0.00087 + (-2.326 x 0.00979) = **-0.0236**, i.e. a loss worse than 2.36% should be a 1-in-100 day.
- That day: equities -8.79%, Treasury +0.34%
  (yield 4.08% to 4.04%), cash about zero.
- Portfolio (log return): 0.60 x -0.09201 + 0.35 x 0.00337 + 0.05 x 0.00000 = **-0.0540**.
- -0.0540 < -0.0236, so it is a breach: the loss was 2.3 times the VaR.

The window still held mostly calm 2007-08 days, so sigma was far too small. That is the whole failure in one line.

## The test by hand
Normal model, all days: x = 116, T = 4,701, x/T = 0.0247.
LR = 72.6, far above 3.84 (p = 1.6e-17). Expected breaches were 47.

## Results (balanced portfolio)
See the table in the [README](../README.md). In words:
- Bonds rose while equities fell in 2008 and 2020 (correlation -0.39 and -0.50), so
  diversification worked in direction, yet VaR still failed because volatility jumped faster than a 250-day
  window can follow.
- In 2022 the correlation was +0.17: inflation pushed yields up, so bonds fell with equities. That is
  diversification itself failing, and it is why the title is what it is.
- EWMA variance (decay 0.94) reacts in days: crisis breaches fall to 6, 6 and 8, and the clustering test
  passes (p = 0.07). But the overall rate stays at 2.4%: the normal tail is too thin.
- Historical simulation has the best overall rate (1.62%) because it uses the empirical tail, but it is as slow
  as the normal model in a crisis.
- The Student-t model fits degrees of freedom nu by maximum likelihood, then scales the draws so their
  covariance equals the sample covariance, a factor (nu-2)/nu. As nu approaches 2 that factor goes to zero:
  at nu = 2.1 the 1% quantile is 1.43 sigma instead of 2.33. The fit says "infinite-variance-like tails" while the
  scaling insists on the finite sample variance, and the combination understates risk exactly in crises.

## How the Treasury return is built
No free daily Treasury total-return series was used. Each day a 10-year par bond is bought at yesterday's yield
and repriced at today's, plus carry for the days held:

    r = [sum of coupons y0/2 discounted at y1/2 over 20 half-years + 1/(1+y1/2)^20] - 1 + y0 * days/365

Repricing the cash flows includes duration and convexity exactly (tested against the closed-form duration).
Roll-down is ignored. On days the bond market is closed but equities trade (13 October 2008, equities +11%),
returns are compounded to the next joint day rather than dropped.

## Limits worth saying out loud
- Three windows picked with hindsight are illustrations, not a sample of crises.
- 250 days and 0.94 are conventions; nothing here was tuned on the test period.
- Tests assume the 1% level is the target; a model can pass them and still be useless for tail size (Expected
  Shortfall is reported but not backtested).
