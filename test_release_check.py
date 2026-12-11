import importlib.util
import json
from pathlib import Path
import unittest
import tempfile

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('release_check',ROOT/'release-check.py')
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

class FakeGitHub(module.GitHubReader):
    def __init__(self, head, reviews, author='jasonventus'):
        self.head,self.reviews,self.author=head,reviews,author
    def get(self,path):
        return self.reviews if '/reviews?' in path else {'head':{'sha':self.head},'user':{'login':self.author}}

class ReleaseChecks(unittest.TestCase):
    def setUp(self): self.data=json.loads((ROOT/'release-readiness.json').read_text())
    def bad(self,reader=None): self.assertFalse(module.audit(self.data,reader)['summary_consistent'])
    def receipt(self):
        task=self.data['tasks'][0]; task['status']='verified'
        receipt={'task_id':task['id'],'repository':'jasonventus/medfl','pr_number':1,'commit_sha':'a'*40,'snapshot':self.data['research_evidence_sha']}
        self.data['review_receipts']=[receipt]
        return receipt
    def review(self,user='kimeg02',state='APPROVED',commit='a'*40):
        return {'user':{'login':user},'state':state,'commit_id':commit}
    def test_current_summary_consistent_but_blocked(self):
        r=module.audit(self.data); self.assertTrue(r['summary_consistent']); self.assertFalse(r['submission_ready']); self.assertEqual(r['isic_retention_recomputed_pct'],42.13)
    def test_invented_plausible_ba_rejected(self): self.data['methods']['P2']['ba'][0]=99; self.bad()
    def test_correlated_changes_cannot_fake_source(self):
        self.data['methods']['B0']['ba'][0]=80; self.data['isic_retention_pct']=31.12/80*100; self.bad()
    def test_budget_rounding_rejected(self): self.data['methods']['B5']['epsilon']=3.00001; self.bad()
    def test_nan_rejected(self): self.data['methods']['P1']['ba'][0]=float('nan'); self.bad()
    def test_wrong_denominator(self): self.data['isic_retention_pct']=50.93; self.bad()
    def test_seed_missing(self): self.data['methods']['P1']['seeds']=1; self.bad()
    def test_minority_average(self): self.data['methods']['P1']['minority_mean'][0]=99; self.bad()
    def test_missing_method(self): del self.data['methods']['P2']; self.bad()
    def test_source_digest_changed(self): self.data['source_sha256']='0'*64; self.bad()
    def test_modified_reference_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'ref.py'; p.write_text('METHODS = {}')
            with self.assertRaises(ValueError): module.load_reference(p)
    def test_offline_receipt_never_approves(self): self.receipt(); self.bad()
    def test_no_github_reviews_rejected(self): self.receipt(); self.bad(FakeGitHub('a'*40,[]))
    def test_self_review_rejected(self): self.receipt(); self.bad(FakeGitHub('a'*40,[self.review('jasonventus')]))
    def test_task_owner_review_rejected(self): self.receipt(); self.bad(FakeGitHub('a'*40,[self.review('fanrunkun1')]))
    def test_unlisted_reviewer_rejected(self): self.receipt(); self.bad(FakeGitHub('a'*40,[self.review('unknown')]))
    def test_stale_review_rejected(self): self.receipt(); self.bad(FakeGitHub('a'*40,[self.review(commit='b'*40)]))
    def test_pr_head_moved_rejected(self): self.receipt(); self.bad(FakeGitHub('b'*40,[self.review()]))
    def test_dismissed_review_rejected(self): self.receipt(); self.bad(FakeGitHub('a'*40,[self.review(),self.review(state='DISMISSED')]))
    def test_changes_requested_overrides_approval(self): self.receipt(); self.bad(FakeGitHub('a'*40,[self.review(),self.review(state='CHANGES_REQUESTED')]))
    def test_comments_do_not_erase_approval(self):
        self.receipt(); r=module.audit(self.data,FakeGitHub('a'*40,[self.review(),self.review(state='COMMENTED')]))
        self.assertEqual(r['effective_statuses']['manuscript'],'verified'); self.assertFalse(r['submission_ready'])
    def test_current_independent_approval_accepted_for_one_task(self):
        self.receipt(); r=module.audit(self.data,FakeGitHub('a'*40,[self.review()])); self.assertTrue(r['summary_consistent']); self.assertNotIn('manuscript',r['blocking_tasks']); self.assertFalse(r['submission_ready'])
    def test_old_snapshot_rejected(self): self.receipt()['snapshot']='0'*40; self.bad(FakeGitHub('a'*40,[self.review()]))
    def test_other_repository_rejected(self): self.receipt()['repository']='someone/else'; self.bad(FakeGitHub('a'*40,[self.review()]))
    def test_missing_gates(self): self.data['tasks']=[]; self.bad()
    def test_duplicate_gate(self): self.data['tasks'].append(self.data['tasks'][0]); self.bad()
    def test_invalid_status(self): self.data['tasks'][0]['status']='done'; self.bad()
    def test_unknown_owner(self): self.data['tasks'][0]['owner']='unknown'; self.bad()
    def test_no_global_privacy_claim(self): self.data['privacy_scope']='all_releases_certified'; self.bad()
    def test_invalid_numeric_shape(self): self.data['methods']['P1']['ba']=None; self.bad()

if __name__=='__main__': unittest.main()
