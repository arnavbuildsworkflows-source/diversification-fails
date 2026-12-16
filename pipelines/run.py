import argparse
from pathlib import Path

from diversification_fails.inputs import snapshot_prices
from diversification_fails.pipeline import build, clear, load_inputs, synthetic_inputs
from diversification_fails.preflight import declaration_problems

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="synthetic data, offline")
    demo = parser.parse_args().demo
    out = ROOT / "output" / ("demo" if demo else "production")
    clear(out)
    if not demo and (problems := declaration_problems(ROOT / "data/raw")):
        raise SystemExit("\n".join([*problems, "Run pipelines/preflight.py for the full list."]))
    try:
        inputs = synthetic_inputs() if demo else load_inputs(ROOT / "data/raw")
    except FileNotFoundError as error:
        raise SystemExit(f"{error}\nUse --demo for the synthetic run.")
    build(inputs, out, demo)
    if not demo:  # after build, so a refused run stores nothing
        snapshot_prices(ROOT / "data/raw", ROOT / "data/processed/market.duckdb")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
