from pathlib import Path, PurePosixPath
from collections import OrderedDict
from urllib.parse import quote,unquote,urljoin
from xml.sax.saxutils import escape as xml
import argparse,html,json,re,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor

S = Path(__file__).resolve().parent
ROOT = S.parent
ap=argparse.ArgumentParser(description='生成《连平州志》静态阅读页（GPT 版在站点根路径，Muse 版在 claude/ 子路径）。默认仅作本地预览。')
ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--base', help='公开阅读站的实际 HTTPS URL；不提供时为不收录的预览')
ap.add_argument('--repository', help='已确认的 GitHub 仓库 HTTPS URL；仅公开构建使用')
args=ap.parse_args()
if bool(args.base)!=bool(args.repository): ap.error('--base 和 --repository 需一起给出')
if args.base and not all(url.startswith('https://') for url in (args.base,args.repository)):ap.error('仅使用 HTTPS')
OUT=args.out.resolve()
if OUT in (ROOT,S) or ROOT.is_relative_to(OUT): raise SystemExit('不能把站点输出到源文件父目录')
OUT.mkdir(parents=True,exist_ok=True)
BASE=args.base.rstrip('/')+'/' if args.base else ''
REPO=args.repository.rstrip('/') if args.repository else ''
T='连平州志'
H=html.escape
q=lambda s:quote(str(s),safe='/._-')
sitemap=[]

EDITIONS=[
 dict(key='gpt',name='GPT',md=ROOT/'GPT/md',prefix='',expected=80,
      home_title='连平州志（雍正本）：原书影像、白话译注与 PDF 下载',
      home_desc='广东河源连平县地方志《连平州志》（雍正本）全十卷，含原书影像、白话译文、点校原文与今注。此阅读页展示 GPT 版，附原始参考资料。Muse 版见 claude/ 子路径。',
      subtitle='雍正本 · GPT 白话译注与原书影像',
      lead='从设州、筑城到山川风俗，用今天读得懂的文字读一部清代地方志。全书十卷，正文可搜索，每章配有能放大查看的原刻书影。',
      map_original='plates/issue-04/州城全图.jpg',map_caption='卷一《州城全图》 · 原刻书影',
      map_alt='清代《连平州志》所绘连平州城图，图上标有城门、街道和山水',
      cards=[(17,'连平如何设州','从设治初议和两道谕旨，读连平建州的来由。'),
             (10,'看清代州城图','把城门、街道和山水放回一张原图上看。'),
             (67,'物产与地方古迹','看旧志怎样记录田间草木、鱼虫和乡里传闻。')],
      chapter_desc='{part}《{title}》：连平州志白话译注、点校原文及对应底本书影。'),
 dict(key='Muse',name='Muse',md=ROOT/'Muse/md',prefix='claude/',expected=90,
      home_title='连平州志（雍正本）· Muse 版：校注今译与原书影像',
      home_desc='广东河源连平县地方志《连平州志》（雍正本）全十卷 Muse 版校注今译：原文点校、注释、现代汉语译文与按语对照，附图版书影。',
      subtitle='雍正本 · Muse 校注今译与原书影像',
      lead='原文、注释、译文、按语逐篇对照，译文用现代书面语。全书十卷九十篇，正文可搜索，舆图八景附原刻书影。',
      map_original='plates/图版03-州治全图右半-州城全图左半.jpg',map_caption='卷一《州城全图》（左半） · 原刻书影',
      map_alt='清代《连平州志》所绘连平州城图左半，图上标有城门、街道和山水',
      cards=[(9,'连平如何设州','读建置篇的建州公文全档：割四县四图、补粮养兵、奉旨定案。'),
             (8,'看舆图与八景','州治、州城、学宫、九连山诸图与八景图，附今地对照。'),
             (48,'物产十四类','稻种、药材、禽兽虫鱼，看旧志怎样记录山间物产。')],
      chapter_desc='{part}《{title}》：连平州志 Muse 版校注今译，原文、注释、译文与按语对照。'),
]

