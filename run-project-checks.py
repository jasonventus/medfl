"""One command for local and CI checks; no third-party packages or patient data."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import urllib.parse

ROOT=Path(__file__).resolve().parent
class Links(HTMLParser):
    def __init__(self): super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if (tag=='a' and key=='href') or (tag in {'script','img','link'} and key in {'src','href'}):
                self.links.append(value)

def main():
    for args in [('release-check.py',),('sync-release-page.py','--check'),('-m','unittest','test_release_check.py')]:
        subprocess.run([sys.executable,*args],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    for name in ['release.html','index.html','en.html','zh.html','progress.html']:
        path=ROOT/name
        if not path.exists(): continue
        parser=Links();parser.feed(path.read_text(encoding='utf-8'))
        for href in parser.links:
            parsed=urllib.parse.urlparse(href)
            if parsed.scheme or parsed.netloc or not parsed.path: continue
            if not (ROOT/urllib.parse.unquote(parsed.path)).exists(): raise ValueError(name+': broken local link '+href)
        if name!='release.html' and 'release.html?lang=' not in path.read_text(encoding='utf-8'):
            raise ValueError(name+': missing release entry')
    print('PASS: pinned summary, page sync, regression tests and local links')
if __name__=='__main__':main()
