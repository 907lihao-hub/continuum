import unittest
from itertools import permutations, product
from src.statistics import exact_q, holm


class Subgroups(unittest.TestCase):
    def test_enumeration(self):
        b = [(1, 1, 1, 1), (1, 0, 0, 0), (1, 1, 0, 0), (1, 1, 1, 0)]

        def stat(blocks):
            return sum(sum(c) ** 2 for c in zip(*blocks))

        values = [stat(x) for x in product(*(set(permutations(row)) for row in b))]
        self.assertEqual(exact_q(b), sum(x >= stat(b) for x in values) / len(values))
        self.assertEqual(exact_q([[1, 1, 1, 0]] * 5), 1 / 256)
        self.assertIsNone(exact_q([[1] * 4]))

    def test_adjustment(self):
        rows = [dict(exact_p=p) for p in [0.01, None, 0.011]]
        holm(rows)
        self.assertEqual([r["global_holm"] for r in rows], [0.03, None, 0.03])

    def test_overall(self):
        from src.statistics import tests

        q, p, pairs = tests([[1, 0, 0, 0]] * 10)
        self.assertEqual(q, 30)
        self.assertAlmostEqual(p, 1.3800570312932553e-6, places=12)
        self.assertEqual(len(pairs), 6)
        self.assertEqual(pairs[0]["exact_p"], 2 / 1024)
        self.assertEqual(pairs[0]["holm_p"], 12 / 1024)
