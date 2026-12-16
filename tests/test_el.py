import numpy as np
import pytest

from riskcore.metrics import expected_loss


def test_known_values():
    out = expected_loss(np.array([0.02, 0.5]), 0.40, np.array([10_000.0, 0.0]))
    assert out == pytest.approx([80.0, 0.0])


@pytest.mark.parametrize(
    "pd_, lgd, ead", [(1.1, 0.4, 1), (-0.1, 0.4, 1), (0.1, 1.5, 1), (0.1, 0.4, -1), (float("nan"), 0.4, 1)]
)
def test_out_of_range_inputs_refused(pd_, lgd, ead):
    with pytest.raises(ValueError):
        expected_loss(pd_, lgd, ead)