def load_edition(ed):
 md=ed['md']
 assert (md/'原图').is_dir(),md
 shutil.copytree(S/'assets',OUT/ed['prefix']/'assets',dirs_exist_ok=True)
 shutil.copytree(md/'原图',OUT/ed['prefix']/'plates',dirs_exist_ok=True)
 bymd={}; entries=[]
 for f in sorted((md/'章节').rglob('*.md'),key=lambda p:int(p.name.split()[0])):
  i=int(f.name.split()[0]); text=f.read_text()
  title,subtitle,body=re.match(r'^# (.+)\n\n> (.+)\n\n([\s\S]+)',text).groups()
  path=f'chapter/{i:03d}/index.html'
  row=(i,title,subtitle.partition(' · [返回')[0],f.parent.name,body,f,path)
  entries.append(row); bymd[f.resolve()]=path
 assert len(entries)==ed['expected'] and [e[0] for e in entries]==list(range(1,ed['expected']+1)),(ed['key'],len(entries))
 ed['entries']=entries; ed['bymd']=bymd; ed['byid']={r[0]:r for r in entries}
 vols=OrderedDict()
 for e in entries:vols.setdefault(e[3],[]).append(e)
 ed['vols']=vols
 return ed

def page(ed,path,title,desc,prefix,content):
 # path 为版本内相对路径；prefix 回到版本根；root_prefix 回到站点根
 full=ed['prefix']+path
 root_prefix=prefix+('../' if ed['prefix'] else '')
 other=[e for e in EDITIONS if e is not ed][0]
 other_href=root_prefix+other['prefix']+'index.html'
 public_path=full.removesuffix('index.html')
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
<nav aria-label="网站导航">{f'<a href="{H(REPO)}#选择译本">选择译本</a>' if REPO else ""}<a href="{other_href}">{other['name']} 版</a><a href="{prefix}index.html#contents">全书目录</a><a href="{prefix}downloads/index.html">原书与下载</a></nav></div></header>
{content}
<footer class="footer"><div class="wrap">清 · 卢廷俊重修《连平州志》　｜　{ed['name']} 版译注与底本书影　<a href="{prefix}downloads/index.html#edition">整理说明</a></div></footer>
</body></html>'''
 f=OUT/full;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(code,encoding='utf8')

def build_home(ed):
 other=[e for e in EDITIONS if e is not ed][0]
 other_href=('../' if ed['prefix'] else '')+other['prefix']+'index.html'
 def href(i): return ed['byid'][i][-1]
 def label(r):
  return f'<a href="{r[-1]}"><span class="idx" aria-hidden="true">{r[0]:02d}</span>{H(r[1])}</a>'
 vols_html=[]
 for j,(v,rows) in enumerate(ed['vols'].items()):
  lis=''.join(f'<li data-keys="{H(v+" "+r[2])}">{label(r)}</li>' for r in rows)
  vols_html.append(f'<section class="card volume" id="vol-{j}"><h3>{H(v)}<span class="counter">{len(rows)} 篇</span></h3><ul class="entries">{lis}</ul></section>')
 map_original=ed['map_original']
 assert (OUT/ed['prefix']/map_original).is_file(),map_original
 cards=''.join(
  f'<article class="card{" highlight" if k==0 else ""}"><h3><a href="{href(i)}">{H(t)}</a></h3><p>{H(d)}</p></article>'
  for k,(i,t,d) in enumerate(ed['cards']))
 home=f'''<main id="main">
