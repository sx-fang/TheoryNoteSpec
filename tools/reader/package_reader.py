"""Build a reproducible portable archive without local notes, exports or paths."""
from pathlib import Path
from hashlib import sha256
from argparse import ArgumentParser
import json
import os
import tempfile
import zipfile
from components import ROOT, COMPONENTS, read_components, assemble

BASE=ROOT.parents[1]
SUPPORT="""check_note.py check_delimiters.py check_proof_language.py check_reading_guide.py
audit_report.py note_manifest.py check_premises.py LICENSE LICENSE-CC-BY-4.0 theory_note_spec.md
REFERENCE_RULES.md theory_results.tsv theory_sources.tsv theory_terms.tsv theory_terms_pending.tsv
template/theorynote.cls template/theory_note_template.tex template/theory_note_template.json
template/theory_note_template.pdf""".split()
RUNTIME="""portable.py components.py review_data.py outlines.py test_portable.py test_evidence.py
test_focus.cjs test_reader.cjs test_navigation.cjs test_interactions.cjs""".split()


def package(target):
    if target.suffix.lower()!='.zip':raise ValueError('Expected a ZIP file')
    assets=read_components()
    assemble(assets['automatic.js'],assets)
    files={k:(BASE/k).read_bytes() for k in SUPPORT}
    # Keep existing unpacked workflows working at their original path.
    prefix='local/reader-preview/'
    files['README.md']=(ROOT/'README.md').read_bytes().replace(b'tools/reader',prefix[:-1].encode())
    files.update({prefix+k:(ROOT/k).read_bytes() for k in RUNTIME})
    files.update({prefix+k:v.encode('utf8') for k,v in assets.items()})
    index={k:sha256(files[prefix+k]).hexdigest() for k in COMPONENTS}
    files[prefix+'components.json']=json.dumps(index,sort_keys=True,indent=2).encode()
    files['SHA256SUMS']=''.join(f'{sha256(files[k]).hexdigest()}  {k}\n'
                                  for k in sorted(files)).encode()
    target.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:tmp=Path(f.name)
    try:
        with zipfile.ZipFile(tmp,'w') as z:
            for k,v in sorted(files.items()):
                z.writestr(zipfile.ZipInfo(k),v,compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:raise ValueError('Damaged archive')
        os.replace(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)
    print(target,sha256(target.read_bytes()).hexdigest())


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    package(parser.parse_args().output)
