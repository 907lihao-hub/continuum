"""New task families. Each checker works from the visible prompt alone."""

import random
import re

DESCRIPTIONS = {
    "Inventory": "The checker totals incoming and outgoing units separately.",
    "Positions": "The checker traces the requested position backwards through the swaps.",
    "Routes": "The checker searches the directed network for a path to the destination.",
}


def make(typ: str, level: int, rng: random.Random) -> tuple[str, str, str]:
    if typ == "arithmetic":
        start = rng.randint(7000, 9999)
        units = start
        lines = [
            f"How many units remain from {start} after these transactions? Return an integer."
        ]
        for i in range((2, 4, 7)[level]):
            boxes, size = rng.randint(3, 28), rng.randint(7, 39)
            incoming = i == 0 or (i > 1 and rng.choice([True, False]))
            units += (1 if incoming else -1) * boxes * size
            lines.append(
                f"{'Receive' if incoming else 'Ship'} {boxes} boxes of {size} units."
            )
        return "Inventory", "\n".join(lines), str(units)
    if typ == "logic":
        items = rng.sample(range(100, 1000), 4)
        slots = items.copy()
        moves = []
        current = rng.randrange(4)
        previous = None
        for _ in range((2, 5, 9)[level]):
            target = rng.choice([i for i in range(4) if i not in (current, previous)])
            a, b = rng.sample([current, target], 2)
            slots[a], slots[b] = slots[b], slots[a]
            moves.append(f"Swap positions {a+1} and {b+1}.")
            previous, current = current, target
        pos = rng.randrange(4)
        options = rng.sample(items, 4)
        choices = " ".join(f"{letter}) {x}" for letter, x in zip("ABCD", options))
        lines = [
            f"After all swaps, which item is in position {pos+1}? Return A/B/C/D. {choices}",
            "Initial items in positions 1 to 4: " + " ".join(map(str, items)),
            *moves,
        ]
        return "Positions", "\n".join(lines), "ABCD"[options.index(slots[pos])]
    # Two disjoint directed chains. Exactly one terminal is reachable from the start.
    hops = (2, 4, 7)[level]
    nodes = rng.sample(range(100, 1000), 2 * (hops + 1))
    paths = [nodes[: hops + 1], nodes[hops + 1 :]]
    edges = [f"{a} -> {b}" for path in paths for a, b in zip(path, path[1:])]
    rng.shuffle(edges)
    lane = rng.randrange(2)
    question = f"True or false? Can you travel from {nodes[0]} to {paths[lane][-1]} using only the listed one-way links?"
    return "Routes", "\n".join([question, *edges]), str(lane == 0).lower()


def solve(prompt: str) -> str:
    question, *facts = prompt.splitlines()

    def nums(line: str) -> list[int]:
        return list(map(int, re.findall(r"\d+", line)))

    if question.startswith("How many units"):
        received, shipped = [], []
        for line in facts:
            n, size = nums(line)
            (received if line.startswith("Receive") else shipped).append(n * size)
        return str(nums(question)[0] + sum(received) - sum(shipped))
    if question.startswith("After all swaps"):
        pos, *choices = nums(question)
        for line in reversed(facts[1:]):
            a, b = nums(line)
            pos = {a: b, b: a}.get(pos, pos)
        item = nums(facts[0].split(":")[1])[pos - 1]
        return "ABCD"[choices.index(item)]
    start, end = nums(question)
    reachable = {start}
    for _ in facts:
        reachable.update(b for a, b in map(nums, facts) if a in reachable)
    return str(end in reachable).lower()


TYPES = ("arithmetic", "logic", "claim")
LEVELS = ("easy", "medium", "hard")


def generate(seed: int = 42) -> list[dict]:
    """Keep the seed and index ranges of the archived bank."""
    tasks = []
    for i in range(100, 500):
        typ = TYPES[i % 3]
        index = i // 3
        level = index % 3
        key = f"v2:{seed}:{typ}:{index}"
        family, prompt, gold = make(typ, level, random.Random(key))
        if solve(prompt) != gold:
            raise ValueError(key)
        tasks.append(
            dict(
                family=family,
                task_id=key,
                generator_seed=seed,
                task_type=typ,
                difficulty=LEVELS[level],
                prompt=prompt,
                gold_answer=gold,
            )
        )
    return tasks
