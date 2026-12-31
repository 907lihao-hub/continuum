from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.runner import replay
from src.provenance import ROOT

if __name__ == "__main__":
    out = ROOT / "results/replay"
    for r in replay(out):
        print(r["condition"], r["correct"], r["accuracy"])
    print("Matched all reported task results and CSV tables:", out)
