from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.task_generators import generate
from src.provenance import read, TASKS

if __name__ == "__main__":
    if generate() != read(TASKS):
        raise SystemExit("Generated tasks differ from archive")
    print("All 400 generated tasks match data/tasks.jsonl. No files changed.")
