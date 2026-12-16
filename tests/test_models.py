import pandas as pd
import pytest

from riskcore.models import RiskModel
from riskcore.report import Scorecard


class Mean(RiskModel):
    name = "mean"

    def fit(self, train):
        self.value = train["r"].mean()
        return self

    def predict(self, X):
        return pd.Series(self.value, index=X.index)

    def validate(self, test):
        return Scorecard(self.name, [], "watch")


def test_incomplete_subclass_cannot_be_instantiated():
    class Partial(RiskModel):
        name = "partial"

    with pytest.raises(TypeError):
        Partial()


def test_predictions_keep_the_input_index():
    X = pd.DataFrame({"r": [0.0, 0.0]}, index=[7, 3])
    out = Mean().fit(pd.DataFrame({"r": [0.01, 0.03]})).predict(X)
    assert list(out.index) == [7, 3]
    assert out.tolist() == pytest.approx([0.02, 0.02])
