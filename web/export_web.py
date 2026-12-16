"""Copy the production scene into web/, only if that exact file is cleared for publication."""

from pathlib import Path

from riskcore.web import publish_cleared

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "output/production/scene1_market.json"
if not source.is_file():
    raise SystemExit("run pipelines/run.py on approved data first")
try:
    publish_cleared(source, ROOT / "web/scene1_market.json", ROOT / "docs/cleared_outputs.txt")
except ValueError as error:
    raise SystemExit(str(error)) from error
