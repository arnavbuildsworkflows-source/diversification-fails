import numpy as np
import pytest

from diversification_fails.correlation import calm_vs_crisis, diversification
from diversification_fails.inputs import synthetic_inputs


@pytest.mark.parametrize("measure", [diversification, calm_vs_crisis])
def test_correlation_measures_do_not_skip_missing_returns(measure):
    returns = synthetic_inputs(260).returns.copy()
    returns.iloc[10, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        measure(returns)
