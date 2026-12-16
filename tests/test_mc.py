import numpy as np
import pytest

from riskcore.mc import mvn_draws, mvt_draws, stream

COV = np.array([[4.0, 1.0], [1.0, 2.0]]) * 1e-4


def test_streams_are_reproducible_and_keyed():
    a = stream(1, "mc", "2020-01-02").standard_normal(3)
    assert np.array_equal(a, stream(1, "mc", "2020-01-02").standard_normal(3))
    for other in (stream(2, "mc", "2020-01-02"), stream(1, "mc", "2020-01-03")):
        assert not np.array_equal(a, other.standard_normal(3))


def test_key_boundaries_are_not_ambiguous():
    assert stream(0, "ab", "c").random() != stream(0, "a", "bc").random()


def test_normal_moments():
    x = mvn_draws([0.01, -0.01], COV, 400_000, stream(0, "t"))
    assert x.mean(axis=0) == pytest.approx([0.01, -0.01], abs=1e-4)
    assert np.cov(x.T) == pytest.approx(COV, rel=0.02)


def test_student_t_keeps_target_covariance_and_has_fat_tails():
    x = mvt_draws([0, 0], COV, 8, 400_000, stream(0, "t"))
    assert np.cov(x.T) == pytest.approx(COV, rel=0.03)
    z = x[:, 0] / 0.02  # unit variance; scaled t8 has P(z < -3.0) = P(t8 < -3.4641)
    assert np.mean(z < -3.0) == pytest.approx(0.0043, abs=0.0005)


def test_singular_covariance_is_handled_and_indefinite_refused():
    x = mvn_draws([0, 0], [[1, 0], [0, 0]], 10, stream(0, "t"))
    assert np.all(x[:, 1] == 0)
    with pytest.raises(ValueError):
        mvn_draws([0, 0], [[1, 2], [2, 1]], 10, stream(0, "t"))


def test_degrees_of_freedom_must_exceed_two():
    with pytest.raises(ValueError):
        mvt_draws([0, 0], COV, 2, 10, stream(0, "t"))
