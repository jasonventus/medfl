"""Keep the self-contained page aligned with release-readiness.json.
Run after an evidence update: python sync-release-page.py
Validate without writing: python sync-release-page.py --check
"""
import argparse
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    data=json.loads((ROOT/'release-readiness.json').read_text(encoding='utf-8'))
    path=ROOT/'release.html'
    html=path.read_text(encoding='utf-8')
    prefix,rest=html.split('const DATA=',1)
    current,suffix=rest.split(';const COPY=',1)
    if args.check:
        same=json.loads(current)==data
        print('Page data matches JSON' if same else 'Page is stale; run python sync-release-page.py')
        return 0 if same else 1
    path.write_text(prefix+'const DATA='+json.dumps(data,ensure_ascii=False,allow_nan=False)+';const COPY='+suffix,encoding='utf-8')
    print('Page data synchronized')
    return 0

if __name__=='__main__': raise SystemExit(main())
