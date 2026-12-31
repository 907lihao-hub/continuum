from . import expanded
import json
import random
import re
from pathlib import Path

TYPES = ("arithmetic", "logic", "claim")
LEVELS = ("easy", "medium", "hard")
DATA = Path(__file__).resolve().parents[1] / "data/generated_tasks.jsonl"


def recompute(prompt: str) -> str:
    """Solve from displayed information alone."""
    if prompt.startswith(
        ("How many units", "After all swaps", "True or false? Can you travel")
    ):
        return expanded.solve(prompt)
    question, *facts = prompt.splitlines()
    if question.startswith("Calculate"):
        tokens = re.findall(r"\d+|[-+*]", question)
        value = int(tokens[0])
        for op, n in zip(tokens[1::2], tokens[2::2]):
            number = int(n)
            value = {"+": value + number, "-": value - number, "*": value * number}[op]
        return str(value)
    below = {}
    for fact in facts:
        a, b = fact.rstrip(".").split(" is taller than ")
        below[a] = b
    first = (below.keys() - set(below.values())).pop()
    order = [first]
    while order[-1] in below:
        order.append(below[order[-1]])
    if question.startswith("True"):
        a, b = re.findall(r"P\d+", question)
        return str(order.index(a) < order.index(b)).lower()
    rank = int(question.split()[3])
    options = re.findall(r"P\d+", question)
    return "ABCD"[options.index(order[rank - 1])]


def generate(n: int = 100, seed: int = 42, kind: str = "all") -> list[dict]:
    if n < 1:
        raise ValueError("Use a positive task count")
    kinds = TYPES if kind == "all" else (kind,)
    tasks = []
    for i in range(n):
        typ = kinds[i % len(kinds)]
        level = i // len(kinds) % 3
        key = f"{seed}:{typ}:{i // len(kinds)}"
        rng = random.Random(key)
        extra = {}
        if i // len(kinds) >= (34 if typ == "arithmetic" else 33):
            key = "v2:" + key
            family, prompt, gold = expanded.make(typ, level, random.Random(key))
            extra["family"] = family
        elif typ == "arithmetic":
            value = rng.randint(100, 9999)
            expr = str(value)
            for _ in range((1, 3, 5)[level]):
                op = rng.choice("+-*")
                x = rng.randint(2, 19 if op == "*" else 999)
                expr = f"({expr} {op} {x})"
                value = (
                    value + x if op == "+" else value - x if op == "-" else value * x
                )
            prompt = f"Calculate {expr}. Return an integer."
            gold = str(value)
        else:
            names = [f"P{x}" for x in rng.sample(range(100, 1000), (4, 6, 9)[level])]
            facts = [f"{a} is taller than {b}." for a, b in zip(names, names[1:])]
            rng.shuffle(facts)
            if typ == "logic":
                rank = rng.randrange(len(names))
                options = rng.sample([x for x in names if x != names[rank]], 3)
                idx = rng.randrange(4)
                options.insert(idx, names[rank])
                gold = "ABCD"[idx]
                question = f"Which person ranks {rank+1} from tallest? Return A/B/C/D. "
                question += " ".join(f"{c}) {x}" for c, x in zip("ABCD", options))
            else:
                gap = (1, 3, 6)[level]
                start = rng.randrange(len(names) - gap)
                a, b = names[start], names[start + gap]
                gold = rng.choice(["true", "false"])
                if gold == "false":
                    a, b = b, a
                question = f"True or false? {a} is taller than {b}."
            prompt = "\n".join([question, *facts])
        assert recompute(prompt) == gold
        tasks.append(
            dict(
                **extra,
                task_id=key,
                generator_seed=seed,
                task_type=typ,
                difficulty=LEVELS[level],
                prompt=prompt,
                gold_answer=gold,
            )
        )
    return tasks


def save(tasks: list[dict]) -> None:
    DATA.write_text("".join(json.dumps(t) + "\n" for t in tasks))
