from pathlib import Path, PurePosixPath
from collections import OrderedDict
from urllib.parse import quote,unquote,urljoin
from xml.sax.saxutils import escape as xml
import argparse,html,json,re,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor

S = Path(__file__).resolve().parent
ROOT = S.parent
MD = ROOT/'GPT/md'
ap=argparse.ArgumentParser(description='生成《连平州志》静态阅读页。默认仅作本地预览。')
ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--base', help='公开阅读站的实际 HTTPS URL；不提供时为不收录的预览')
ap.add_argument('--repository', help='已确认的 GitHub 仓库 HTTPS URL；仅公开构建使用')
args=ap.parse_args()
if bool(args.base)!=bool(args.repository): ap.error('--base 和 --repository 需一起给出')
if args.base and not all(url.startswith('https://') for url in (args.base,args.repository)):ap.error('仅使用 HTTPS')
OUT=args.out.resolve()
if OUT in (ROOT,MD,S) or ROOT.is_relative_to(OUT): raise SystemExit('不能把站点输出到源文件父目录')
OUT.mkdir(parents=True,exist_ok=True)
BASE=args.base.rstrip('/')+'/' if args.base else ''
REPO=args.repository.rstrip('/') if args.repository else ''
T='连平州志'
HOME_T='连平州志（雍正本）：原书影像、白话译注与 PDF 下载'
HOME_DESC='广东河源连平县地方志《连平州志》（雍正本）全十卷，含原书影像、白话译文、点校原文与今注。此阅读页展示 GPT 版，附原始参考资料。'
H=html.escape
q=lambda s:quote(str(s),safe='/._-')
shutil.copytree(S/'assets',OUT/'assets',dirs_exist_ok=True)
assert (MD/'原图').is_dir()
shutil.copytree(MD/'原图',OUT/'plates',dirs_exist_ok=True)
bymd={}; entries=[]; sitemap=[]
for f in sorted((MD/'章节').rglob('*.md'),key=lambda p:int(p.name.split()[0])):
 i=int(f.name.split()[0]); text=f.read_text()
 title,subtitle,body=re.match(r'^# (.+)\n\n> (.+)\n\n([\s\S]+)',text).groups()
 path=f'chapter/{i:03d}/index.html'
 row=(i,title,subtitle.partition(' · [返回')[0],f.parent.name,body,f,path)
 entries.append(row); bymd[f.resolve()]=path
assert len(entries)==80 and [e[0] for e in entries]==list(range(1,81))
byid={r[0]:r for r in entries}
vols=OrderedDict()
for e in entries:vols.setdefault(e[3],[]).append(e)

def page(path,title,desc,prefix,content):
 public_path=path.removesuffix('index.html')
 head=f'<link rel="canonical" href="{H(BASE+public_path)}">' if BASE else '<meta name="robots" content="noindex,nofollow">'
 if BASE: sitemap.append(BASE+public_path)
 code=f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{H(title)}</title><meta name="description" content="{H(desc)}">
