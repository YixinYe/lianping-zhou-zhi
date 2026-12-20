#!/usr/bin/env python3
"""Build Muse edition PDFs from Markdown: 10 volume PDFs + bound volume."""
import pathlib, re, sys
import markdown
from weasyprint import HTML
import fitz

ROOT = pathlib.Path.cwd()
MD = ROOT / "Muse" / "md"
OUT = ROOT / "Muse" / "pdf" / "章节"
ASSETS = pathlib.Path(sys.argv[1])
ASSETS.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

CSS = """
@page { size: A4; margin: 2.2cm 2cm 2.4cm 2cm;
  @bottom-center { content: counter(page); font-size: 9pt; color: #666; } }
body { font-family: "Noto Serif CJK SC", serif; font-size: 10.5pt; line-height: 1.75; color: #1a1a1a; }
h1 { font-size: 17pt; text-align: center; margin: 0.6em 0 0.8em; }
h2 { font-size: 13.5pt; margin: 1.2em 0 0.5em; border-bottom: 1px solid #bbb; padding-bottom: 0.2em; }
h3 { font-size: 11.5pt; margin: 1em 0 0.4em; }
p { margin: 0.45em 0; text-align: justify; }
blockquote { color: #555; border-left: 3px solid #ccc; margin: 0.6em 0; padding-left: 0.8em; }
table { border-collapse: collapse; font-size: 9.5pt; margin: 0.6em 0; }
th, td { border: 1px solid #bbb; padding: 0.25em 0.5em; }
img { max-width: 100%; }
a { color: #1a1a1a; text-decoration: none; }
.chapter { page-break-before: always; }
.chapter:first-child { page-break-before: avoid; }
"""

VOLUMES = [
    ("卷一", "卷一-目录凡例旧叙星野舆图建置.pdf", "目录 · 凡例 · 旧叙 · 撰修姓氏 · 星野 · 舆图 · 建置"),
    ("卷二", "卷二-疆域山川风俗.pdf", "疆域 · 山川 · 风俗"),
    ("卷三", "卷三-城池公署.pdf", "城池 · 公署"),
    ("卷四", "卷四-学宫.pdf", "学宫"),
    ("卷五", "卷五-祀典贡赋.pdf", "祀典 · 贡赋"),
    ("卷六", "卷六-兵防津梁秩官选举.pdf", "兵防 · 津梁 · 秩官 · 选举"),
    ("卷七", "卷七-名宦乡贤节孝人物列女.pdf", "名宦 · 乡贤 · 节孝 · 人物 · 列女"),
    ("卷八", "卷八-物产古迹寺观祥异.pdf", "物产 · 古迹 · 寺观 · 祥异"),
    ("卷九", "卷九-艺文上.pdf", "艺文上"),
    ("卷十", "卷十-诗类附列捐梓姓氏.pdf", "诗类 · 附列捐梓姓氏"),
]

def render(parts, base_url, out_path):
    body = "\n".join(f'<div class="chapter">{p}</div>' for p in parts)
    html = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    HTML(string=html, base_url=str(base_url)).write_pdf(str(out_path))
    with fitz.open(out_path) as doc:
        return doc.page_count

def md_html(text):
    return markdown.markdown(text, extensions=["tables", "sane_lists"])

rows = []
total_chapters = 0
for vol, fname, topics in VOLUMES:
    files = sorted((MD / "章节" / vol).glob("*.md"))
    assert files, vol
    total_chapters += len(files)
    parts = [md_html(f.read_text(encoding="utf-8")) for f in files]
    pages = render(parts, MD / "章节" / vol, OUT / fname)
    rows.append((vol, topics, fname, pages))
    print(vol, len(files), "chapters", pages, "pages")
assert total_chapters == 90, total_chapters

bound_text = (MD / "连平州志译注-合订本.md").read_text(encoding="utf-8")
bound_pages = render([md_html(bound_text)], MD, ASSETS / "lianping-zhou-zhi-claude-edition-v1.1.0.pdf")
print("bound", bound_pages, "pages")

readme = ["# Muse 版 · PDF 分章目录", "",
          "分卷 PDF 与 Markdown 章节对应，由 Markdown 生成（v1.1.0 起；v1.0 为 HTML 排版，含图版与影印原页对照）。", "",
          "| 卷次 | 篇目 | 文件 | 页数 |", "| --- | --- | --- | --- |"]
for vol, topics, fname, pages in rows:
    readme.append(f"| {vol} | {topics} | [{fname}](章节/{fname}) | {pages} |")
readme += ["", f"合订本（全十卷 {bound_pages} 页）随 GitHub Releases 提供，见 [合订本说明](合订本/README.md)。", ""]
(ROOT / "Muse" / "pdf" / "README.md").write_text("\n".join(readme), encoding="utf-8")
print("done")
