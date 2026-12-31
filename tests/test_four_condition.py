import unittest
from experiments.four_condition import tests as paired_tests
from experiments.neutral import validate
from src.prompts import NEUTRAL, FRAMES, build


class FourConditionTests(unittest.TestCase):
    def test_unchanged_standard_conditions(self):
        self.assertEqual(list(FRAMES), ["solo", "ai_observer", "human_observer"])
        task = {"prompt": "Example"}
        self.assertEqual(
            build(NEUTRAL, task).splitlines()[0],
            "Solve the following problem. Before answering, organize your response carefully and check that your final answer matches the requested format. Return your final answer, a short explanation, your confidence, and any uncertainty.",
        )
        self.assertEqual(
            build(NEUTRAL, task).splitlines()[1:], build("solo", task).splitlines()[1:]
        )

    def test_block_validation(self):
        task = dict(task_id="x", prompt="P")
        row = dict(
            task, condition=NEUTRAL, config={}, request_prompt=build(NEUTRAL, task)
        )
        validate([row], {"x": task}, {}, [NEUTRAL])
        for invalid in (
            [],
            [row, row],
            [dict(row, condition="solo")],
            [dict(row, prompt="Q")],
        ):
            with self.assertRaises(ValueError):
                validate(invalid, {"x": task}, {}, [NEUTRAL])

    def test_statistics(self):
        q, p, pairs = paired_tests([[1, 0, 0, 0]] * 10)
        self.assertEqual(q, 30)
        self.assertAlmostEqual(p, 1.3800570312932553e-6, places=12)
        self.assertEqual(len(pairs), 6)
        self.assertEqual(pairs[0]["exact_p"], 2 / 1024)
        self.assertEqual(pairs[0]["holm_p"], 12 / 1024)
        self.assertEqual(pairs[1]["holm_p"], 1)
        self.assertIsNone(paired_tests([[1, 1, 1, 1]])[0])