<meta property="og:title" content="{H(title)}"><meta property="og:description" content="{H(desc)}">
{head}<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{prefix}assets/reader.css"></head>
<body id="top"><a class="skip" href="#main">跳到正文</a>
<header class="bar"><div class="wrap"><a class="brand" href="{prefix}index.html">连平州志</a>
<nav aria-label="网站导航">{f'<a href="{H(REPO)}#选择译本">选择译本</a>' if REPO else ""}<a href="{prefix}index.html#contents">全书目录</a><a href="{prefix}downloads/index.html">原书与下载</a></nav></div></header>
{content}
<footer class="footer"><div class="wrap">清 · 卢廷俊重修《连平州志》　｜　GPT 版译注与底本书影　<a href="{prefix}downloads/index.html#edition">整理说明</a></div></footer>
</body></html>'''
 f=OUT/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(code,encoding='utf8')

def href(i):
 return byid[i][-1]
def label(r,pre=''):
 return f'<a href="{pre}{r[-1]}"><span class="idx" aria-hidden="true">{r[0]:02d}</span>{H(r[1])}</a>'
vols_html=[]
for j,(v,rows) in enumerate(vols.items()):
 lis=''.join(f'<li data-keys="{H(v+" "+part)}">{label(r)}</li>' for r in rows for part in [r[2]])
 vols_html.append(f'<section class="card volume" id="vol-{j}"><h3>{H(v)}<span class="counter">{len(rows)} 篇</span></h3><ul class="entries">{lis}</ul></section>')

map_original='plates/issue-04/州城全图.jpg'
assert (OUT/map_original).is_file()
home=f'''<main id="main">
<div class="wrap"><section class="hero">
<div><p class="eyebrow">广东河源 · 连平地方志</p><h1>连平州志</h1>
<p class="subtitle">雍正本 · GPT 白话译注与原书影像</p>
<p class="lead">从设州、筑城到山川风俗，用今天读得懂的文字读一部清代地方志。全书十卷，正文可搜索，每章配有能放大查看的原刻书影。</p>
<div class="links"><a class="cta primary" href="#contents">按卷阅读</a><a class="cta" href="downloads/index.html">原书与下载</a></div>
</div><figure><a href="{q(map_original)}" aria-label="查看州城全图大图"><img src="{q(map_original)}" alt="清代《连平州志》所绘连平州城图，图上标有城门、街道和山水"></a><figcaption>卷一《州城全图》 · 原刻书影</figcaption></figure>
</section>
<section class="section" aria-labelledby="start"><h2 id="start">从这三篇读起</h2>
<div class="paths"><article class="card highlight"><h3><a href="{href(17)}">连平如何设州</a></h3><p>从设治初议和两道谕旨，读连平建州的来由。</p></article>
<article class="card"><h3><a href="{href(10)}">看清代州城图</a></h3><p>把城门、街道和山水放回一张原图上看。</p></article>
<article class="card"><h3><a href="{href(67)}">物产与地方古迹</a></h3><p>看旧志怎样记录田间草木、鱼虫和乡里传闻。</p></article></div></section>
<section class="section" id="contents" aria-labelledby="ctitle"><div class="catalog-head">
<div><p class="eyebrow">按原书卷次编排</p><h2 id="ctitle">全书目录</h2></div>
<label class="query" hidden>筛选篇名或卷次<input id="filter" type="search" placeholder="例如：建置、舆图、贡赋"></label></div>
<p id="count" class="muted" role="status" aria-live="polite">全书 80 个阅读单元</p><div class="volumes">{''.join(vols_html)}</div></section></div></main><script src="assets/reader.js" defer></script>'''
page('index.html',HOME_T,HOME_DESC,'',home)

def convert(row):
 i,title,part,vol,raw,f,path=row
 frag=subprocess.run(['pandoc','--from=markdown-raw_html-implicit_figures','--to=html5','--wrap=none'],input=raw,text=True,capture_output=True,check=True).stdout
 def img(m):
  tag=m[0]
  x=re.search(r'\bsrc="([^"]+)"',tag)
  if not x or x[1].startswith(('http:', 'https:','data:')):return tag
  abs_path=(f.parent/unquote(html.unescape(x[1]))).resolve()
  rel=abs_path.relative_to((MD/'原图').resolve())
  dest='../../plates/'+q(rel.as_posix())
  assert (OUT/'plates'/rel).is_file(),abs_path
  alt=re.search(r'\balt="([^"]*)"',tag)
  caption=alt[1] if alt and alt[1] else H(title+'书影')
  return f'<a href="{dest}" aria-label="放大查看 {caption}"><img src="{dest}" alt="{caption}" loading="lazy" decoding="async"></a>'
 frag=re.sub(r'<img\b[^>]*>',img,frag)
 frag=re.sub(r'<p>(<a href="../../plates/[^\n]+?</a>)</p>',r'<figure>\1</figure>',frag)
 frag=re.sub(r'<table\b[^>]*>',lambda m:'<div class="table-wrap" tabindex="0" aria-label="可横向滚动的表格">'+m[0],frag)
 frag=frag.replace('</table>','</table></div>')
 def link(m):
  given=html.unescape(m[1]); url=given.split('#')[0]
  if not url or re.match(r'(?i)^(?:https?://|mailto:|/)',url):return m[0]
  if url.startswith('../../plates/'):return m[0]
  p=(f.parent/unquote(url)).resolve()
  if p in bymd:return f'href="../../{bymd[p]}"'
  if p==MD/'README.md':return 'href="../../index.html#contents"'
  raise AssertionError((f,given))
 frag=re.sub(r'href="([^"]+)"',link,frag)
 frag,k=re.subn(r'<(h[2-6])([^>]*)>底本书影</\1>',r'<\1 id="facsimile">底本书影</\1>',frag,count=1)
 if not k and '../../plates/' in frag:
  frag=frag.replace('<figure>','<figure id="facsimile">',1); k=1
 figure_button='<a href="#facsimile">看底本书影</a>' if k else ''
 last=(f'<a rel="prev" href="../../{href(i-1)}"><small>上一篇</small>{H(byid[i-1][1])}</a>' if i>1 else '<span></span>')
 nxt=(f'<a class="next" rel="next" href="../../{href(i+1)}"><small>下一篇</small>{H(byid[i+1][1])}</a>' if i<80 else '')
 b=f'''<main id="main" class="wrap reading"><div class="crumb"><a href="../../index.html#contents">全书目录</a> › {H(vol)}</div>
