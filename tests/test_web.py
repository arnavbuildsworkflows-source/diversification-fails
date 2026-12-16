import json

import pytest

from riskcore.web import Meta, write_results

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["meta", "x"],
    "properties": {"meta": {"type": "object"}, "x": {"type": "number", "maximum": 1}},
}


def meta(**changes):
    values = {"schema": "t/1.0", "repo": "r", "version": "demo", "commit": "a1b2c3d",
                  "generated": "2026-12-15", "source": "synthetic", "note": "SAMPLE synthetic data"}
    return Meta(**(values | changes))


@pytest.fixture
def paths(tmp_path):
    schema = tmp_path / "s.json"
    schema.write_text(json.dumps(SCHEMA))
    return schema, tmp_path / "out.json"


def test_writes_meta_and_payload(paths):
    write_results(meta(), {"x": 0.5}, *paths)
    out = json.loads(paths[1].read_text())
    assert out["x"] == 0.5 and out["meta"]["commit"] == "a1b2c3d"


@pytest.mark.parametrize("changes", [{"commit": ""}, {"commit": "not-a-hash"}, {"note": ""}])
def test_bad_metadata_refused(changes):
    with pytest.raises(ValueError):
        meta(**changes)


def test_demo_version_must_say_sample():
    with pytest.raises(ValueError, match="sample"):
        meta(note="real")


@pytest.mark.parametrize("payload", [{"x": 2}, {"x": float("nan")}, {"x": 0, "y": 1}, {}])
def test_invalid_payload_keeps_previous_file(paths, payload):
    paths[1].write_text("good")
    with pytest.raises(ValueError):
        write_results(meta(), payload, *paths)
    assert paths[1].read_text() == "good"


def test_size_limit_is_strict(paths):
    schema, out = paths
    schema.write_text(json.dumps({"type": "object"}))
    write_results(meta(), {"s": ""}, schema, out)
    pad = 5_000_000 - out.stat().st_size
    write_results(meta(), {"s": "a" * (pad - 1)}, schema, out)
    with pytest.raises(ValueError, match="bytes"):
        write_results(meta(), {"s": "a" * pad}, schema, out)