<div class="wrap"><section class="hero">
<div><p class="eyebrow">广东河源 · 连平地方志</p><h1>连平州志</h1>
<p class="subtitle">{H(ed['subtitle'])}</p>
<p class="lead">{H(ed['lead'])}</p>
<div class="links"><a class="cta primary" href="#contents">按卷阅读</a><a class="cta" href="downloads/index.html">原书与下载</a><a class="cta" href="{other_href}">读 {other['name']} 版</a></div>
</div><figure><a href="{q(map_original)}" aria-label="查看州城全图大图"><img src="{q(map_original)}" alt="{H(ed['map_alt'])}"></a><figcaption>{H(ed['map_caption'])}</figcaption></figure>
</section>
<section class="section" aria-labelledby="start"><h2 id="start">从这三篇读起</h2>
<div class="paths">{cards}</div></section>
<section class="section" id="contents" aria-labelledby="ctitle"><div class="catalog-head">
<div><p class="eyebrow">按原书卷次编排 · {ed['name']} 版</p><h2 id="ctitle">全书目录</h2></div>
<label class="query" hidden>筛选篇名或卷次<input id="filter" type="search" placeholder="例如：建置、舆图、贡赋"></label></div>
<p id="count" class="muted" role="status" aria-live="polite">全书 {len(ed['entries'])} 个阅读单元</p><div class="volumes">{''.join(vols_html)}</div></section></div></main><script src="assets/reader.js" defer></script>'''
 page(ed,'index.html',ed['home_title'],ed['home_desc'],'',home)

def convert(ed,row):
 i,title,part,vol,raw,f,path=row
 md=ed['md']; bymd=ed['bymd']; byid=ed['byid']; total=len(ed['entries'])
 frag=subprocess.run(['pandoc','--from=markdown-raw_html-implicit_figures','--to=html5','--wrap=none'],input=raw,text=True,capture_output=True,check=True).stdout
 def img(m):
  tag=m[0]
  x=re.search(r'\bsrc="([^"]+)"',tag)
  if not x or x[1].startswith(('http:', 'https:','data:')):return tag
  abs_path=(f.parent/unquote(html.unescape(x[1]))).resolve()
  rel=abs_path.relative_to((md/'原图').resolve())
  dest='../../plates/'+q(rel.as_posix())
  assert (OUT/ed['prefix']/'plates'/rel).is_file(),abs_path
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
  if p==(md/'README.md').resolve():return 'href="../../index.html#contents"'
  raise AssertionError((f,given))
 frag=re.sub(r'href="([^"]+)"',link,frag)
 frag,k=re.subn(r'<(h[2-6])([^>]*)>底本书影</\1>',r'<\1 id="facsimile">底本书影</\1>',frag,count=1)
 if not k and '../../plates/' in frag:
  frag=frag.replace('<figure>','<figure id="facsimile">',1); k=1
 figure_button='<a href="#facsimile">看底本书影</a>' if k else ''
 last=(f'<a rel="prev" href="../../{byid[i-1][-1]}"><small>上一篇</small>{H(byid[i-1][1])}</a>' if i>1 else '<span></span>')
 nxt=(f'<a class="next" rel="next" href="../../{byid[i+1][-1]}"><small>下一篇</small>{H(byid[i+1][1])}</a>' if i<total else '')
 b=f'''<main id="main" class="wrap reading"><div class="crumb"><a href="../../index.html#contents">全书目录</a> › {H(vol)}</div>
<article><header class="reader-head"><p class="eyebrow">{H(part)}</p><h1>{H(title)}</h1>
<div class="reader-actions"><a href="../../index.html#contents">返回目录</a>{figure_button}</div></header>
<div class="prose">{frag}</div></article><nav class="paging" aria-label="章节翻页">{last}{nxt}</nav>
<div class="back-top"><a href="#top">回到页首</a></div></main>'''
 suffix='' if ed['key']=='gpt' else f' · {ed["name"]} 版'
 return path,f'{title}｜连平州志（雍正本）{suffix}',ed['chapter_desc'].format(part=part,title=title),b

sources_url='https://commons.wikimedia.org/wiki/Category:%E9%80%A3%E5%B9%B3%E5%B7%9E%E5%BF%97'
main_source='https://commons.wikimedia.org/wiki/File:%EF%BC%88%E9%9B%8D%E6%AD%A3%EF%BC%89%E9%80%A3%E5%B9%B3%E5%B7%9E%E5%BF%97_-_%E9%9B%8D%E6%AD%A3%E5%85%AB%E5%B9%B4_%281730%29.pdf'
palace='https://commons.wikimedia.org/wiki/File:GGZBCK188_%E9%96%8B%E5%BB%BA%E7%B8%A3%E5%BF%97_%E5%A7%8B%E8%88%88%E7%B8%A3%E5%BF%97_%E9%80%A3%E5%B9%B3%E5%B7%9E%E5%BF%97.pdf'

def build_downloads(ed):
 if ed['key']=='gpt':
  release=(f'<p><a class="cta primary" href="{H(REPO)}/releases/latest">下载译注 PDF 和原图包</a> <a class="cta" href="{H(REPO)}/tree/main/sources">查看全部原始参考文件</a></p>' if REPO else '<p class="muted">预览版：译注合订本已另行交付。GitHub 下载入口将在公开发布时接入；原始影像仍可通过下方资料来源查看。</p>')
  edition='''<h2 id="edition">整理说明</h2><p>原书由卢廷俊重修，颜希圣、何深纂修。依卷末《附刻捐梓姓氏》所记，书稿约于雍正八年（1730）定稿，至雍正十年（1732）冬刊刻告竣。卷二《山川》原刻有缺，卷七《名宦》末有断句，照录不补。</p>
