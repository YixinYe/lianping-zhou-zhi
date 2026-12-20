#!/usr/bin/env python3
"""Reflow corrected GPT chapter prose on the old book's plates, retaining facsimile art.

Usage: rebuild.py chapters --repo REPO --edits DIR [DIR...] --out DIR
       rebuild.py bound --repo REPO --original OLD_RELEASE.pdf --patch DIR --out NEW.pdf
Dependencies: Python 3.10+, PyMuPDF, fontTools, Pandoc, fonts-noto-cjk.
"""
import argparse
import io
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

import fitz
from fontTools.ttLib import TTCollection
from fontTools import subset

PAPER = (0.992, 0.982, 0.952)
AREA = fitz.Rect(47, 64, 385.6, 603)
FONTDIR = Path("/usr/share/fonts/opentype/noto")
FIRST_TITLE = re.compile(r'^\s*<h1[^>]*>.*?</h1>', re.S)
Y_BODY_CLEAR = 606


def ordered_pdf(repo):
    return sorted((repo / "GPT/pdf/章节").glob("*/*.pdf"), key=lambda p: p.name)


def fonts(directory, text):
    for name, source in [
        ("body", "NotoSerifCJK-Regular.ttc"),
        ("bold", "NotoSansCJK-Bold.ttc"),
    ]:
        with TTCollection(FONTDIR / source, lazy=True) as collection:
            face = next(f for f in collection.fonts if any(
                r.nameID == 1 and "CJK SC" in r.toUnicode()
                for r in f["name"].names))
            picker = subset.Subsetter()
            picker.populate(text=text + "•·→ –—ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789（）《》「」『』［］〔〕“”‘’/.:,;?!* ")
            picker.subset(face)
            face.save(directory / f"{name}.otf")


def prepared_markdown(markdown):
    lines = markdown.read_text(encoding="utf-8").splitlines()
    # The separate image section remains in the PDF as its original printed plates.
    for i, line in enumerate(lines):
        if re.match(r'^#{1,6}\s+(?:底本书影|原书影像|底本原图)\s*$', line.strip()):
            lines = lines[:i]
            break
    lines = [line for line in lines if not re.match(r'^\s*!\[', line)]
    lines = [re.sub(r'\s*·\s*\[返回 Markdown 目录\]\([^)]+\)', "", line)
             for line in lines]
    block = "\n".join(lines) + "\n"
    result = subprocess.run(
        ["pandoc", "--from=gfm-raw_html", "--to=html5", "--wrap=none"],
        input=block, text=True, encoding="utf-8", capture_output=True, check=True).stdout
    return re.sub(r'<p>(<strong>[^<]+</strong>)</p>', r'<p class="label">\1</p>', result)


def story_css(size, leading, before, before_h):
    return f"""
@font-face {{font-family:LP;src:url(body.otf)}}
@font-face {{font-family:LP-Bold;src:url(bold.otf)}}
body {{margin:0;font-family:LP;font-size:{size:.2f}pt;line-height:{leading:.3f};color:#25221d}}
h1,h2,h3,h4,strong,b,th {{font-family:LP-Bold;font-weight:normal}}
h1 {{font-size:24pt;line-height:1.28;margin:0 0 9pt;color:#3a2b24}}
h2 {{font-size:13.8pt;line-height:1.30;color:#69352a;margin:{before_h:.2f}pt 0 4pt}}
h3,h4 {{font-size:11.6pt;line-height:1.35;color:#69352a;margin:{before_h-1:.2f}pt 0 4pt}}
p {{margin:0 0 {before:.2f}pt}}
h1,h2,h3,h4,p.label {{page-break-after:avoid}}
blockquote {{font-size:9.7pt;line-height:1.42;color:#635a4b;margin:1pt 0 {before:.2f}pt 0}}
blockquote p {{margin:0}}
li {{margin:0 0 3pt}}
ul,ol {{padding-left:17pt;margin:2pt 0 {before:.2f}pt}}
em {{font-style:normal;color:#635a4b}}
table {{border-collapse:collapse;margin:4pt 0 7pt;font-size:9.3pt;line-height:1.3}}
td,th {{border:.4pt solid #b8a894;padding:3.5pt;vertical-align:top}}
th {{background-color:#f3e9d4}}
hr {{border:0;border-top:.5pt solid #b8a894;margin:6pt 0}}
a {{color:#69352a;text-decoration:none}}
"""


def flow(body, archive, knobs):
    story = fitz.Story(body, user_css=story_css(*knobs), archive=archive)
    target = io.BytesIO()
    writer = fitz.DocumentWriter(target)
    more = 1
    count = 0
    while more:
        device = writer.begin_page(fitz.Rect(0, 0, 432, 648))
        more, filled = story.place(AREA)
        story.draw(device)
        writer.end_page()
        count += 1
        if count > 100:
            raise RuntimeError("layout did not terminate")
    writer.close()
    return fitz.open(stream=target.getvalue(), filetype="pdf")


