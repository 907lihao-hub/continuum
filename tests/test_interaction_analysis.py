import unittest
from src.interaction_analysis import prepare, fit, TWO, analyze_interactions
from src.runner import load_run, REPORT


class Interaction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, meta = load_run(REPORT)
        cls.ids = meta["task_ids"]

    def test_design_and_clusters(self):
        df = prepare(self.rows, self.ids)
        result = fit(df, TWO)
        self.assertEqual(result.model.exog.shape, (1600, 24))
        self.assertEqual(result.model.num_group, 400)
        self.assertTrue(all(len(v) == 4 for v in result.model.group_indices.values()))
        self.assertEqual(list(result.model.groups), list(df.task_id))
        term = "condition[T.ai_observer]:difficulty[T.hard]"
        self.assertTrue(
            (
                result.model.exog[:, result.model.exog_names.index(term)]
                == ((df.condition == "ai_observer") & (df.difficulty == "hard"))
            ).all()
        )

    def test_missing_duplicate_invalid(self):
        for rows in [
            self.rows[1:],
            self.rows[4:],
            self.rows + [self.rows[0]],
            [dict(self.rows[0], is_correct=None), *self.rows[1:]],
        ]:
            with self.assertRaises(ValueError):
                prepare(rows, self.ids)

    def test_scopes(self):
        out = analyze_interactions(self.rows, self.ids)
        omnibus = out.query("kind=='omnibus'")
        self.assertEqual(list(omnibus.tasks), [400, 400, 267, 267, 178])
        self.assertEqual(list(omnibus.df), [6, 6, 3, 6, 3])
        self.assertTrue((out.holm_p >= out.p).all())
