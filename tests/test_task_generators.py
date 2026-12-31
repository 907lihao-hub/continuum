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
