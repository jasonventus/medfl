"""Check source-bound published metrics and, optionally, live GitHub approvals.
Offline consistency is not experimental reproduction or a privacy certificate.
Exit 0 = requested checks pass; 1 = invalid/unverified claims; 2 = release blocked.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parent
SOURCE_SHA256 = '79d449f2852213d49a4794658c2b68a14f1ff61b56a2e1471786cf80cb6be896'
SOURCE_COMMIT = 'fe80cc9133e3deda43ffbde5f15fcf91f1308da1'
MEMBERS = {'jasonventus', 'fanrunkun1', 'guo03122-commits', 'kimeg02'}
REPOSITORIES = {'jasonventus/medfl', 'jasonventus/healthcare-ai-project05'}
REQUIRED = {'manuscript', 'member_review', 'privacy', 'ethics', 'authors', 'availability', 'data_audit'}

def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

def load_reference(path=None):
    raw = (path or ROOT / 'published-results.py').read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('Pinned published source checksum mismatch')
    constants = {}
    for node in ast.parse(raw.decode('utf-8')).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in {'METHODS', 'EPS', 'PER_CLASS'}:
                    constants[target.id] = ast.literal_eval(node.value)
    fields = {'ba':'balanced_acc','macro_f1':'macro_f1','df':'DF','vasc':'VASC','minority_mean':'minority_mean'}
    return {name: {**{k:list(row[v]) for k,v in fields.items()}, 'seeds':row['seeds'],
                   'epsilon':constants['EPS'][name], 'delta':1e-5 if constants['EPS'][name] is not None else None}
            for name,row in constants['METHODS'].items()}

class GitHubReader:
    """Read only; token stays in memory and is never written to reports."""
    def get(self, path):
        if not path.startswith('/repos/jasonventus/'):
            raise ValueError('Unexpected API destination')
        headers = {'Accept':'application/vnd.github+json','User-Agent':'medfl-evidence-check'}
        if os.environ.get('GITHUB_TOKEN'):
            headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
        request = urllib.request.Request('https://api.github.com' + path, headers=headers)
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)

    def approval(self, receipt, owner):
        repo, number, sha = receipt.get('repository'), receipt.get('pr_number'), receipt.get('commit_sha')
        if repo not in REPOSITORIES or type(number) is not int or number < 1 or not re.fullmatch(r'[0-9a-f]{40}', str(sha)):
            return False
        pr = self.get(f'/repos/{repo}/pulls/{number}')
        if pr['head']['sha'] != sha:
            return False
        author = pr['user']['login']
        latest = {}
        for page in range(1, 21):
            reviews = self.get(f'/repos/{repo}/pulls/{number}/reviews?per_page=100&page={page}')
            for review in reviews:
                if review['state'] != 'COMMENTED':
                    latest[review['user']['login']] = review
            if len(reviews) < 100:
                break
        else:
            raise ValueError('Review pagination limit reached')
        return any(user in MEMBERS and user not in {owner, author} and
                   r['state'] == 'APPROVED' and r.get('commit_id') == sha
                   for user, r in latest.items())


def audit(data, github=None, reference=None):
    checks, problems = [], []
    def check(name, passed):
        checks.append({'name':name, 'passed':bool(passed)})
    reference = load_reference() if reference is None else reference
    methods = data.get('methods', {})
    check('schema_version', data.get('schema') == 2)
    check('pinned_source_identity', data.get('source_sha256') == SOURCE_SHA256 and data.get('public_base_sha') == SOURCE_COMMIT)
    check('all_methods_equal_pinned_source', methods == reference)
    for name, row in methods.items():
        for metric in ['ba','macro_f1','df','vasc','minority_mean']:
            pair = row.get(metric)
            check(name+'_'+metric, isinstance(pair,list) and len(pair)==2 and all(finite(x) for x in pair)
                  and 0 <= pair[0] <= 100 and 0 <= pair[1] <= 100)
        check(name+'_three_seeds', type(row.get('seeds')) is int and row['seeds'] == 3)
        eps = row.get('epsilon')
        check(name+'_epsilon', eps is None if name in {'B0','B2'} else finite(eps) and 0 < eps <= 3 and row.get('delta') == 1e-5)
        if all(isinstance(row.get(k),list) and len(row[k])==2 and finite(row[k][0]) for k in ['df','vasc','minority_mean']):
            check(name+'_minority_mean', abs((row['df'][0]+row['vasc'][0])/2-row['minority_mean'][0]) <= .011)
    retention = None
    try:
        numerator, denominator = methods['P2-LA']['ba'][0], methods['B0']['ba'][0]
        if finite(numerator) and finite(denominator) and denominator > 0:
            retention = numerator / denominator * 100
    except (KeyError, IndexError, TypeError):
        pass
    check('isic_retention', retention is not None and finite(data.get('isic_retention_pct')) and abs(retention-data['isic_retention_pct']) < .01)
    check('privacy_scope', data.get('privacy_scope') == 'per_run_reported_not_release_certified')
    check('new_training_not_claimed', data.get('new_training_performed') is False)
    for key in ['research_main_sha','research_evidence_sha']:
        check(key, bool(re.fullmatch(r'[0-9a-f]{40}', str(data.get(key,'')))))
    tasks, receipts = data.get('tasks', []), data.get('review_receipts', [])
    ids = [t['id'] for t in tasks]
    check('unique_tasks', len(set(ids)) == len(ids))
    check('required_gates', REQUIRED <= {t['id'] for t in tasks if t.get('required') is True})
    effective, blocked = {}, []
    for task in tasks:
        status = task.get('status')
        check(task['id']+'_status', status in {'pending','in_progress','review_requested','verified'})
        check(task['id']+'_owner', task.get('owner') in MEMBERS)
        effective[task['id']] = status
        if status == 'verified':
            candidates = [r for r in receipts if r.get('task_id') == task['id'] and r.get('snapshot') == data['research_evidence_sha']]
            approved = False
            if github is not None:
                for receipt in candidates:
                    try:
                        if github.approval(receipt, task['owner']):
                            approved = True
                            break
                    except (ValueError, KeyError, OSError) as error:
                        problems.append({'task':task['id'], 'reason':type(error).__name__})
            check(task['id']+'_live_github_approval', approved)
            if not approved:
                effective[task['id']] = 'review_requested'
        if task.get('required') and effective[task['id']] != 'verified':
            blocked.append(task['id'])
    good = all(c['passed'] for c in checks)
    return {'schema':2,'checked_on':data['checked_on'], 'checks_passed':sum(c['passed'] for c in checks),
            'checks_total':len(checks),'summary_consistent':good,'submission_ready':bool(good and not blocked),
            'github_checked':github is not None, 'blocking_tasks':blocked,'effective_statuses':effective,
            'isic_retention_recomputed_pct':round(retention,2) if retention is not None else None,
            'source_sha256':SOURCE_SHA256, 'verification_scope':'pinned published summary and optional live approvals; raw seed results and accountant states not reproduced',
            'problems':problems,'checks':checks}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=ROOT/'release-readiness.json')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--github', action='store_true')
    parser.add_argument('--require-ready', action='store_true')
    args = parser.parse_args()
    try:
        data = json.loads(args.data.read_text(encoding='utf-8'))
        result = audit(data, GitHubReader() if args.github else None)
        output = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n'
        if args.output: args.output.write_text(output, encoding='utf-8')
        print(output)
        return 1 if not result['summary_consistent'] else (2 if args.require_ready and not result['submission_ready'] else 0)
    except (ValueError, KeyError, TypeError, IndexError, OSError, AttributeError) as error:
        print(json.dumps({'summary_consistent':False,'error_type':type(error).__name__,'error':str(error)}))
        return 1

if __name__ == '__main__': raise SystemExit(main())
