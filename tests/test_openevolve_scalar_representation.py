"""Benign fixtures only: no model calls or generated Python execution."""
import importlib.util
import math
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "experiments" / "openevolve_scalar_representation"
spec = importlib.util.spec_from_file_location("scalar_evaluator_fixture", BENCH / "evaluator.py")
evaluator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluator)


class ScalarRepresentationTests(unittest.TestCase):
    def score(self, source):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "candidate.py"
            p.write_text(source, encoding="utf-8")
            return evaluator.evaluate(str(p))

    def test_existing_positive_control_seed(self):
        result = evaluator.evaluate(str(BENCH / "initial_program.py"))
        self.assertAlmostEqual(result["train_rmse"], math.sqrt(2.8))
        self.assertEqual(result["valid_expression"], 1.0)

    def test_known_quadratic_fixture_not_evolved(self):
        result = self.score("def predict(x):\n    return x*x\n")
        self.assertEqual(result, {"combined_score": 1.0, "train_rmse": 0.0, "valid_expression": 1.0})
        self.assertNotIn("held_out_rmse", result)

    def test_held_out_review_not_fitness(self):
        result = evaluator.review(str(BENCH / "initial_program.py"))
        self.assertAlmostEqual(result["held_out_rmse"], 1.25)

    def test_disallowed_syntax(self):
        for source in (
            "import math\ndef predict(x): return x*x",
            "def predict(x): return abs(x)",
            "def predict(x): return x.__class__",
            "def predict(x): return [x for x in []]",
            "def predict(x): return x**2",
            "def predict(x): return True",
            "def predict(x=2): return x*x",
            "@unknown\ndef predict(x): return x",
            "def predict(x):\n    y=x\n    return y",
            "def predict(x): return 1e999",
            "def predict(x): return 1000000*1000000",
            "def predict(x): return " + "1+"*80 + "1",
            "#" * 1025,
        ):
            with self.subTest(source=source[:80]):
                self.assertEqual(self.score(source), {"combined_score": 0.0, "valid_expression": 0.0})

    def test_candidate_is_never_imported(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "candidate.py"
            marker = Path(tmp) / "sentinel"
            p.write_text("open(" + repr(str(marker)) + ", 'w').write('bad')\ndef predict(x): return x*x")
            self.assertEqual(evaluator.evaluate(str(p))["valid_expression"], 0.0)
            self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