def normalized_font_maps(pdf, body):
    """Remove CJK compatibility aliases in MuPDF's generated ToUnicode tables only."""
    seen = set()
    for pg in pdf:
        for oid, *_ in pg.get_fonts(full=True):
            kind, ref = pdf.xref_get_key(oid, "ToUnicode")
            if kind != "xref":
                continue
            xref = int(ref.split()[0])
            if xref in seen:
                continue
            seen.add(xref)
            original = pdf.xref_stream(xref).decode("ascii")
            inside = False
            out = []
            for line in original.splitlines(keepends=True):
                if "beginbfchar" in line:
                    inside = True
                elif "endbfchar" in line:
                    inside = False
                if inside:
                    m = re.fullmatch(r"(<[0-9a-fA-F]+>\s+)<([0-9a-fA-F]+)>(\s*)", line)
                    if m and len(m[2]) in (4, 8):
                        chars = bytes.fromhex(m[2]).decode("utf-16-be", errors="surrogatepass")
                        if any((0xf900 <= ord(ch) <= 0xfaff or 0x2f800 <= ord(ch) <= 0x2fa1f) and ch not in body for ch in chars):
                            chars = "".join(unicodedata.normalize("NFKC", ch)
                                            if (0xf900 <= ord(ch) <= 0xfaff or 0x2f800 <= ord(ch) <= 0x2fa1f)
                                            and ch not in body else ch for ch in chars)
                            line = f"{m[1]}<{chars.encode('utf-16-be', errors='surrogatepass').hex()}>{m[3]}"
                out.append(line)
            updated = "".join(out)
            if updated != original:
                pdf.update_stream(xref, updated.encode("ascii"), compress=True)


def candidates():
    yield (11.6, 1.59, 7.2, 9.5)
    for gap in [8.6, 6.2, 9.6, 5.2, 10.6, 4.5, 11.6, 3.6]:
        yield (11.6, 1.59, gap, 9.5)
    for size, leading in [(11.6, 1.54), (11.4, 1.55), (11.2, 1.55), (11, 1.52),
                          (10.8, 1.50), (10.6, 1.46), (11.7, 1.66), (11.9, 1.69),
                          (12.2, 1.72), (12.6, 1.8), (13.0, 1.85)]:
        for gap in [7.2, 8.5, 5.6]:
            yield (size, leading, gap, 9.5)


def rebuild_chapter(original, markdown, archive, output):
    old = fitz.open(original)
    prose = [p.number for p in old if not p.get_images(full=True)]
    if not prose:
        raise RuntimeError(f"no text pages in illustrated-only original: {original.name}")
    if len(prose) != prose[-1] - prose[0] + 1:
        raise RuntimeError(f"mixed art and prose need manual layout: {original.name}")
    art = set(range(len(old))) - set(prose)
    source = prepared_markdown(markdown)
    if prose[0]:  # map title already appears prominently on retained opening plate
        source = FIRST_TITLE.sub("", source, count=1)
    selected = None
    counts = []
    for knobs in candidates():
        pages = flow(source, archive, knobs)
        counts.append(len(pages))
        if len(pages) == len(prose):
            selected = pages
            break
        pages.close()
    if selected is None:
        raise RuntimeError(f"{original.name}: original text-page count {len(prose)}; renderer yielded {sorted(set(counts))}")
    normalized_font_maps(selected, source)
    for src, dest in enumerate(prose):
        p = old[dest]
        # This box excludes the old running header, global page number, and links.
        p.add_redact_annot(fitz.Rect(34, 49, 398, Y_BODY_CLEAR), fill=PAPER, cross_out=False)
        p.apply_redactions(images=0, graphics=0, text=0)
        p.show_pdf_page(p.rect, selected, src)
        text = p.get_text(clip=fitz.Rect(43, 51, 388, Y_BODY_CLEAR))
        if not text.strip() or "\ufffd" in text:
            raise RuntimeError(f"no searchable CJK text in {original.name}, chapter page {dest + 1}")
    output.parent.mkdir(parents=True, exist_ok=True)
    old.save(output, garbage=3, deflate=True)
    old.close()
    selected.close()
    with fitz.open(original) as prior, fitz.open(output) as rebuilt:
        assert len(prior) == len(rebuilt)
        assert prior.get_toc() == rebuilt.get_toc()
        for idx in art:
            assert prior[idx].get_pixmap().samples == rebuilt[idx].get_pixmap().samples
    print(f"{output.name}: {len(prose)} searchable text pages; {len(art)} original facsimile plates unchanged; typesize {knobs[0]:.1f}pt", flush=True)


