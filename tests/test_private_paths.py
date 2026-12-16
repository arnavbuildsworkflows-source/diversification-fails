import hashlib
from pathlib import Path

import pytest

from riskcore.web import Meta, publish_cleared, require_private, write_results


def meta(version: str) -> Meta:
    return Meta("x/1.0", "r", version, "abc1234", "2026-12-15", "s", "sample data")


@pytest.mark.parametrize("folder", ["web", "docs", "public", "static", "Web"])
def test_private_output_is_refused_in_public_folders(tmp_path: Path, folder: str) -> None:
    with pytest.raises(ValueError, match="private"):
        require_private(tmp_path / folder / "out.json")


def test_symlink_into_a_public_folder_is_refused(tmp_path: Path) -> None:
    (tmp_path / "web").mkdir()
    (tmp_path / "out").symlink_to(tmp_path / "web")
    with pytest.raises(ValueError, match="private"):
        require_private(tmp_path / "out" / "a.json")


def test_only_demo_results_may_be_written_to_web(tmp_path: Path) -> None:
    schema = tmp_path / "s.json"
    schema.write_text("{}")
    with pytest.raises(ValueError, match="private"):
        write_results(meta("unreleased"), {}, schema, tmp_path / "web/a.json")
    assert not (tmp_path / "web").exists()
    write_results(meta("demo"), {}, schema, tmp_path / "web/a.json")
    write_results(meta("unreleased"), {}, schema, tmp_path / "output/a.json")


def test_copy_to_web_needs_clearance_of_that_exact_file(tmp_path: Path) -> None:
    source, target, cleared = tmp_path / "out.json", tmp_path / "web/a.json", tmp_path / "c.txt"
    source.write_text('{"meta":{"version":"unreleased"}}')
    cleared.write_text("# none\n")
    with pytest.raises(ValueError, match="not cleared"):
        publish_cleared(source, target, cleared)
    assert not target.exists()
    cleared.write_text(hashlib.sha256(source.read_bytes()).hexdigest() + "  written permission\n")
    publish_cleared(source, target, cleared)
    assert target.read_bytes() == source.read_bytes()


def test_a_commented_out_hash_no_longer_clears(tmp_path: Path) -> None:
    source, cleared = tmp_path / "out.json", tmp_path / "c.txt"
    source.write_text("{}")
    cleared.write_text(f"# revoked {hashlib.sha256(source.read_bytes()).hexdigest()}\n")
    with pytest.raises(ValueError, match="not cleared"):
        publish_cleared(source, tmp_path / "web/a.json", cleared)
