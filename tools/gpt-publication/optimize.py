import sys,hashlib
from pathlib import Path
import fitz
src,dst=map(Path,sys.argv[1:3])
with fitz.open(src) as doc:
 cache={}; replaced=0
 for x in range(1,doc.xref_length()):
    if doc.xref_get_key(x,'Type')!=('name','/FontDescriptor'): continue
    for key in ('FontFile','FontFile2','FontFile3'):
        kind,ref=doc.xref_get_key(x,key)
        if kind!='xref': continue
        stream=int(ref.split()[0]); raw=doc.xref_stream_raw(stream)
        sig=(key,len(raw),hashlib.sha256(raw).digest(),
             tuple(doc.xref_get_key(stream,k) for k in ('Subtype','Filter','DecodeParms','Length1','Length2','Length3')))
        old=cache.setdefault(sig,stream)
        if old!=stream and doc.xref_stream_raw(old)==raw:
            doc.xref_set_key(x,key,f'{old} 0 R')
            replaced+=1
 doc.save(dst,garbage=3,deflate=True)
 print(replaced,'duplicate font streams removed:',src.stat().st_size,'to',dst.stat().st_size)
