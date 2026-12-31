"""Build navigation icons from positioned PDF glyphs. Never execute TeX."""
from collections import defaultdict
import re

SPECIAL = {'bar':'¯','top':'⊤','prime':'′','otimes':'⊗','cdot':'·','infty':'∞',
           'partial':'∂','nabla':'∇','lceil':'⌈','rceil':'⌉','|':'∥',
           'sum':'∑','prod':'∏','Delta':'Δ'}
FONT = {'mathbb':'MSBM','mathcal':'LMMathSymbols','mathsf':'LMSans',
        'mathfrak':'EUFM','mathbf':'Bold','mathrm':'LMRoman'}


def notation(tex, greek):
    """Flatten simple math alphabets, scripts and accents in PDF paint order.

    Never treat a mnemonic word, an unknown macro or a placeholder as a
    literal sequence. A mismatch keeps the exact searchable source key.
    """
    tok=re.findall(r'\\(?:[a-zA-Z]+|.)|[^\s]',tex)
    pos=0
    def atom(font='',level=0,depth=0):
        nonlocal pos
        if depth>18 or pos>=len(tok):raise ValueError
        t=tok[pos];pos+=1
        if t=='{':
            chars=[]
            while pos<len(tok) and tok[pos]!='}':
                chars+=term(font,level,depth+1)
            if pos>=len(tok):raise ValueError
            pos+=1
            return chars
        if t.startswith('\\'):
            name=t[1:]
            if name in FONT:return atom(FONT[name],level,depth+1)
            if name in SPECIAL:return [(SPECIAL[name],font,level)]
            if name in greek:return [(greek[name],font,level)]
            if name and name[0].isupper() and name.lower() in greek:
                return [(greek[name.lower()].upper(),font,level)]
            raise ValueError
        if t in '^_{}':raise ValueError
        return [('′' if t=="'" else t,font or ('LMMathItalic' if t.isascii() and t.isalpha() else ''),level)]
    def term(font,level,depth):
        nonlocal pos
        base=atom(font,level,depth)
        scripts={}
        while pos<len(tok) and tok[pos] in ('_','^'):
            key=tok[pos];pos+=1
            if key in scripts:raise ValueError
            scripts[key]=atom('',level+(-1 if key=='_' else 1),depth+1)
        return base+scripts.get('^',[])+scripts.get('_',[])
    if len(tex)>120 or re.search(r'(?<![\\a-zA-Z])[a-z]{3,}',tex):return []
    out=[]
    try:
        while pos<len(tok):out+=term('',0,0)
    except ValueError:
        return []
    return out


def text(c):
    s=c['text']
    if 'MathExtension' in c['fontname']:return {'X':'∑','Y':'∏','P':'∑','Q':'∏'}.get(s,s)
    return {'∆':'Δ','Ω':'Ω','µ':'μ'}.get(s,s)


def locate(name, hint, chunks, chars, greek):
    match=notation(name,greek) if not hint else [(c,'',0) for c in hint]
    if not match or len(match)>120:return None
    for a,b in chunks:
        for i in range(a,b-len(match)+1):
            if (chars[i]['text'] if hint else text(chars[i]))!=match[0][0]:continue
            seq=chars[i:i+len(match)]
            first=seq[0]
            for c,(s,font,level) in zip(seq,match):
                if (c['text'] if hint else text(c))!=s or font not in c['fontname']:break
                if c['p']!=first['p'] or abs(c['top']-first['top'])>1.7*first['height']:break
                if not hint and level and (c['matrix'][5]-first['matrix'][5])*level<=0:break
            else:
                return range(i,i+len(match))
    return None


def supplement(rows, pages, chars, slices, cache, runs, hints, greek):
    # An icon is owned by a declaration, not by a global first occurrence.
    # Never reuse an icon from a different binding for an overloaded key.
    owners=defaultdict(list)
    for k,r in rows.items():
        for s in r['marks']:owners[s].append(k)
    if not set(hints)<=owners.keys():raise ValueError('Glyph hint for unknown symbol')
    paths={}
    for xml in pages.values():
        paths.update(re.findall(r'<symbol [^>]*id="([^"]+)">\s*<path [^>]* d="([^"]*)"',xml))
    defs=[]
    for s,ids in owners.items():
        if len(ids)==1 and s in runs and s not in hints:continue
        runs.pop(s,None)
        for owner in ids:
            r=rows[owner]
            indices=locate(s,hints.get(s),slices[owner],chars,greek)
            if not indices:
                if s in hints:raise ValueError('Unmatched reviewed glyph hint '+s)
                continue
            glyphs=[];xs=[];ys=[]
            for i in indices:
                c=chars[i];_,gid=cache[i]
                path=paths.get(gid,'')
                if not path or not re.fullmatch(r'[-.0-9 MLZC]+',path):break
                coords=list(map(float,re.findall(r'-?[\d.]+',path)))
                x=c['matrix'][4]*595.276/596
                y=(841.89-c['matrix'][5])*595.276/596
                xs.extend(x+t for t in coords[::2]);ys.extend(y+t for t in coords[1::2])
                glyphs.append(f'<use href="#{gid}" x="{x:.4f}" y="{y:.4f}"/>')
            else:
                if not ys or max(ys)==min(ys):continue
                factor=min(1.,10.8/(max(ys)-min(ys)))
                gid='nav-art-'+str(len(defs))
                transform=f'translate(0 -3) scale({factor}) translate({-min(xs)} {-(max(ys)+min(ys))/2})'
                defs.append(f'<g id="{gid}" transform="{transform}">{"".join(glyphs)}</g>')
                art=[round((max(xs)-min(xs))*factor+3,3),gid]
                if len(ids)>1:r.setdefault('outlines',{})[s]=art
                else:runs[s]=art
    if defs:pages[max(pages)]+='<defs>'+''.join(defs)+'</defs>'
