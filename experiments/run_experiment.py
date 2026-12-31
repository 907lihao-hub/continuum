import json
import logging
import os
from pathlib import Path
from generate_dataset import parser, generate
from src.prompts import FRAMES
from src.runner import run

ROOT = Path(__file__).resolve().parent / "results"


def main() -> None:
    p = parser()
    p.set_defaults(n_tasks=100)
    p.add_argument(
        "--new-only",
        action="store_true",
        help="Exclude the original templates from the selected bank",
    )
    p.add_argument("--condition", choices=["all", *FRAMES], default="all")
    p.add_argument("--run-id", default="baseline")
    p.add_argument(
        "--local",
        action="store_true",
        help="Use a cached causal LM with greedy decoding",
    )
    p.add_argument("--model", default=os.getenv("CONTINUUM_MODEL"))
    p.add_argument("--temperature", type=float, default=0)
    p.add_argument("--max-tokens", type=int, default=300)
    p.add_argument("--rates", type=float, nargs=2, metavar=("INPUT", "OUTPUT"))
    p.add_argument("--explanation-first", action="store_true")
    a = p.parse_args()
    if not a.model or (not a.local and not os.getenv("OPENAI_API_KEY")):
        p.error("Set --model and OPENAI_API_KEY or use --local with a cached model")
    if a.local and a.temperature != 0:
        p.error("Local generation requires temperature 0")
    if not a.run_id.replace("-", "").replace("_", "").isalnum():
        p.error("Use a simple run name")
    tasks = generate(a.n_tasks, a.seed, a.task_type)
    if a.new_only:
        tasks = [t for t in tasks if "family" in t]
        if not tasks:
            p.error("No new tasks selected. Use --n-tasks 500 with --new-only.")
    conditions = list(FRAMES) if a.condition == "all" else [a.condition]
    config = dict(
        model=a.model,
        seed=a.seed,
        temperature=a.temperature,
        max_tokens=a.max_tokens,
        rates=a.rates,
        endpoint="local" if a.local else "https://api.openai.com/v1/chat/completions",
    )
    if a.explanation_first:
        if a.local:
            p.error("Schema ordering requires the API backend")
        config["explanation_first"] = True
    folder = ROOT / a.run_id
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "manifest.json"
    spec = dict(config=config, tasks=tasks, frames=FRAMES)
    from src.prompts import FORMAT

    spec["format"] = FORMAT
    if manifest.exists() and json.loads(manifest.read_text()) != spec:
        p.error("Controls changed. Choose a new --run-id")
    manifest.write_text(json.dumps(spec, indent=2))
    raw = folder / "raw.jsonl"
    if raw.exists() and any(
        json.loads(line)["condition"] in conditions
        for line in raw.read_text().splitlines()
    ):
        p.error("Condition already attempted. Choose a new --run-id")
    logging.basicConfig(level=logging.INFO)
    run(tasks, conditions, config, folder)


if __name__ == "__main__":
    main()
