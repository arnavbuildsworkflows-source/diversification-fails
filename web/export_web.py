"""Copy the validated scene file of the production run into web/."""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "output/production/scene1_market.json"
if not source.is_file():
    raise SystemExit("run pipelines/run.py on approved data first")
json.loads(source.read_text())
shutil.copyfile(source, ROOT / "web/scene1_market.json")
