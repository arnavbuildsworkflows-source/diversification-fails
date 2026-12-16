import numpy as np
import pytest

from riskcore.dist import fit_student_t
from riskcore.mc import stream


def test_recovers_known_degrees_of_freedom():
    x = 0.001 + 0.01 * stream(0, "fit").standard_t(5, 20_000)
    fit = fit_student_t(x)
    assert fit.converged and not fit.at_bound
    assert fit.df == pytest.approx(5, abs=0.5)
    # location s.e. = scale * sqrt((df + 3) / ((df + 1) n)) = 8.2e-5; allow 3 s.e.
    assert fit.loc == pytest.approx(0.001, abs=2.5e-4)
    assert fit.scale == pytest.approx(0.01, rel=0.05)


def test_normal_data_is_flagged_or_large_df():
    fit = fit_student_t(stream(1, "fit").standard_normal(20_000))
    assert fit.df > 30


def test_constant_window_refused():
    with pytest.raises(ValueError):
        fit_student_t(np.zeros(250))
