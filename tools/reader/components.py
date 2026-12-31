"""Assemble both readers from versioned, named JavaScript sections."""
from pathlib import Path
from hashlib import sha256
import json
import re

ROOT=Path(__file__).resolve().parent
COMPONENTS=('reader.in.html','shared.js','automatic.js','focus.js','guard.js','map.css','automatic.css')


def read_components(root=ROOT):
    index=root/'components.json'
    locked=json.loads(index.read_text(encoding='utf8')) if index.exists() else None
    if locked is not None and set(locked)!=set(COMPONENTS):
        raise ValueError('Incomplete reader component inventory')
    assets={}
    for k in COMPONENTS:
        raw=(root/k).read_bytes()
        if locked is not None and sha256(raw).hexdigest()!=locked[k]:
            raise ValueError('Mismatched reader component '+k)
        assets[k]=raw.decode('utf8').replace('\r\n','\n')
    for k,anchors in [('reader.in.html',['<!--PROGRAM-->','/*MAP_CSS*/','__PDF_BYTES__','<!--SHEETS-->',
                                        '<main id="workspace">','id="focusScope"']),
                      ('guard.js',['/*BUDGET*/','/*READER*/'])]:
        if any(assets[k].count(s)!=1 for s in anchors):
            raise ValueError('Incomplete or incompatible component '+k)
    return assets


def assemble(source, assets):
    blocks={'FOCUS':assets['focus.js']}
    for key,body in re.findall(r'^// @begin (\w+)\n(.*?)^// @end \1$',assets['shared.js'],re.M|re.S):
        if key in blocks:raise ValueError('Duplicate reader module '+key)
        blocks[key]=body
    required={'ARROWS','NAV','EVENTS','DRAG','COLLISION','ROUTER','EXTENT','RESET','FOCUS'}
    slots=[k for k in re.findall(r'/\*([A-Z]+)\*/',source) if k in required]
    if set(blocks)!=required or set(slots)!=required or len(slots)!=len(required):
        raise ValueError('Missing or duplicated reader module')
    return re.sub(r'/\*([A-Z]+)\*/',lambda m:blocks.get(m[1],m[0]),source)
