import unittest
from src.provenance import inputs
from src.task_generators import generate, solve


class Tasks(unittest.TestCase):
    def test_bank(self):
        tasks = inputs()[1]
        self.assertEqual(generate(), tasks)
        self.assertEqual(len(set(t["prompt"] for t in tasks)), 400)
        for t in tasks:
            self.assertEqual(solve(t["prompt"]), t["gold_answer"])

    def test_examples(self):
        self.assertEqual(
            solve(
                "How many units remain from 42?\nReceive 2 boxes of 5 units.\nShip 3 boxes of 4 units."
            ),
            "40",
        )
        self.assertEqual(
            solve(
                "After all swaps, position 2? A) 22 B) 44 C) 33 D) 11\nInitial items in positions 1 to 4: 11 22 33 44\nSwap positions 1 and 3.\nSwap positions 3 and 2."
            ),
            "D",
        )
        self.assertEqual(solve("Can you travel from 1 to 3?\n2 -> 3\n1 -> 2"), "true")
        self.assertEqual(solve("Can you travel from 1 to 3?\n3 -> 2\n1 -> 2"), "false")
