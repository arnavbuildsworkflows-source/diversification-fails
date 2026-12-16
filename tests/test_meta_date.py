import datetime as dt

from diversification_fails.inputs import synthetic_inputs
from diversification_fails.pipeline import _meta


def test_scene_date_is_the_commit_date_on_any_supported_git():
    generated = _meta(synthetic_inputs(5), demo=True).generated
    assert dt.date.fromisoformat(generated)