<p>本译注由 AI 辅助校录、转译和整理。引用时建议回看底本书影，并按原书卷次、篇名和叶码定位。</p>'''
 else:
  release=(f'<p><a class="cta primary" href="{H(REPO)}/tree/main/Muse/pdf">下载 Muse 版分卷 PDF</a> <a class="cta" href="{H(REPO)}/releases/latest">合订本 PDF（Releases）</a> <a class="cta" href="{H(REPO)}/tree/main/sources">查看全部原始参考文件</a></p>' if REPO else '<p class="muted">预览版：Muse 版分卷 PDF 与合订本在仓库 Muse/pdf/ 下，合订本随 GitHub Releases 提供。原始影像仍可通过下方资料来源查看。</p>')
  edition='''<h2 id="edition">整理说明</h2><p>原书由卢廷俊重修，颜希圣、何深纂修，雍正八年（1730）刊。本版为 Muse 整理的校注今译本：原文点校、注释、现代汉语译文与按语逐篇对照，图版置于卷首，各卷卷末附影印原页。</p>
<p>主要底本为雍正刊本影印本（整本扫描 354 页），1980 年油印本卷一互校。旧叙三、四两叶在影印本中缺失，油印本同缺，林一柱序后半未补，书中已标明。疑字保留原字注存疑，漫漶以 □ 标示，误刻出校记，数字不合处标注不擅改，地名对不上今址者注“今址待考”。</p>
<p>引用时建议回看底本书影，并按原书卷次、篇名和叶码定位。</p>'''
 page(ed,'downloads/index.html','原书影像与 PDF 下载｜连平州志（雍正本）'+('' if ed['key']=='gpt' else f' · {ed["name"]} 版'),'连平州志雍正刻本 PDF、1980 年油印本、故宫珍本丛刊补叶出处与译注整理说明。','../',f'''<main id="main" class="wrap reading"><div class="crumb"><a href="../index.html">首页</a> › 原书与下载</div><header class="reader-head"><p class="eyebrow">原始参考资料</p><h1>原书与下载</h1>{release}</header>
<section class="prose"><h2>底本与对校材料</h2><div class="download-links">
<a class="card" href="{main_source}"><strong>《连平州志》雍正刻本</strong><br><small>正文所用主底本，中国国家图书馆藏影像。</small></a>
<a class="card" href="{sources_url}"><strong>1980 年油印本</strong><br><small>查看国图藏各卷扫描，协助核读淡印或异体字。</small></a>
<a class="card" href="{palace}"><strong>《故宫珍本丛刊》第188册</strong><br><small>林一柱《旧志叙》第三、第四叶的补叶来源。</small></a></div>
{edition}</section></main>''')

for ed in EDITIONS:
 load_edition(ed)
 build_home(ed)
 with ThreadPoolExecutor(max_workers=5) as ex:
  for path,title,desc,frag in ex.map(lambda row:convert(ed,row),ed['entries']):
   page(ed,path,title,desc,'../../',frag)
 build_downloads(ed)
(OUT/'.nojekyll').write_text('')
(OUT/'robots.txt').write_text('User-agent: *\n'+('Allow: /\nSitemap: '+BASE+'sitemap.xml\n' if BASE else 'Disallow: /\n'))
if BASE:
 (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{xml(x)}</loc></url>' for x in sorted(sitemap))+'</urlset>',encoding='utf8')
else:
 (OUT/'sitemap.xml').unlink(missing_ok=True)
print('Built '+' + '.join(f"{ed['name']} {len(ed['entries'])} chapters ({len(ed['vols'])} groups)" for ed in EDITIONS)+f', {"public meta" if BASE else "private preview meta"}.')
