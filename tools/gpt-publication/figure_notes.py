from pathlib import Path
import tempfile
import fitz
from rebuild import ordered_pdf, prepared_markdown, fonts, flow, candidates, normalized_font_maps, PAPER
repo=Path('lp-final-release')
folder=Path('lp-final-work/pdf')
names={int(p.name[:2]):p for p in ordered_pdf(repo)}
sources={int(p.name[:2]):p for p in (repo/'GPT/md/章节').glob('*/*.md')}
ids=(31,37,44)
meta='歷冬告竣，原書未載刊畢年干支。'
titles=[]
with tempfile.TemporaryDirectory() as t:
    t=Path(t)
    fonts(t,meta+'州城全图学宫乡饮酒礼校记'+''.join(sources[n].read_text() for n in ids))
    arc=fitz.Archive(str(t))
    with fitz.open(folder/'bound-linear.pdf') as book:
        old_toc=book.get_toc()
        p=book[1]
        hits=p.search_for('至雍正十年冬刊刻告竣。')
        if not hits: hits=p.search_for('雍正十年冬刊刻告竣。')
        assert hits, p.get_text()
        for hit in hits:
            p.add_redact_annot(hit,fill=PAPER,cross_out=False)
        p.apply_redactions(images=0,graphics=0,text=0)
        base=hits[0]
        p.insert_font(fontname='LPProof',fontfile=str(t/'body.otf'))
        p.insert_text((base.x0,base.y1-2.5),meta,fontsize=11.5,fontname='LPProof',color=(0.145,0.133,0.114))
        assert meta in p.get_text().replace(' ','')
        append=[]
        for n,key in zip(ids,('祝壽','進賢門','司正')):
            src=sources[n]
            html=prepared_markdown(src)
            with fitz.open(names[n]) as original:
                assert all(p.get_images(full=True) for p in original)
                toc=original.get_toc()
                for setting in candidates():
                    rendition=flow(html,arc,setting)
                    if len(rendition)==1: break
                    rendition.close()
                else: raise ValueError(src)
                normalized_font_maps(rendition,html)
                assert key in rendition[0].get_text(), src
                common=fitz.open()
                page=common.new_page(width=432,height=648)
                page.draw_rect(page.rect,fill=PAPER,color=None)
                page.show_pdf_page(page.rect,rendition,0)
                book.insert_pdf(common)
                title=src.read_text().splitlines()[0][2:]+'校记'
                append.append([2,title,len(book)])
                original.insert_pdf(common)
                original.set_toc(toc+[[min(toc[-1][0]+1,2) if toc else 1,title,len(original)]])
                target=folder/'figure-chapters'/names[n].parent.name/names[n].name
                target.parent.mkdir(parents=True,exist_ok=True)
                original.save(target,garbage=3,deflate=True)
                with fitz.open(names[n]) as prior, fitz.open(target) as current:
                    assert len(current)==len(prior)+1 and all(prior[i].get_pixmap().samples==current[i].get_pixmap().samples for i in range(len(prior)))
                common.close();rendition.close()
        book.set_toc(old_toc+[[1,'图题校记',append[0][2]]]+append)
        book.save('lp-release-assets/lianping-zhou-zhi-annotated.pdf',garbage=3,deflate=True)
