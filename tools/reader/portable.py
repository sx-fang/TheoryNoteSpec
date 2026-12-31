"""Build an offline reader from an audited note and its original PDF."""
import argparse
from collections import defaultdict
import base64
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys
import os
import time
import tempfile
from hashlib import sha256

import pdfplumber
from pypdf import PdfReader
from pypdf.errors import PyPdfError

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE))
from check_note import audit_note, clean
from note_manifest import load_json
from review_data import load_review, apply_review, validate_graph, hashes
from outlines import supplement, locate as locate_notation
from components import read_components, assemble


MIB=1024*1024

class CapacityError(RuntimeError):
    """Estimates or elapsed time exceed the configured budget."""

def available_memory():
    try:
        if sys.platform=='win32':
            import ctypes
            # MEMORYSTATUSEX: two DWORDs followed by eight-byte fields.
            buf=ctypes.create_string_buffer(64)
            ctypes.c_uint32.from_buffer(buf).value=64
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(buf)):
                return ctypes.c_uint64.from_buffer(buf,16).value
        elif Path('/proc/meminfo').is_file():
            mem=int(re.search(r'MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text())[1])*1024
            cg=Path('/sys/fs/cgroup')
            if (cg/'memory.max').exists() and (cg/'memory.max').read_text().strip().isdigit():
                mem=min(mem,int((cg/'memory.max').read_text())-int((cg/'memory.current').read_text()))
            return max(0,mem)
    except (OSError,AttributeError,ValueError,IndexError):
        pass
    return None

class Budget:
    def __init__(self,memory_mib=None,seconds=90,max_nodes=600,max_links=3200,max_work=32_000_000):
        self.start=time.monotonic()
        self.seconds=seconds
        available=available_memory()
        self.memory=min((memory_mib or 1024)*MIB,available//3 if available is not None else 512*MIB)
        self.limits=(max_nodes,max_links,max_work)
        self.nodes=self.links=self.glyphs=self.size=self.work=0
        self.estimated=0
    def check(self,stage):
        elapsed=time.monotonic()-self.start
        self.work=self.nodes*self.nodes*max(1,self.links)
        # Admission estimates include both SVG trees and the routing cache.
        # They are guardrails, not a measurement of the browser's RSS.
        self.estimated=(40*MIB+8*self.size+9500*self.glyphs+98304*self.nodes+
                        49152*self.links+640*self.nodes*self.nodes)
        limits=[('nodes',self.nodes,self.limits[0]),('links',self.links,self.limits[1]),
                ('routing work',self.work,self.limits[2]),('estimated bytes',self.estimated,self.memory),
                ('elapsed seconds',elapsed,self.seconds)]
        for key,value,limit in limits:
            if value>limit:
                raise CapacityError(f'{stage}: {key} {value:g} > {limit:g} '
                                    f'({self.nodes} nodes, {self.links} links)')
    def graph(self,nodes,links):
        self.nodes,self.links=nodes,links
        self.check('Dependency graph')
    def remaining(self):
        self.check('Vector rendering')
        return max(.01,self.seconds-(time.monotonic()-self.start))
    def metadata(self):
        return dict(nodes=self.nodes,links=self.links,bytes=self.estimated,
                    glyphs=self.glyphs,work=self.work,limits=self.limits)

def commit_output(output, content, budget):
    # A failed build must never replace a previously usable reader.
    budget.check('Export')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent,suffix='.tmp',delete=False) as f:
        temp=Path(f.name)
    try:
        temp.write_bytes(content.encode('utf-8'))
        budget.check('Export')
        os.replace(temp,output)
    finally:
        temp.unlink(missing_ok=True)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def script_data(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')

def artwork(pdf, page, budget):
    args=['pdftocairo','-svg','-f',str(page),'-l',str(page),str(pdf),'-']
    # A small compressed PDF can expand into a very large SVG. Budget the
    # rendered bytes before loading them into the Python heap.
    with tempfile.TemporaryFile() as stream:
        subprocess.run(args,stdout=stream,timeout=budget.remaining(),check=True)
        budget.size+=stream.seek(0,os.SEEK_END)
        budget.check('Page '+str(page))
        stream.seek(0)
        xml=stream.read().decode()
    require('viewBox="0 0 595.276 841.89"' in xml and not re.search(r'<(?:script|image|foreignObject)\b',xml), 'Expected vector A4 pages')
    body=xml[xml.index('>',xml.index('<svg'))+1:xml.rindex('</svg>')]
    for color,var in [('0%,0%,0%','ink'),('100%,100%,100%','paper'),
                      ('2.557373%,37.60376%,56.09436%','link'),
                      ('41.175842%,47.840881%,53.72467%','rule')]:
        rgb='rgb('+color+')'
        body=body.replace(rgb,'var(--pdf-'+var+', '+rgb+')')
    body=re.sub(r'(id="|xlink:href="#|url\(#)',lambda m:m[0]+f'page{page}-',body)
    return f'<g id="sheet{page}">{body}</g>'

def anchor(label):
    match=re.fullmatch(r'[AD](\d+)(?:\(([a-z])\))?',label)
    require(match, 'Unsupported entry label '+label)
    n,part=match.groups()
    return f'condition.{n}.{ord(part)-96}' if part else 'logicentry.'+n

def before_proofs(body,heading,y):
    matches=[i for i,c in enumerate(body) if abs(c['top']-y)<28
             and ''.join(t['text'] for t in body[i:i+len(heading)])==heading]
    require(len(matches)==1,'Proof anchor and printed heading disagree')
    stop=matches[0]
    before=body[:stop]
    require(all(c['bottom']<=body[stop]['top']+0.1 for c in before),
            'Ambiguous statement/proof boundary')
    return before


def part_slices(slices, blocks, chars, anchors):
    for k, ids in blocks.items():
        if ids==[k]:
            continue
        (a,b),=slices.pop(k)
        cuts=[]
        for key in ids:
            label='('+key.rsplit(':',1)[1]+')'
            candidates=[]
            for i in range(a,b-len(label)+1):
                c=chars[i]
                if c['text']!='(' or ''.join(t['text'] for t in chars[i:i+len(label)])!=label:
                    continue
                if any(abs(x-c['x0'])<.5 and -2<c['top']-y<c['height']*1.3
                       for x,y in anchors[c['p']]):
                    candidates.append(i)
            require(len(candidates)==1,'Unverified formula label '+key)
            cuts.append(candidates[0])
        require(a<cuts[0] and cuts==sorted(set(cuts)), 'Unverified part order '+k)
        for key,i,j in zip(ids,cuts,cuts[1:]+[b],strict=True):
            # Keep the original common prefix. An inline first part can
            # share a line with it, so it must stay in one PDF window.
            inline=(i==cuts[0] and chars[i-1]['p']==chars[i]['p'] and
                    chars[i-1]['bottom']>chars[i]['top'])
            slices[key]=[(a,j)] if inline else [(a,cuts[0]),(i,j)]


def extract(src, manifest, pdf, budget, review=None, manifest_path=None):
    tex=src.read_text(encoding='utf-8-sig')
    note=(audit_note(tex,manifest) if review is None else
          load_review(review,src,manifest_path,pdf,manifest))
    budget.check('Source audit')
    text=clean(tex).split(r'\Proofs',1)[0]
    title=re.search(r'\\title\s*\{([^{}]+)\}',text)
    require(title,'Expected a plain-text title')
    results=re.findall(r'\\begin\s*\{(\w+)\}\s*\{([^{}]+)\}\s*\{([^{}]+)\}',text)
    roots=list(dict.fromkeys(k.split(':')[0] for k in note.clauses))
    results=[(t,h,k) for t,h,k in results if k in roots]
    require([k for _,_,k in results]==roots,'Result title/key mismatch')
    groups={g['key']:g['members'] for g in manifest['groups'] if len(g['members'])>1}
    entries=manifest['entries']
    require(not (set(entries)|set(groups))&set(note.clauses),'Duplicate keys')
    spec={}
    # The manifest defines declaration order. A reviewer's label dictionary
    # can be serialized with sorted keys, including definitions inside groups.
    before={members[0]:g for g,members in groups.items()}
    order=[]
    for k in entries:
        if k in before:order.append(before[k])
        order.append(k)
    for k in order:
        require(k in note.labels,'Missing declaration label '+k)
        label,h=note.labels[k]
        role=note.entries.get(k,'Group')
        spec[k]=dict(id=label,title=h if '(' not in label and h else ('For' if role=='ForLet' else role),
                     role=role,needs=groups[k] if k in groups else entries[k]['needs'])
    for i,(kind,h,key) in enumerate(results,1):
        for k,row in note.clauses.items():
            root,_,part=k.partition(':')
            if root!=key:continue
            label=kind.capitalize()+' '+str(i)+(f' ({part})' if part else '')
            spec[k]=dict(id=label,title=h,role='Clause',refs=row['references'],
                         shared=note.shared.get(root,[]),needs=[],premises=row['premises'])
    require(len(spec)==len(entries)+len(groups)+len(note.clauses),'Incomplete declaration coverage')
    reader=PdfReader(pdf)
    dest={key:(reader.get_destination_page_number(d)+1,841.89-float(d.top))
          for key,d in reader.named_destinations.items() if d.top is not None}
    required={anchor(row['id']):k for k,row in spec.items() if row['role']!='Clause'}
    required.update({'result.'+str(i):k for i,(_,_,k) in enumerate(results,1)})
    require(set(required)<=dest.keys(), 'Missing PDF anchors: '+str(set(required)-dest.keys()))
    require(set(required)=={k for k in dest if k.startswith(('result.','condition.','logicentry.'))},
            'Stale PDF or incompatible class: entry/result anchor set differs')
    last=max(dest[k] for k in required)
    sections=sorted((pos,k) for k,pos in dest.items() if re.fullmatch(r'section\.\d+',k) and pos>last)
    require(sections,'Cannot confirm the start of proofs')
    proof,section=sections[0]
    heading=section.split('.')[1]+'Proofs'
    require(last<proof and proof[0]<=len(reader.pages),'Invalid proof boundary')
    last_page=max(last[0],proof[0]-1)
    anchors=defaultdict(list)
    for key,d in reader.named_destinations.items():
        if key.startswith('section*.') and d.left is not None and key in dest:
            p,y=dest[key]
            anchors[p].append((float(d.left),y))
    chars=[]; breaks=[]; lookup=defaultdict(list)
    with pdfplumber.open(pdf) as book:
        for no,pg in enumerate(book.pages[:proof[0]],1):
            require(abs(pg.width-595.276)<.01 and abs(pg.height-841.89)<.01, 'A4 page expected')
            body=[c for c in pg.chars if 47<=c['top']<813]
            if no==proof[0]:
                body=before_proofs(body,heading,proof[1])
                if body:last_page=no
            for c in body:
                if 54<c['x0']<60:lookup[no].append(len(chars))
                chars.append(dict(c,p=no))
            budget.glyphs=len(chars)
            budget.check('Extract page '+str(no))
            pg.close()
    # PDF text order is retained. Boundaries use the actual printed A/D
    # identifier, not estimated line lengths or note-specific coordinates.
    def lead(i):
        return ''.join(c['text'] for c in chars[i:i+64])
    def locate(pos,prefix):
        p,y=pos
        nearby=[i for i in lookup[p] if abs(chars[i]['top']-y)<50 and re.match(prefix,lead(i))]
        require(nearby,f'No printed {prefix} near {pos}')
        return min(nearby,key=lambda i:abs(chars[i]['top']-y))

    marks={}
    for k,row in spec.items():
        if row['role']=='Clause':continue
        label=row['id']
        marks[k]=locate(dest[anchor(label)],re.escape(label)+r'(?![\d(])')
    result_marks={}
    for i,(kind,h,key) in enumerate(results,1):
        pos=dest[f'result.{i}']
        result_marks[key]=locate(pos,re.escape(kind.capitalize()+str(i))+r'(?!\d)')
    for key,pos in dest.items():
        if pos>=proof or pos[0]>last_page:continue
        if re.fullmatch(r'(?:sub)*section\.[\d.]+',key):
            breaks.append(locate(pos,re.escape(key.split('.',1)[1])+r'(?![\d.])'))
    for page in lookup:
        for i in lookup[page]:
            if lead(i).startswith(('Supplementary','Mainstatements','Proofs')):breaks.append(i)
    stops=sorted(set([*breaks,*marks.values(),*result_marks.values(),len(chars)]))
    end=lambda i:next(j for j in stops if j>i)
    slices={k:[(i,end(i))] for k,i in marks.items()}
    for root,start in result_marks.items():
        parts=[k for k in note.clauses if k.split(':')[0]==root]
        stop=end(start)
        if parts==[root]:
            slices[root]=[(start,stop)]
            continue
        offsets=[i for p in lookup for i in lookup[p] if start<i<stop and re.match(r'\([a-z]\)',lead(i))]
        require([lead(i)[1] for i in offsets]==[k.split(':')[1] for k in parts],
                'Unverified result part boundaries for '+root)
        for k,i,j in zip(parts,offsets,offsets[1:]+[stop]):
            slices[k]=[(start,offsets[0]),(i,j)]
    require(list(sorted(marks,key=marks.get))==list(marks),'PDF declaration order differs')
    require(list(sorted(result_marks,key=result_marks.get))==roots,'PDF result order differs')
    def regions(chunks):
        for a,b in chunks:
            by_page=defaultdict(list)
            for c in chars[a:b]:by_page[c['p']].append(c)
            for page,cs in by_page.items():
                x=min(c['x0'] for c in cs)-2.8
                y=min(c['top'] for c in cs)-1.7
                r=max(c['x1'] for c in cs)+2.4
                t=max(c['bottom'] for c in cs)+1.3
                yield [page,*[round(v,3) for v in (x,y,r-x,t-y)]]
    for key,row in spec.items():
        row['symbols']={}
        row['marks']=entries.get(key,{}).get('introduces',[])
        # The checker tracks free occurrences separately from local binders.
        for sym,source in note.symbols.items():
            if key in note.readers.get(sym,[]) or source==key:
                row['symbols'][sym]=source
        if row['role']=='Clause':
            row['needs']=list(dict.fromkeys(row['refs']+[v for v in row['symbols'].values() if note.entries[v]=='Define']))
    if review is None:
        for k in groups:
            for child in groups[k]:spec[k]['symbols'].update(spec[child]['symbols'])
    else:
        spec,blocks=apply_review(spec,note,review,manifest,tex)
        part_slices(slices,blocks,chars,anchors)
        # A dependency on a multi-symbol declaration is not evidence
        # that every symbol in that declaration occurs in every part.
        for parent,ids in blocks.items():
            if ids==[parent]:continue
            for k in ids:
                row=spec[k]
                allowed=review['part_symbols'].get(k)
                if allowed is not None:
                    require(isinstance(allowed,list) and set(row['marks'])<=set(allowed)<=row['symbols'].keys(),
                            'Part index cannot add a binding or omit a declaration '+k)
                    row['symbols']={s:owner for s,owner in row['symbols'].items() if s in allowed}
                    continue
                row['symbols']={s:owner for s,owner in row['symbols'].items()
                    if owner==k or locate_notation(s,review['glyphs'].get(s),slices[k],chars,GREEK)}
    for k,row in spec.items():
        row['rects']=list(regions(slices[k]))
        require(row['rects'],'Missing PDF fragment '+k)
    ordered=dict(sorted(spec.items(),key=lambda pair:slices[pair[0]][-1][0]))
    budget.graph(len(ordered),sum(len(v['needs']) for v in ordered.values()))
    validate_graph(ordered,note.clauses)
    pages={i:artwork(pdf,i,budget) for i in range(1,last_page+1)}
    return title[1],ordered,pages,chars,slices

GREEK = dict(zip('alpha beta gamma delta varepsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon varphi chi psi omega'.split(),'αβγδεζηθικλμνξοπρστυφχψω'))
GREEK.update(phi='ϕ',epsilon='ϵ',ell='ℓ',vartheta='ϑ',varrho='ϱ',varpi='ϖ')
STYLES={'LMMathSymbols':'mathcal','MSBM':'mathbb','LMSans':'mathsf','EUFM':'mathfrak','rsfs':'mathscr'}
def math_symbol(c):
    font=re.sub(r'\d+.*','',c['fontname'].split('+')[-1])
    val=c['text'].replace('µ','μ').replace('Ω','Ω')
    if len(val)!=1:return
    if font in STYLES and val.isascii() and val.isalpha():
        return '\\'+STYLES[font]+'{'+val+'}'
    if font=='LMMathItalic' and val.isascii() and val.isalpha():return val
    if font in ('LMMathItalic','LMRoman'):
        for key,g in GREEK.items():
            if val==g:return '\\'+key
            if val==g.upper() and val!=g and not key.startswith('var'):return '\\'+key.capitalize()

def bind_symbols(data,pages,chars,slices,hints=None):
    # Match the PDF text matrix to the vector glyph at the same position.
    # Cairo uniformly scales A4 to the containing integer surface. Matching
    # by glyph, not just rectangle, also separates tightly spaced lines.
    glyphs=defaultdict(list)
    for page,xml in pages.items():
        matches=re.findall(r'<use xlink:href="#(page\d+-glyph[^"]+)" x="([^"]+)" y="([^"]+)"',xml)
        require(len(matches)==xml.count('<use '),'Unsupported page drawing structure')
        for idx,(gid,x,y) in enumerate(matches):
            glyphs[page,round(float(x))].append((idx,gid,float(x),float(y)))
    runs={};used=set();cache={}
    for a,b in sorted(set(segment for chunks in slices.values() for segment in chunks)):
        for i in range(a,b):
            if i in cache:continue  # shared prefix already mapped by an inline first part
            c=chars[i];page=c['p']
            x=c['matrix'][4]*595.276/596
            y=(841.89-c['matrix'][5])*595.276/596
            candidates=[(abs(x-u)+abs(y-v),idx,gid) for t in range(round(x)-1,round(x)+2)
                        for idx,gid,u,v in glyphs[page,t] if abs(x-u)<.45 and abs(y-v)<.62
                        and (page,idx) not in used]
            require(candidates,f'Unmatched PDF character, page {page} near {x:.1f},{y:.1f}')
            _,idx,gid=min(candidates)
            used.add((page,idx));cache[i]=(idx,gid)
    for key,row in data.items():
        spans=[]
        for a,b in slices[key]:
            chunks=defaultdict(list)
            for i in range(a,b):
                c=chars[i]
                idx,gid=cache[i]
                chunks[c['p']].append(idx)
                symbol=math_symbol(c)
                if symbol in row['marks'] and symbol not in runs and 9.7<c['height']<10.2:
                    runs[symbol]=[round(c['width']+4.1,3),gid]
            for indices in chunks.values():
                ranges=[]
                for idx in sorted(indices):
                    if ranges and idx==ranges[-1][1]+1:ranges[-1][1]=idx
                    else:ranges.append([idx,idx])
                spans.append(ranges)
        require(len(spans)==len(row['rects']),f'Page mismatch for {key}')
        row['spans']=spans
    supplement(data,pages,chars,slices,cache,runs,hints or {},GREEK)
    return runs

def generate(src, output, manifest_path=None, pdf=None, budget=None, review_path=None):
    budget=budget or Budget()
    src=src.resolve()
    pdf=pdf or src.with_suffix('.pdf')
    manifest_path=manifest_path or src.with_suffix('.json')
    require(output.suffix.lower()=='.html','Expected an HTML output file')
    files=[src,manifest_path,pdf]+([review_path] if review_path else [])
    require(all(p.resolve()!=output.resolve() for p in files),'Cannot overwrite input')
    budget.size=sum(p.stat().st_size for p in files)
    budget.check('Input files')
    assets=read_components()
    fingerprint=hashes(src,manifest_path,pdf)
    digest=sha256(review_path.read_bytes()).digest() if review_path else None
    review=load_json(review_path) if review_path else None
    require(review_path is None or isinstance(review,dict),'Expected a review object')
    if review is not None:
        require(isinstance(review.get('parts'),list),'Expected a reviewed parts array')
    manifest=load_json(manifest_path)
    groups=[g for g in manifest['groups'] if len(g['members'])>1]
    entries=manifest['entries']
    budget.graph(len(entries)+len(groups)+len(manifest['clauses']),
                 sum(len(r['needs']) for r in entries.values())+
                 sum(len(g['members']) for g in groups)+
                 sum(len(c['references']) for c in manifest['clauses']))
    if review is not None:
        budget.graph(max(len(entries),len(review['parts']))+len(groups)+len(manifest['clauses']),
                     max(budget.links,sum(len(r['inputs']) for r in review['parts'])))
    title,rows,pages,chars,slices=extract(src,manifest,pdf,budget,review,manifest_path)
    runs=bind_symbols(rows,pages,chars,slices,review['glyphs'] if review else {})
    missing={(row['id'],s) for row in rows.values() for s in row['marks']
             if s not in runs and s not in row.get('outlines',{})}
    count=sum(len(row['marks']) for row in rows.values())
    header=assets['reader.in.html'].split('<!--PROGRAM-->')[0]
    js=assemble(assets['automatic.js'],assets)
    css=assets['map.css']+'\n'+assets['automatic.css']
    header=header.replace('/*MAP_CSS*/',css).replace('__PDF_BYTES__',base64.b64encode(pdf.read_bytes()).decode())
    header=header.replace('<!--SHEETS-->','<g id="sheets"></g>')
    header=header.replace('<main id="workspace">','<div role="status" id="progress">Preparing the statement graph…</div><main id="workspace" inert>')
    header+='<script type="application/octet-stream" id="artwork">'+''.join(pages.values())+'</script>'
    header=header.replace('download="theory_note_template.pdf"','download="'+escape(pdf.name)+'"')
    header=header.replace('__ORIGINAL_TITLE__',escape(title))
    init='const data='+script_data(rows)+',runs='+script_data(runs)+',pageCount='+str(len(pages))+';\n'
    budget.size=max(budget.size,len(header)+len(init)+len(js))
    budget.check('Package')
    boot=assets['guard.js'].replace('/*BUDGET*/',script_data(budget.metadata())).replace('/*READER*/',init+js)
    content=header+"<script>\n'use strict';\n"+boot+'\n</script></body></html>'
    budget.size=max(budget.size,len(content.encode('utf8')))
    require(hashes(src,manifest_path,pdf)==fingerprint,'Input changed during generation')
    if review_path:
        require(sha256(review_path.read_bytes()).digest()==digest,'Review changed during generation')
    commit_output(output,content,budget)
    print(output.name,len(rows),'nodes',len(manifest['clauses']),'clauses',len(pages),'pages',
          count-len(missing),'of',count,'declaration icons; exact source key fallback:',sorted(missing))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tex',type=Path)
    parser.add_argument('-o','--output',type=Path)
    parser.add_argument('--manifest',type=Path)
    parser.add_argument('--pdf',type=Path)
    parser.add_argument('--review',type=Path,help='Explicit, version-bound project checker export')
    for flag in ('memory-mib','seconds','max-nodes','max-links','max-work'):
        parser.add_argument('--'+flag,type=int)
    args=parser.parse_args()
    opts={k:v for k,v in vars(args).items() if k not in ('tex','output','manifest','pdf','review') and v is not None}
    if any(v<=0 for v in opts.values()):parser.error('Budget limits must be positive')
    try:
        generate(args.tex,args.output or args.tex.with_suffix('.reader.html'),args.manifest,args.pdf,Budget(**opts),args.review)
    except (MemoryError,CapacityError,subprocess.TimeoutExpired,RecursionError) as e:
        parser.exit(3,f'READER_CAPACITY: {e or type(e).__name__}. Existing output preserved.\n')
    except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError,PyPdfError,subprocess.CalledProcessError) as e:
        parser.exit(2,f'READER_INPUT: {e}. Existing output preserved.\n')
