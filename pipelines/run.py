import argparse
from pathlib import Path

from diversification_fails.inputs import snapshot_prices
from diversification_fails.pipeline import build, clear, load_inputs, synthetic_inputs
from diversification_fails.preflight import declaration_problems
from diversification_fails.us_study import load_us

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="synthetic data, offline")
    parser.add_argument("--us", type=Path, metavar="FOLDER", help="three US assets from public files")
    args = parser.parse_args()
    demo = args.demo
    out = ROOT / "output" / ("demo" if demo else "us" if args.us else "production")
    clear(out)
    if args.us:
        build(load_us(args.us), out, demo=False)
        print(f"wrote {out}")
        return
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
