import unittest
from evostrategy.studio.historical_attempts import historical_attempts,parse_log,LOGS
from evostrategy.studio.paths import ROOT


class HistoricalAttemptTests(unittest.TestCase):
    def test_actual_math_logs(self):
        diff=historical_attempts("openevolve_diff_run")
        full=historical_attempts("openevolve_full_rewrite_run")
        for r in (diff,full):
            self.assertEqual(r["status"],"reconciled",r["issues"])
            self.assertEqual(len(r["attempts"]),3)
            self.assertFalse(r["source_executed"])
            self.assertEqual(len(r["log_sha256"]),64)
        self.assertEqual(diff["summed_attempt_tokens"]["total"],6411)
        self.assertEqual(full["summed_attempt_tokens"]["total"],5902)
        self.assertTrue(all(a["program_id"] is None and a["reported_iteration_duration_s"] is None for a in diff["attempts"]))
        self.assertTrue(all(a["recorded_evaluation_status"]=="failed" and a["checkpoint_status"]=="matched_identity" for a in full["attempts"]))
        self.assertAlmostEqual(sum(a["reported_iteration_duration_s"] for a in full["attempts"]),42.06)

    def test_missing_or_changed_log_entries_not_reconciled(self):
        p=ROOT/"artifacts"/"phase0"/"openevolve_diff_run"/"logs"/LOGS["openevolve_diff_run"]
        original=p.read_text()
        for changed in (
            original.replace("total_tokens=6411","total_tokens=6412"),
            "\n".join(l for l in original.splitlines() if "Iteration 2 error" not in l),
            original.replace("tokens: 2096","tokens: 2097"),
            original.replace("Evolution completed -","Unknown completion -"),
        ):
            self.assertTrue(parse_log(changed)["issues"])

    def test_other_runs_not_supported(self):
        for r in ("../phase0","openevolve_mpe2_run","unknown"):
            with self.assertRaises(ValueError):
                historical_attempts(r)
