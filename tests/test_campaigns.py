import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from evostrategy.studio import campaigns, evolution_experiments as evo
from evostrategy.studio.evidence_integrity import ArtifactError

class CampaignTests(unittest.TestCase):
    def test_sealed_protocol_and_explicit_execution(self):
        with tempfile.TemporaryDirectory() as d, patch.object(campaigns,"CAMPAIGNS",Path(d)/"campaigns"), patch.object(evo,"EVOLUTION_ARTIFACTS",Path(d)/"evolution"):
            m=campaigns.create(question="Variability?",hypothesis="Different seeds",seeds=[42,43],maxiter=3,popsize=5)
            cid=m["campaign_id"]
            self.assertEqual(campaigns.inspect(cid)["counts"]["missing"],2)
            self.assertEqual(evo.list_recorded_experiments(),[])
            self.assertEqual(len(campaigns.inventory()),1)
            r=campaigns.execute(cid)
            self.assertEqual(r["counts"]["completed"],2)
            self.assertEqual(r["statistics"]["total_nfev_verified"],80)
            self.assertEqual(r["execution_state"],"finished")
            self.assertEqual(r,campaigns.inspect(cid))
            self.assertEqual(len(evo.list_recorded_experiments()),2)
            with self.assertRaises(ArtifactError): campaigns.execute(cid)

    def test_failed_trial_remains_visible(self):
        with tempfile.TemporaryDirectory() as d, patch.object(campaigns,"CAMPAIGNS",Path(d)), patch.object(evo,"run_and_record_scipy_evolution",side_effect=RuntimeError("test failure")):
            m=campaigns.create(question="Q",hypothesis="H",seeds=[1],maxiter=1,popsize=5)
            r=campaigns.execute(m["campaign_id"])
            self.assertEqual(r["counts"]["failed"],1)
            self.assertIsNone(r["statistics"]["objective"])

    def test_budget_and_summary(self):
        with self.assertRaises(ArtifactError): campaigns.create(question="Q",hypothesis="H",seeds=[1,1],maxiter=1,popsize=5)
        with self.assertRaises(ArtifactError): campaigns.create(question="Q",hypothesis="H",seeds=list(range(20)),maxiter=40,popsize=15)
        self.assertEqual(campaigns._summary([1,2,3,4])["median"],2.5)
        self.assertEqual(campaigns._summary([1,2,3,4])["iqr"],1.5)

    def test_reference_reuse_and_budget(self):
        with tempfile.TemporaryDirectory() as d, patch.object(campaigns,"CAMPAIGNS",Path(d)/"campaigns"), patch.object(evo,"EVOLUTION_ARTIFACTS",Path(d)/"evolution"):
            for cost in (160801,0):
                m=campaigns.create(question="Q",hypothesis="H",seeds=[42],maxiter=1,popsize=5)
                r=campaigns.execute(m["campaign_id"])
                self.assertEqual(r["counts"]["completed"],1)
                self.assertEqual(r["computational_accounting"]["reference_evaluations_this_execution"],cost)
                self.assertEqual(r["computational_accounting"]["verified_solver_evaluations"],20)
                self.assertGreater(r["computational_accounting"]["scalar_checks_this_inspection"],0)

    def test_manifest_revalidation_and_unsealed_child(self):
        from evostrategy.studio.evidence_integrity import atomic_record
        with tempfile.TemporaryDirectory() as d, patch.object(campaigns,"CAMPAIGNS",Path(d)):
            m=campaigns.create(question="Q",hypothesis="H",seeds=[42],maxiter=1,popsize=5)
            cid=m["campaign_id"]
            atomic_record(Path(d),cid,{**m,"evaluation_budget_upper_bound":1},replace=True)
            with self.assertRaises(ArtifactError):
                campaigns.inspect(cid)
            atomic_record(Path(d),cid,m,replace=True)
            sub=Path(d)/cid
            sub.mkdir()
            (sub/"execution.json").write_text('{"record_id":"execution"}')
            with self.assertRaises(ArtifactError):
                campaigns.inspect(cid)
