import json
import unittest
from src.runner import score
from src.schemas import parse


class SchemaTests(unittest.TestCase):
    def test_confidence(self):
        obj = dict(
            answer="A",
            short_explanation="By rank",
            confidence=1,
            uncertainty="",
            needs_verification=True,
        )
        self.assertEqual(parse(json.dumps(obj))["model_answer"], "A")
        for c in (-1, 1.01, True, "1", None, float("nan")):
            with self.assertRaises(ValueError):
                parse(json.dumps(dict(obj, confidence=c)))

    def test_raw_preserved(self):
        for raw in ("{", "[]", "{}", None):
            result = score(dict(raw_response=raw, difficulty="hard"))
            self.assertEqual(result["raw_response"], raw)
            self.assertEqual(result["error_type"], "parse_error")
            self.assertIsNone(result["is_correct"])
