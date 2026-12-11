import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('release_check',ROOT/'release-check.py')
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

class ReleaseChecks(unittest.TestCase):
    def setUp(self): self.data=json.loads((ROOT/'release-readiness.json').read_text())
    def bad(self): self.assertFalse(module.audit(self.data)['summary_consistent'])
    def test_current_summary_is_consistent_but_blocked(self):
        r=module.audit(self.data); self.assertTrue(r['summary_consistent']); self.assertFalse(r['submission_ready']); self.assertEqual(r['isic_retention_recomputed_pct'],42.13)
    def test_over_budget_cannot_hide_behind_rounding(self): self.data['methods']['B5']['epsilon']=3.00001; self.bad()
    def test_nan_rejected(self): self.data['methods']['P1']['ba'][0]=float('nan'); self.bad()
    def test_wrong_denominator_detected(self): self.data['isic_retention_pct']=50.93; self.bad()
    def test_missing_seed_evidence_detected(self): self.data['methods']['P1']['seeds']=1; self.bad()
    def test_minority_average_detected(self): self.data['methods']['P1']['minority_mean'][0]=99; self.bad()
    def test_missing_method_detected(self): del self.data['methods']['P2']; self.bad()
    def test_unreviewed_completion_rejected(self): self.data['tasks'][0]['status']='verified'; self.bad()
    def test_self_review_rejected(self):
        t=self.data['tasks'][0]; t['status']='verified'; self.data['review_receipts']=[{'task_id':t['id'],'reviewer':t['owner'],'evidence_url':'https://github.com/jasonventus/healthcare-ai-project05/pull/7','snapshot':self.data['research_evidence_sha']}]; self.bad()
    def test_stale_receipt_rejected(self):
        t=self.data['tasks'][0]; t['status']='verified'; self.data['review_receipts']=[{'task_id':t['id'],'reviewer':'kimeg02','evidence_url':'https://github.com/jasonventus/healthcare-ai-project05/pull/7','snapshot':'0'*40}]; self.bad()
    def test_missing_required_gates_rejected(self): self.data['tasks']=[]; self.bad()
    def test_global_privacy_claim_rejected(self): self.data['privacy_scope']='all_releases_certified'; self.bad()

if __name__=='__main__': unittest.main()
