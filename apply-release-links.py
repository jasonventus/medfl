"""Restore release entry points after running tools/build_site.py."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
for name,lang,label in [('index.html','ko','연구 진행과 발표 준비'),('en.html','en','Research progress and release preparation'),('zh.html','zh','研究进度与发布准备'),('progress.html','ko','연구 진행과 발표 준비 · Progress · 进度')]:
    p=ROOT/name; text=p.read_text()
    if 'release.html?lang=' not in text:
        text=text.replace('<body>','<body><aside style="padding:16px;background:#12384b;text-align:center"><a style="color:white" href="release.html?lang='+lang+'">'+label+' · 2026-12-11</a></aside>',1)
    p.write_text(text)
