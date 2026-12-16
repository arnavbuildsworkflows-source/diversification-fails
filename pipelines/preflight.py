import json
from pathlib import Path

from diversification_fails.preflight import preflight

report = preflight(Path(__file__).resolve().parents[1] / "data/raw")
print(json.dumps(report, indent=1))
raise SystemExit(1 if report["blockers"] else 0)
