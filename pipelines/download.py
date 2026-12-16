from pathlib import Path

from diversification_fails.boc import download

for name, digest in download(Path(__file__).resolve().parents[1] / "data/raw").items():
    print(name, digest)
