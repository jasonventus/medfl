"""Synchronize the standalone trilingual page and its checked effective statuses.
--github queries actual approvals. Without it, claimed verified tasks stay blocked.
--check detects stale data or audit fingerprints without modifying the page.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('release_check',ROOT/'release-check.py')
checker=importlib.util.module_from_spec(spec); spec.loader.exec_module(checker)

def canonical(data): return json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def safe_json(data): return json.dumps(data,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true');parser.add_argument('--github',action='store_true')
    args=parser.parse_args()
    data=json.loads((ROOT/'release-readiness.json').read_text(encoding='utf-8'))
    path=ROOT/'release.html';html=path.read_text(encoding='utf-8')
    prefix,rest=html.split('const DATA=',1);current,suffix=rest.split(';const COPY=',1)
    fingerprint=hashlib.sha256(canonical(data)).hexdigest()
    marker=r'/\* audit:start \*/const AUDIT=(.*?);/\* audit:end \*/\n?'
    found=re.search(marker,prefix)
    if args.check:
        audit=json.loads(found.group(1)) if found else {}
        same=json.loads(current)==data and audit.get('input_sha256')==fingerprint and 'effective_statuses' in audit
        print('Page data and audit fingerprint match' if same else 'Page stale: run python sync-release-page.py')
        return 0 if same else 1
    result=checker.audit(data,checker.GitHubReader() if args.github else None)
    if not result['summary_consistent']:
        print('Evidence contains invalid or unverified claims; refusing to publish completion')
        # Render effective blocked states even when a verified claim is unsubstantiated.
    result['input_sha256']=fingerprint
    prefix=re.sub(marker,'',prefix)
    prefix+='/* audit:start */const AUDIT='+safe_json(result)+';/* audit:end */\n'
    path.write_text(prefix+'const DATA='+safe_json(data)+';const COPY='+suffix,encoding='utf-8')
    print('Synchronized page; submission_ready='+str(result['submission_ready']))
    return 0 if result['summary_consistent'] else 1
if __name__=='__main__':raise SystemExit(main())
