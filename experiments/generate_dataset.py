import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.task_generators import generate, save, TYPES, DATA


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    p.add_argument("--n-tasks", type=int, default=500)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--task-type", choices=["all", *TYPES], default="all")
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    save(generate(args.n_tasks, args.seed, args.task_type))
    print(DATA)
