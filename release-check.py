"""Offline checks of the published summary and member review receipts.
No training, DP accountant recomputation, or clinical certification is performed.
Run: python release-check.py [--require-ready] [--output FILE]
"""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def audit(data):
    checks = []
    def check(name, ok):
        checks.append({'name': name, 'passed': bool(ok)})
    methods = data.get('methods', {})
    expected = {'B0','B1','B2','B3','B4','B5','P1','P1-block','P2','P2-PCA','P2-LA','P1-block+LA'}
    check('twelve_named_methods', set(methods) == expected)
    def finite(v):
        return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)
    for name, row in methods.items():
        for metric in ['ba','macro_f1','df','vasc','minority_mean']:
            pair = row.get(metric, [])
            check(name+'_'+metric, isinstance(pair,list) and len(pair)==2 and
                  all(finite(x) for x in pair) and 0 <= pair[0] <= 100 and 0 <= pair[1] <= 100)
        check(name+'_three_seeds', row.get('seeds') == 3)
        eps = row.get('epsilon')
        # Exact numeric cap, no rounding-to-four-decimals loophole.
        check(name+'_epsilon', eps is None if name in {'B0','B2'} else
              finite(eps) and 0 < eps <= 3 and row.get('delta') == 1e-5)
        if all(isinstance(row.get(k),list) and len(row[k])==2 and finite(row[k][0])
               for k in ['df','vasc','minority_mean']):
            check(name+'_minority_arithmetic', abs((row['df'][0]+row['vasc'][0])/2-row['minority_mean'][0]) <= .011)
    if {'B0','P2-LA'} <= set(methods):
        denominator = methods['B0'].get('ba',[None])[0]
        numerator = methods['P2-LA'].get('ba',[None])[0]
        ok = finite(denominator) and denominator > 0 and finite(numerator)
        retention = numerator/denominator*100 if ok else None
        check('isic_retention_arithmetic', ok and finite(data.get('isic_retention_pct')) and abs(retention-data['isic_retention_pct']) < .01)
    else:
        retention = None
        check('isic_retention_arithmetic', False)
    check('privacy_scope_is_not_global_certification', data.get('privacy_scope') == 'per_run_reported_not_release_certified')
    check('no_new_training_claim', data.get('new_training_performed') is False)
    check('source_pinned', all(len(data.get(k,''))==40 and all(c in '0123456789abcdef' for c in data[k]) for k in ['research_main_sha','research_evidence_sha','public_base_sha']))
    tasks = data.get('tasks', [])
    check('unique_task_ids', len({x.get('id') for x in tasks}) == len(tasks))
    check('submission_gates_present', {'manuscript','member_review','privacy','ethics','authors','availability'} <= {x.get('id') for x in tasks if x.get('required')})
    receipts = data.get('review_receipts', [])
    members={'jasonventus','fanrunkun1','guo03122-commits','kimeg02'}
    for task in tasks:
        valid = task.get('status') in {'pending','in_progress','verified'}
        check(task['id']+'_status', valid)
        if task.get('status') == 'verified':
            # Metadata check only; humans must confirm actual review in GitHub.
            verified = any(r.get('task_id') == task['id'] and r.get('reviewer') in members
                and r.get('reviewer') != task.get('owner') and r.get('evidence_url','').startswith('https://github.com/jasonventus/')
                and r.get('snapshot') == data['research_evidence_sha'] for r in receipts)
            check(task['id']+'_independent_receipt', verified)
    blocked=[t['id'] for t in tasks if t.get('required') and t.get('status')!='verified']
    passed=all(c['passed'] for c in checks)
    return {'schema':1, 'checked_on':data['checked_on'], 'checks_passed':sum(c['passed'] for c in checks),
            'checks_total':len(checks), 'summary_consistent':passed, 'submission_ready':passed and not blocked,
            'blocking_tasks':blocked, 'isic_retention_recomputed_pct':round(retention,2) if retention is not None else None,
            'verification_scope':'summary arithmetic and review metadata only; no training or accountant rerun', 'checks':checks}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=ROOT/'release-readiness.json')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--require-ready',action='store_true')
    args=parser.parse_args()
    try:
        data=json.loads(args.data.read_text(encoding='utf-8'))
        result=audit(data)
    except (ValueError,KeyError,TypeError,IndexError,OSError) as error:
        print(json.dumps({'summary_consistent':False,'error':str(error)}))
        return 1
    output=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if args.output: args.output.write_text(output,encoding='utf-8')
    print(output)
    return 1 if not result['summary_consistent'] else (2 if args.require_ready and not result['submission_ready'] else 0)

if __name__=='__main__':
    raise SystemExit(main())
