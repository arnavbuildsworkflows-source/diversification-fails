"""Four one-day VaR models. Thresholds are signed returns; fit() sees one trailing window."""

from typing import Self

import numpy as np
import pandas as pd
from scipy.stats import norm

from diversification_fails.portfolio import portfolio_returns
from diversification_fails.ratings import rate
from riskcore.dist import fit_student_t, quantile
from riskcore.mc import mvn_draws, mvt_draws, stream
from riskcore.metrics import breaches, expected_shortfall
from riskcore.models import RiskModel
from riskcore.report import Scorecard
from riskcore.validate import christoffersen_independence, kupiec

VAR_LEVEL, ES_LEVEL, DRAWS = 0.01, 0.025, 10_000


class VarModel(RiskModel):
    def __init__(self, weights: dict[str, float], seed: int = 0, draws: int = DRAWS):
        self.weights, self.seed, self.draws = weights, seed, draws
        self.fit_info = None

    def fit(self, train: pd.DataFrame) -> Self:
        if train.isna().any().any():
            raise ValueError("training window has missing returns")
        self.var, self.es = self._estimate(train, portfolio_returns(train, self.weights))
        return self

    def predict(self, X: pd.DataFrame) -> pd.Series:
        return pd.Series(self.var, index=X.index)

    def predict_es(self, X: pd.DataFrame) -> pd.Series:
        return pd.Series(self.es, index=X.index)

    def validate(self, test: pd.DataFrame) -> Scorecard:
        hits = breaches(portfolio_returns(test, self.weights), self.predict(test))
        tests = [kupiec(hits, VAR_LEVEL), christoffersen_independence(hits)]
        return Scorecard(self.name, tests, rate(tests))

    def _estimate(self, window: pd.DataFrame, port: pd.Series) -> tuple[float, float]:
        raise NotImplementedError


class Normal(VarModel):
    name = "normal"

    def _estimate(self, window, port):
        w = pd.Series(self.weights)[window.columns].to_numpy()
        mean = float(w @ window.mean().to_numpy())
        sigma = float(np.sqrt(w @ window.cov().to_numpy() @ w))
        return (
            mean + sigma * norm.ppf(VAR_LEVEL),
            mean - sigma * norm.pdf(norm.ppf(ES_LEVEL)) / ES_LEVEL,
        )


class Historical(VarModel):
    name = "hist"

    def _estimate(self, window, port):
        return quantile(port, VAR_LEVEL), expected_shortfall(port, ES_LEVEL)


class MonteCarloNormal(VarModel):
    name = "mc_norm"

    def _simulate(self, window: pd.DataFrame, port: pd.Series) -> np.ndarray:
        rng = stream(self.seed, self.name, str(window.index[-1]))
        return mvn_draws(window.mean(), window.cov(), self.draws, rng)

    def _estimate(self, window, port):
        w = pd.Series(self.weights)[window.columns].to_numpy()
        simulated = self._simulate(window, port) @ w
        return quantile(simulated, VAR_LEVEL), expected_shortfall(simulated, ES_LEVEL)


class MonteCarloT(MonteCarloNormal):
    name = "mc_t"

    def _simulate(self, window, port):
        self.fit_info = fit_student_t(port)
        rng = stream(self.seed, self.name, str(window.index[-1]))
        return mvt_draws(window.mean(), window.cov(), self.fit_info.df, self.draws, rng)


MODELS = {m.name: m for m in (Normal, Historical, MonteCarloNormal, MonteCarloT)}
