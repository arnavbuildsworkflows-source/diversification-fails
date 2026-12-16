from pathlib import Path

import diversification_fails
import riskcore

SRC = Path(__file__).resolve().parents[1] / "src"


def test_packages_come_from_this_checkout():
    for module in (diversification_fails, riskcore):
        assert SRC in Path(module.__file__).resolve().parents
