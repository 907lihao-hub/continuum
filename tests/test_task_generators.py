import unittest
from src.task_generators import generate, recompute, TYPES


class GoldTests(unittest.TestCase):
    def test_all_templates(self):
        for kind in TYPES:
            tasks = generate(500, 123, kind)
            self.assertEqual(tasks, generate(500, 123, kind))
            self.assertEqual(len({t["task_id"] for t in tasks}), 500)
            for task in tasks:
                self.assertEqual(recompute(task["prompt"]), task["gold_answer"])

    def test_known_answers(self):
        facts = "\nP2 is taller than P3.\nP1 is taller than P2.\nP3 is taller than P4."
        self.assertEqual(recompute("Calculate ((3 - 5) * 4)."), "-8")
        self.assertEqual(
            recompute("True or false? P4 is taller than P1." + facts), "false"
        )
        self.assertEqual(
            recompute(
                "Which person ranks 2 from tallest? A) P3 B) P2 C) P1 D) P4" + facts
            ),
            "B",
        )

    def test_expansion(self):
        tasks = generate(500)
        self.assertEqual(tasks[:100], generate(100))
        self.assertEqual(len({t["prompt"] for t in tasks}), 500)
        self.assertEqual(len({t["task_id"] for t in tasks}), 500)
        self.assertEqual([t for t in tasks if "family" in t], tasks[100:])
        for t in tasks:
            self.assertEqual(recompute(t["prompt"]), t["gold_answer"])

    def test_new_examples(self):
        self.assertEqual(
            recompute(
                "How many units remain from 42?\nReceive 2 boxes of 5 units.\nShip 3 boxes of 4 units."
            ),
            "40",
        )
        self.assertEqual(
            recompute(
                "After all swaps, position 2? A) 22 B) 44 C) 33 D) 11\nInitial items in positions 1 to 4: 11 22 33 44\nSwap positions 1 and 3.\nSwap positions 3 and 2."
            ),
            "D",
        )
        q = "True or false? Can you travel from 1 to 3?"
        self.assertEqual(recompute(q + "\n2 -> 3\n1 -> 2"), "true")
        self.assertEqual(recompute(q + "\n3 -> 2\n1 -> 2"), "false")