def build_chapters(args):
    originals = ordered_pdf(args.repo)
    old = {p.stem: p for p in originals}
    by_index = {int(p.name[:2]): p for p in originals}
    work = {}
    for folder in args.edits:
        for edited in sorted(folder.glob("*.md")):
            original = old.get(edited.stem)
            if not original:
                alias = re.fullmatch(r"chapter-(\d+)", edited.stem)
                if alias:
                    original = by_index.get(int(alias[1]))
            if original:
                if original in work and work[original].read_bytes() != edited.read_bytes():
                    raise RuntimeError(f"competing corrections for {original.name}: {work[original]} and {edited}")
                work[original] = edited
    if not work:
        raise RuntimeError("no edits matched an original chapter")
    charset = "".join(sorted(set("".join(p.read_text(encoding="utf-8") for p in work.values()))))
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        fonts(directory, charset)
        archive = fitz.Archive(str(directory))
        errors = []
        for original, edited in sorted(work.items(), key=lambda pair: pair[0].name):
            try:
                rebuild_chapter(original, edited, archive,
                                args.out / original.parent.name / original.name)
            except Exception as exc:
                errors.append(f"{original.name}: {exc}")
        if errors:
            raise RuntimeError("PDF rebuild failed:\n" + "\n".join(errors))


def build_bound(args):
    """Replace only changed prose pages, preserving cover, front TOC, outline and plate links."""
    bases = ordered_pdf(args.repo)
    if len(bases) != 80:
        raise RuntimeError(f"expected 80 original GPT chapters, found {len(bases)}")
    old = fitz.open(args.original)
    toc = old.get_toc()
    if not toc:
        raise RuntimeError("release PDF must have its original outline")
    cursor = None
    patched = 0
    for base in bases:
        orig = fitz.open(base)
        if cursor is None:
            title = orig.get_toc()[0][1]
            matches = [destination - 1 for _, heading, destination in toc if heading == title]
            if len(matches) != 1:
                raise RuntimeError(f"could not locate first chapter in original bound outline: {matches}")
            cursor = matches[0]
        patch_path = args.patch / base.parent.name / base.name
        if patch_path.is_file():
            patch = fitz.open(patch_path)
            assert len(orig) == len(patch)
            for local_page in orig:
                if local_page.get_images(full=True):
                    continue  # keep original release artwork bytes and links
                artwork = patch[local_page.number]
                target = old[cursor + local_page.number]
                # Match physical book range as well as chapter anchors, guarding against a newer/older base PDF.
                t0 = ' '.join(target.get_text(clip=fitz.Rect(31, 606, 394, 641)).split())
                t1 = ' '.join(local_page.get_text(clip=fitz.Rect(31, 606, 394, 641)).split())
                if t0 != t1:
                    raise RuntimeError(f"release chapter mismatch at bound {target.number + 1}: {t0!r} != {t1!r}")
                target.add_redact_annot(fitz.Rect(34, 49, 398, Y_BODY_CLEAR), fill=PAPER, cross_out=False)
                target.apply_redactions(images=0, graphics=0, text=0)
                clip = fitz.Rect(34, 49, 398, Y_BODY_CLEAR)
                target.show_pdf_page(clip, patch, local_page.number, clip=clip)
                patched += 1
            patch.close()
        cursor += len(orig)
        orig.close()
    if cursor != len(old):
        raise RuntimeError(f"chapter pages end at {cursor}, original book has {len(old)} pages")
    if not patched:
        raise RuntimeError("nothing to patch")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    old.save(args.out, garbage=3, deflate=True)
    old.close()
    with fitz.open(args.original) as prior, fitz.open(args.out) as rebuilt:
        assert len(prior) == len(rebuilt) and prior.get_toc() == rebuilt.get_toc()
    print(f"{args.out}: {patched} renewed prose pages; original pagination, outline, binding and illustrations unchanged.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(required=True)
    chapter = sub.add_parser("chapters")
    chapter.add_argument("--repo", type=Path, required=True)
    chapter.add_argument("--edits", nargs="+", type=Path, required=True)
    chapter.add_argument("--out", type=Path, required=True)
    chapter.set_defaults(run=build_chapters)
    bound = sub.add_parser("bound")
    bound.add_argument("--repo", type=Path, required=True)
    bound.add_argument("--original", type=Path, required=True)
    bound.add_argument("--patch", type=Path, required=True)
    bound.add_argument("--out", type=Path, required=True)
    bound.set_defaults(run=build_bound)
    args = cli.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
