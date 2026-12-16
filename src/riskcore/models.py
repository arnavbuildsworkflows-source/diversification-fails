from abc import ABC, abstractmethod
from typing import Self

import pandas as pd

from riskcore.report import Scorecard


class RiskModel(ABC):
    name: str

    @abstractmethod
    def fit(self, train: pd.DataFrame) -> Self: ...

    @abstractmethod
    def predict(self, X: pd.DataFrame) -> pd.Series:
        """VaR, PD or collision probability, indexed like X."""

    @abstractmethod
    def validate(self, test: pd.DataFrame) -> Scorecard: ...
