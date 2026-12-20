from pathlib import Path
import fitz,re,zipfile,collections
from html.parser import HTMLParser
from urllib.parse import unquote,urlsplit
root=Path.cwd(); repo=root/'lp-final-release'; docs=repo/'docs'; release=root/'lp-release-assets'
chapters=list((repo/'GPT/pdf/章节').glob('*/*.pdf'))
assert len(chapters)==80 and max(p.stat().st_size for p in chapters)<100*1024**2
md=list((repo/'GPT/md/章节').glob('*/*.md'))
assert len(md)==80
with fitz.open(release/'lianping-zhou-zhi-annotated.pdf') as d, fitz.open(root/'lp-final-work/pdf/old-bound.pdf') as old:
 assert len(d)==737 and len(d.get_toc())==170 and d.get_toc()[:166]==old.get_toc()
 assert '原書未載刊畢年干支' in d[1].get_text() and '雍正十年冬刊刻告竣' not in d[1].get_text()
 for i in (0,): assert d[i].get_pixmap().samples==old[i].get_pixmap().samples
 for page, string in ((734,'祝壽'),(735,'進賢門'),(736,'司正')): assert string in d[page].get_text(), page
 p=next(f for f in chapters if f.name.startswith('09 '))
 with fitz.open(p) as map_doc:
  t=''.join(p.get_text() for p in map_doc)
  assert '田源' in t and '白源' not in t
with zipfile.ZipFile(release/'lianping-zhou-zhi-markdown-with-images.zip') as z:
 assert not z.testzip()
 for m in md: assert z.read(m.relative_to(repo/'GPT/md').as_posix())==m.read_bytes(),m
class Page(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True); self.urls=[]
 def handle_starttag(self,tag,attrs):
  self.urls.extend(v for k,v in attrs if k in ('href','src') and v)
bad=[]; checked=0
for f in docs.rglob('*.html'):
 p=Page(); p.feed(f.read_text())
 for url in p.urls:
  u=urlsplit(url)
  if u.scheme or u.netloc or not u.path or u.path.startswith('/'): continue
  target=f.parent/unquote(u.path)
  checked+=1
  if not target.exists(): bad.append((str(f),url))
assert not bad, bad[:15]
gpt=(docs/'chapter/009/index.html').read_text()
assert '田源' in gpt and '白源' not in gpt
assert '祝壽' in (docs/'chapter/010/index.html').read_text()
assert '/releases/tag/v1.1.0' in (docs/'downloads/index.html').read_text()
print('80 chapters each, 737 PDF pages, 170 bookmarks,',checked,'local web links verified')