<article><header class="reader-head"><p class="eyebrow">{H(part)}</p><h1>{H(title)}</h1>
<div class="reader-actions"><a href="../../index.html#contents">返回目录</a>{figure_button}</div></header>
<div class="prose">{frag}</div></article><nav class="paging" aria-label="章节翻页">{last}{nxt}</nav>
<div class="back-top"><a href="#top">回到页首</a></div></main>'''
 return path,f'{title}｜连平州志（雍正本）',f'{part}《{title}》：连平州志白话译注、点校原文及对应底本书影。',b

with ThreadPoolExecutor(max_workers=5) as ex:
 for path,title,desc,frag in ex.map(convert,entries):
  page(path,title,desc,'../../',frag)
sources_url='https://commons.wikimedia.org/wiki/Category:%E9%80%A3%E5%B9%B3%E5%B7%9E%E5%BF%97'
main_source='https://commons.wikimedia.org/wiki/File:%EF%BC%88%E9%9B%8D%E6%AD%A3%EF%BC%89%E9%80%A3%E5%B9%B3%E5%B7%9E%E5%BF%97_-_%E9%9B%8D%E6%AD%A3%E5%85%AB%E5%B9%B4_%281730%29.pdf'
palace='https://commons.wikimedia.org/wiki/File:GGZBCK188_%E9%96%8B%E5%BB%BA%E7%B8%A3%E5%BF%97_%E5%A7%8B%E8%88%88%E7%B8%A3%E5%BF%97_%E9%80%A3%E5%B9%B3%E5%B7%9E%E5%BF%97.pdf'
release=(f'<p><a class="cta primary" href="{H(REPO)}/releases/latest">下载译注 PDF 和原图包</a> <a class="cta" href="{H(REPO)}/tree/main/sources">查看全部原始参考文件</a></p>' if REPO else '<p class="muted">预览版：译注合订本已另行交付。GitHub 下载入口将在公开发布时接入；原始影像仍可通过下方资料来源查看。</p>')
page('downloads/index.html','原书影像与 PDF 下载｜连平州志（雍正本）','连平州志雍正刻本 PDF、1980 年油印本、故宫珍本丛刊补叶出处与译注整理说明。','../',f'''<main id="main" class="wrap reading"><div class="crumb"><a href="../index.html">首页</a> › 原书与下载</div><header class="reader-head"><p class="eyebrow">原始参考资料</p><h1>原书与下载</h1>{release}</header>
<section class="prose"><h2>底本与对校材料</h2><div class="download-links">
<a class="card" href="{main_source}"><strong>《连平州志》雍正刻本</strong><br><small>正文所用主底本，中国国家图书馆藏影像。</small></a>
<a class="card" href="{sources_url}"><strong>1980 年油印本</strong><br><small>查看国图藏各卷扫描，协助核读淡印或异体字。</small></a>
<a class="card" href="{palace}"><strong>《故宫珍本丛刊》第188册</strong><br><small>林一柱《旧志叙》第三、第四叶的补叶来源。</small></a></div>
<h2 id="edition">整理说明</h2><p>原书由卢廷俊重修，颜希圣、何深纂修。依卷末《附刻捐梓姓氏》所记，书稿约于雍正八年（1730）定稿，至雍正十年（1732）冬刊刻告竣。卷二《山川》原刻有缺，卷七《名宦》末有断句，照录不补。</p>
<p>本译注由 AI 辅助校录、转译和整理。引用时建议回看底本书影，并按原书卷次、篇名和叶码定位。</p></section></main>''')
(OUT/'.nojekyll').write_text('')
(OUT/'robots.txt').write_text('User-agent: *\n'+('Allow: /\nSitemap: '+BASE+'sitemap.xml\n' if BASE else 'Disallow: /\n'))
if BASE:
 (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{xml(x)}</loc></url>' for x in sorted(sitemap))+'</urlset>',encoding='utf8')
else:
 (OUT/'sitemap.xml').unlink(missing_ok=True)
print(f'Built {len(entries)} chapters, {len(vols)} volume or front-matter groups, {"public meta" if BASE else "private preview meta"}.')
