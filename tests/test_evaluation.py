import unittest
from src.evaluation import metrics, paired


class MetricsTests(unittest.TestCase):
    def test_metrics(self):
        a = dict(
            task_id="a",
            is_correct=True,
            task_type="claim",
            difficulty="easy",
            error_type=None,
            confidence=0.8,
            needs_verification=False,
            uncertainty="",
            gold_answer="true",
            model_answer="true",
            short_explanation="fact",
            latency_seconds=1,
            estimated_cost=None,
        )
        b = dict(
            a,
            task_id="b",
            is_correct=False,
            needs_verification=True,
            uncertainty="order",
            gold_answer="false",
            error_type="wrong_answer",
        )
        c = dict(a, task_id="c", is_correct=None, error_type="parse_error")
        result = metrics([a, b, c])
        for key in (
            "accuracy",
            "claim_precision",
            "verification_rate",
            "overconfidence_rate",
        ):
            self.assertEqual(result[key], 0.5)
        for key in (
            "claim_recall",
            "verification_precision",
            "verification_recall",
            "uncertainty_error_correlation",
        ):
            self.assertAlmostEqual(result[key], 1)
        self.assertAlmostEqual(result["calibration_ece"], 0.3)
        self.assertAlmostEqual(result["brier"], 0.34)
        mixed = metrics([a, b, dict(b, confidence=0.799), c])
        self.assertEqual(mixed["error_rate"], 2 / 3)
        self.assertEqual(mixed["overconfidence_rate"], 1 / 3)
        self.assertIsNone(metrics([c])["accuracy"])
        delta = paired(
            {"solo": [a, b, c], "ai_observer": [dict(b, is_correct=True), c]}
        )[0]
        self.assertEqual(delta["matched"], 1)
        self.assertEqual(delta["accuracy_difference"], 1)
