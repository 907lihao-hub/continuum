import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.evaluation import analyze

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="baseline")
    folder = Path(__file__).resolve().parent / "results" / parser.parse_args().run_id
    analyze(folder)
    print((folder / "summary.md").read_text())
