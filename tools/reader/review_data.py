"""Data-only bridge from an existing checker to the statement reader.

Run export_review in the checker's environment, after its validation succeeds.
The reader never imports code from a note or an evidence file.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace


def require(ok, message):
    if not ok:
        raise ValueError(message)


def hashes(src, manifest, pdf):
    def digest(p):
        h = sha256()
        with Path(p).open('rb') as stream:
            for block in iter(lambda: stream.read(1 << 20), b''):
                h.update(block)
        return h.hexdigest()
    return {k: digest(p) for k, p in [('tex', src), ('manifest', manifest), ('pdf', pdf)]}


def export_review(note, src, manifest, pdf, *, parts=(), requirements=(),
                  bindings=None, glyph_hints=None, locations=None, definitions=None,
                  part_symbols=None):
    """Return serializable records. No proof sites or proof roots are exported."""
    doc = json.loads(Path(manifest).read_text(encoding='utf-8-sig'))
    require(list(note.clauses.values()) == doc['clauses'], 'Checker clauses differ')
    require(set(note.entries) == set(doc['entries']), 'Checker entries differ')
    require(note.groups == {g['key']: g for g in doc['groups']} or
            all(note.groups[g['key']]['members'] == g['members'] for g in doc['groups']),
            'Inconsistent group members')
    if bindings is None:
        require(note.readers or not any(d['needs'] for d in doc['entries'].values()),
                'Missing symbol inventory: export checked per-entry bindings')
        bindings = defaultdict(dict)
        for s, owner in note.symbols.items():
            for k in note.readers.get(s, []):
                if k in note.entries or k in note.clauses:
                    bindings[k][s] = owner
    def split(val):
        return val.split() if isinstance(val,str) else list(val)
    mapping = [dict(node=r['node'], key=r['key'], heads=split(r['heads']),
                    inputs=split(r['inputs'])) for r in parts]
    records = list(requirements)
    roots = {r['name']: list(r['required']) for r in records}
    require(len(records)==len(roots), 'Duplicate statement roots')
    return dict(version=1, files=hashes(src,manifest,pdf), labels={k:list(v) for k,v in note.labels.items()},
                roles=note.entries, shared=note.shared, clauses=doc['clauses'],
                extensions={k:v for k,v in doc.items() if k not in ('entries','groups','clauses')},
                bindings=dict(bindings), parts=mapping, roots=roots,
                glyphs=glyph_hints or {}, locations=locations or {},
                definitions=definitions or {},part_symbols=part_symbols or {})


def load_review(record, src, manifest, pdf, doc):
    from note_manifest import validate_manifest
    fields = {'version','files','labels','roles','shared','clauses','extensions',
              'bindings','parts','roots','glyphs','locations','definitions','part_symbols'}
    require(isinstance(record,dict) and set(record)==fields and type(record['version']) is int
            and record['version']==1, 'Unsupported review format')
    require(all(isinstance(record[k],dict) for k in fields-{'version','parts','clauses'})
            and isinstance(record['parts'],list),'Malformed review')
    require(all(isinstance(h,str) and 0<len(h)<=120 for h in record['glyphs'].values()),
            'Invalid glyph key')
    require(record['files']==hashes(src,manifest,pdf), 'Stale review: TeX, manifest or PDF changed')
    core = {k:doc[k] for k in ('groups','entries','clauses')}
    validate_manifest(core)
    ext = {k:v for k,v in doc.items() if k not in core}
    require(set(ext)<={'review','scoped'} and ext==record['extensions'], 'Unverified manifest extensions')
    require(doc['clauses']==record['clauses'], 'Reviewed statements differ')
    entries=record['roles']
    clauses={r['name']:r for r in doc['clauses']}
    require(set(entries)==set(doc['entries']) and all(v in ('Let','ForLet','Define','Suppose')
            for v in entries.values()),'Invalid reviewed declarations')
    require(set(doc.get('scoped',{}))<=entries.keys(), 'Unknown scope')
    require(record['bindings'] or not any(d['needs'] for d in doc['entries'].values()),
            'Missing symbol inventory')
    if 'review' in doc:
        require(doc['review'].keys()==clauses.keys(), 'Incomplete review')
    require(not record['definitions'] or set(record['definitions'])==set(clauses),
            'Incomplete definition closure audit')
    labels=record['labels']
    require(all(isinstance(v,list) and len(v)==2 and all(isinstance(t,str) for t in v)
                and re.fullmatch(r'[AD]\d+(?:\([a-z]\))?',v[0]) for v in labels.values()),
            'Invalid reviewed label')
    for k,role in entries.items():
        require(k in labels and labels[k][0].startswith('D' if role=='Define' else 'A'),
                'Missing or inconsistent reviewed label '+k)
    require(len({v[0] for v in labels.values()})==len(labels),'Duplicate reviewed label')
    for root,common in record['shared'].items():
        parts=[c for k,c in clauses.items() if k.partition(':')[0]==root]
        require(parts and isinstance(common,list) and len(set(common))==len(common)
                and all(set(common)<=set(c['references']) for c in parts),'Invalid shared premises '+root)
    return SimpleNamespace(entries=entries,labels=labels,shared=record['shared'],
                           clauses=clauses,symbols={},readers={})


def closure(graph, seeds):
    todo=list(seeds)
    seen=set()
    while todo:
        k=todo.pop()
        if k not in seen:
            require(k in graph,'Unknown graph target '+str(k))
            seen.add(k)
            todo.extend(graph[k]['needs'])
    return seen


def validate_graph(rows, clauses):
    """Validate links and eliminate leaves in linear time, without recursion."""
    reverse=defaultdict(list)
    degree={}
    for k,r in rows.items():
        require(re.fullmatch(r'[A-Za-z0-9_.:-]+',k) and k not in ('__proto__','constructor','prototype'),
                'Unsafe graph key '+k)
        need=r['needs']
        require(len(need)==len(set(need)) and set(need)<=rows.keys(), 'Duplicate or missing input '+k)
        for a in need:reverse[a].append(k)
        degree[k]=len(need)
        for s,owner in r['symbols'].items():
            require(owner in rows and s in rows[owner]['marks'], 'Invalid symbol source '+s+' at '+k)
        for s in r['marks']:
            require(r['symbols'].get(s)==k, 'Missing declaration link '+s)
    todo=[k for k,d in degree.items() if not d]
    for k in todo:
        for t in reverse[k]:
            degree[t]-=1
            if degree[t]==0:todo.append(t)
    require(len(todo)==len(rows),'Cycle in statement graph')
    for k in clauses:
        row=rows[k]
        reached=closure(rows,[k])
        actual={x for x in reached if rows[x]['role'] not in ('Define','Clause','Group')}
        local=set(row.get('discharged',[]))
        require(not local.intersection(row['premises']), 'Discharged premise also asserted '+k)
        require(actual==set(row['premises'])|{x for x in local if rows[x]['role']!='Define'},
                'Expanded premises differ at '+k)


def reviewed_links(rows, note, record, doc, tex):
    """Keep local citations and evidence separate from graph edges."""
    slots=record['locations']
    lines=tex.splitlines()
    for k,scope in doc.get('scoped',{}).items():
        rows[k]['scoped']=scope
        if 'instances' in scope:
            start,end=slots[k]
            require(1<=start<=end<=len(lines),'Invalid scoped location '+k)
            body='\n'.join(lines[start-1:end])
            require('{'+k+'}' in body,'Scope no longer at expected location '+k)
            refs=re.findall(r'\\EntryRef\{([^{}]+)\}',body)
            require(set(refs)<=rows.keys(),'Invalid local reference '+k)
            if refs:rows[k]['localRefs']=list(dict.fromkeys(refs))
        for context,src in scope.get('law_sources',{}).items():
            targets=[c for c in note.clauses if c==context or context in rows[c]['refs']]
            require(targets,'No matching context '+context)
            for target in targets:
                row=rows[target]
                require(src in row['premises'] and row.get('lawSource',src)==src,
                        'Invalid probability space '+target)
                row['lawSource']=src
    for k,cert in doc.get('review',{}).items():
        row=rows[k]
        require(set(cert)=={'roots','discharged'} and
                set(cert['roots']+cert['discharged'])<=note.entries.keys(),'Bad roots '+k)
        row['review']=cert
        row['discharged']=cert['discharged']
        row['needs']=list(dict.fromkeys(row['refs']+cert['roots']))
        reached=closure(rows,[k])
        require(set(row['discharged'])<=reached,'Unreachable discharge '+k)
        if record['definitions']:
            expected=set(row['premises']+row['discharged']+record['definitions'][k])
            require(reached & note.entries.keys()==expected,'Wrong reviewed closure '+k)


def part_graph(rows,note,record):
    """Expand only fully certified definitions. Check the inverse projection."""
    blocks=defaultdict(list)
    keys={}
    graph={}
    owners=defaultdict(list)
    # Match parts to the printed suffix, independently of JSON key order.
    parts_by_entry=defaultdict(list)
    for label in sorted(note.labels):
        k,sep,suffix=label.partition(':')
        if sep and note.entries.get(k)=='Define':
            require(note.labels[label][0]==rows[k]['id']+'('+suffix+')',
                    'Part label disagrees with definition '+label)
            parts_by_entry[k].append(label)
    for p in record['parts']:
        k,code=p['key'],p['node']
        require(k in note.entries and code not in keys,'Invalid part '+code)
        require(set(p['inputs'])<=keys.keys(), 'Unknown or later input of '+code)
        labels=parts_by_entry[k]
        require(not labels or len(blocks[k])<len(labels),'Extra definition part '+k)
        label=labels[len(blocks[k])] if labels else k
        require(label not in graph and re.fullmatch(r'[AD]\d+(?:\([a-z]\))?',note.labels[label][0]),
                'Duplicate or invalid part '+label)
        printed=note.labels[label][0]
        require(printed[1:].replace('(','').replace(')','')==code or code==label,
                'Part identity mismatch '+code)
        keys[code]=label
        blocks[k].append(label)
        graph[label]=dict(rows[k],id=printed,marks=p['heads'],symbols={},
                          needs=[keys[j] for j in p['inputs']])
        for sym in p['heads']:owners[k,sym].append(label)
    require(blocks.keys()==note.entries.keys(), 'Incomplete part coverage')
    parent={t:k for k,parts in blocks.items() for t in parts}
    for k,parts in blocks.items():
        row=rows[k]
        if parts!=[k]:
            require(parts==parts_by_entry[k], 'Incomplete split '+k)
        merged={parent[a] for t in parts for a in graph[t]['needs']}-{k}
        require(merged==set(row['needs']) and [s for t in parts for s in graph[t]['marks']]==row['marks'],
                'Folding parts changes the declaration '+k)
    for k,row in rows.items():
        if k not in blocks:graph[k]=dict(row,symbols={})
    require(set(record['roots'])==set(note.clauses),'Missing statement-only part roots')
    for k,seeds in record['roots'].items():
        roots=[keys[i] for i in seeds]
        exact=closure(graph,roots)
        targets=[i for i in roots if graph[i]['role']=='Define']
        for sym,owner in rows[k]['symbols'].items():
            targets.extend(i for i in owners[owner,sym] if i in exact and graph[i]['role']=='Define')
        graph[k]['needs']=list(dict.fromkeys(rows[k]['refs']+targets))
        actual=closure(graph,[k]) & parent.keys()
        require(actual==exact, 'Statement part dependency mismatch '+k)
    for t,row in graph.items():
        k=parent.get(t,t)
        reachable=closure(graph,[t])
        for sym,owner in rows[k]['symbols'].items():
            matches=[i for i in owners[owner,sym] if i in reachable]
            if len(matches)==1 and (k==t or matches[0]==t or matches[0] in row['needs']):
                row['symbols'][sym]=matches[0]
        for sym in row['marks']:row['symbols'][sym]=t
    return graph,blocks


def apply_review(rows,note,record,doc,tex):
    require(set(record['bindings'])<=rows.keys(),'Unknown symbol reader')
    for k,row in rows.items():
        for sym,owner in record['bindings'].get(k,{}).items():
            require(owner in rows and sym in rows[owner]['marks'],'Invalid symbol owner '+str(owner))
            row['symbols'][sym]=owner
        for s in row['marks']:row['symbols'][s]=k
        if row['role']=='Clause':
            row['needs']=list(dict.fromkeys(row['refs']+[v for v in row['symbols'].values()
                                if rows[v]['role']=='Define']))
    if not doc.get('scoped'):
        for row in rows.values():
            if row['role']=='Group':
                heads=defaultdict(set)
                for child in row['needs']:
                    for sym,owner in rows[child]['symbols'].items():heads[sym].add(owner)
                row['symbols']={sym:next(iter(v)) for sym,v in heads.items() if len(v)==1}
    reviewed_links(rows,note,record,doc,tex)
    require(bool(record['parts'])==bool(record['roots']),'Incomplete part certificate')
    if record['parts']:rows,blocks=part_graph(rows,note,record)
    else:blocks={}
    require(set(record['part_symbols'])<={i for k,ids in blocks.items() for i in ids if k!=i},
            'Unknown symbol scope in definition parts')
    for k,r in rows.items():
        reachable=closure(rows,[k])
        require(set(r['symbols'].values())<=reachable and
                not set(r.get('discharged',[])).intersection(r['symbols'].values()),
                'Out-of-scope symbol at '+k)
    return rows,blocks
