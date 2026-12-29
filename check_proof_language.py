"""Lexical audit of the controlled LaTeX proof section (Python 3.10+).

Optional JSON has four arrays of reviewed literal strings. headings contains
subsection titles and methods contains branch names, both without markup.
sources contains individual \\hyperref[ref:key]{[key, locator]} citations.
books contains complete one-line bibliography entries. Nothing in these
arrays authorizes a sentence in the proof body. The scan is not a TeX
interpreter. Inspect rendered text, source metadata and mathematics separately.
"""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path
from note_manifest import load_json

HOME = Path(__file__).resolve().parent
MATH = set("""Lambda Longleftrightarrow Longrightarrow Longleftarrow Omega Phi aleph
S alpha bar beta bigcap bigcup bigl bigr cdot colon delta displaystyle downarrow
ell eta exists forall frac gamma ge in infty int lambda land ldots le left lim
limsup liminf lor mapsto mathbb mathbf mathcal mathfrak mathrm max min inf mid
middle mu nabla ne notin nu omega otimes partial pi prod psi qquad quad rho right
setminus sigma sqrt subseteq substack sum sup tau textstyle tfrac theta times to
top varepsilon xrightarrow mathsf hat overline underline widehat widetilde
langle rangle cup cap models subset supset supseteq neg equiv approx pm log exp
geq leq vec dot ddot dots cdots oplus circ emptyset prec succ lvert rvert lVert
rVert xi epsilon chi kappa zeta Delta Sigma Gamma Pi varphi phi sin cos LogicIndent""".split())
LAYOUT = set("par nopagebreak phantomsection hfill small newpage medskip smallskip bigskip qedhere quad qquad S".split())


# Literal math operators. A user-defined shorthand is accepted only when it
# has a single audited, non-textual expansion and is not rebound.
MATH.update("""bigotimes longleftrightarrow tanh succeq preceq big Big bigg Bigg varnothing iint
iiint det lfloor rfloor lceil rceil iota binom longrightarrow vartheta bot
breve sim perp cosh tilde boldsymbol mathscr mathbb dots not approx diag
mathnormal smallmatrix leftarrow rightarrow partial mp nleq ngeq cdotp
overbrace underbrace bigl bigr Bigl Bigr biggl biggr Biggl Biggr""".split())
LAYOUT.update("clearpage noindent nobreak enspace allowbreak".split())
# Word-like labels are limited to upright mathematical indices.
INDICES = set("""op dom loc Lip BE LS TV grid init prof err tail win scr sig sl inc
mix obs cal dens ker ref fit weak pen jump se std min max opt diag tr det
ess sup inf int ext var cov abs sign lin dist log exp sub cond emp""".split())
ALIASES = {
    r"\mathbb{N}":0, r"\mathbb{P}^{(n)}":0, r"\mathrm{op}":0,
    r"\mathbb{R}":0, r"\mathbb{E}\left[#1\right]":1,
    r"\left\|#1\right\|":1, r"\left\|#1\right\|_{2}":1,
    r"\Prob\left(#1\right)":1, r"\operatorname*{arg\,min}":0,
    r"\boldsymbol{#1}":1, r"\mathbf{#1}":1, r"\mathcal{B}":0,
    r"\mathbf{1}":0, r"\mathrm{d}":0, r"\mathbb{Z}":0, r"\mathbb{Q}":0,
    r"\mathbb{C}":0, r"\mathbb{P}":0, r"\mathbb{E}":0,
}
REDEFINITION = re.compile(
    r'\\(?:newcommand|renewcommand|providecommand|DeclareRobustCommand|DeclareMathOperator|'
    r'(?:g|e|x)?def|let)\*?\s*\{?\\([a-zA-Z]+)')
def notation(head, body):
    head = re.sub(r'(?<!\\)%[^\n]*','',head)
    counts = Counter(REDEFINITION.findall(head))
    approved = set()
    for name, n, expansion in re.findall(
            r'(?m)^\s*\\newcommand\{\\([A-Za-z]+)\}(?:\[(\d+)\])?\{(.+)\}\s*$',head):
        if (counts[name] == 1 and ALIASES.get(expansion) == int(n or 0)
                and (r'\Prob' not in expansion or 'Prob' in approved)):
            approved.add(name)
    for name, op in re.findall(r'\\DeclareMathOperator\{\\([A-Za-z]+)\}\{([a-zA-Z]+)\}',head):
        if counts[name] == 1 and op in {'Var','Cov','Lip','supp','rank','span','tr','diag'}:
            approved.add(name)
    commands = set(re.findall(r'\\([a-zA-Z]+)', body))
    for name in commands & (MATH | LAYOUT | {'Cref','eqref','ref','cref','hyperref','textbf','textit'}):
        require(not counts[name], 'Rebound proof command: '+name)
    return approved

def check_links(head, body):
    labels = set(re.findall(r'\\label\{([\w:.-]+)\}',head+body))
    sd = set(re.findall(r'\\(?:role[AD]|rolepart)\{([\w:.-]+)\}',head))
    statements = Counter(re.findall(r'\\statementpart\{([\w:.-]+)\}\{([a-z0-9.]+)\}',head))
    proofs = re.findall(r'\\proofpart\{([\w:.-]+)\}\{([a-z0-9.]+)\}',body)
    if proofs:
        require(Counter(proofs) == statements and all(n == 1 for n in statements.values()),
                'Check clause links')
        require(REDEFINITION.findall(head).count('proofpart') == 1 and
                re.search(r'\\newcommand\{\\proofpart\}\[2\]\{\\par\\smallskip\\noindent'
                          r'\\phantomsection\\label\{proofpart:#1:#2\}'
                          r'\\hyperref\[stmtpart:#1:#2\]\{\\textbf\{\(#2\)\}\}'
                          r'\\nobreak\\enspace\\ignorespaces\}',head), 'Check proofpart expansion')
        for unit in body.split(r'\begin{proof}')[1:]:
            for key, letter in re.findall(r'\\proofpart\{([\w:.-]+)\}\{([a-z0-9.]+)\}',unit):
                require(unit.startswith(r'[{\Cref{'+key+'}}]') and key in labels,
                        'Mismatched clause: '+key+' '+letter)
        body = re.sub(r'\\proofpart\{[\w:.-]+\}\{[a-z0-9.]+\}', '',body)
    if r'\sdlink{' in body:
        require(REDEFINITION.findall(head).count('sdlink') == 1 and
                r'\newcommand{\sdlink}[1]{\hyperref[sd:#1]{\small\ref*{sd:#1}}}' in head,
                'Check sdlink expansion')
        for k in re.findall(r'\\sdlink\{([\w:.-]+)\}',body):
            require(k in sd or 'sd:'+k in labels, 'Unknown numbered entry '+k)
        body = re.sub(r'\\sdlink\{[\w:.-]+\}', '',body)
    # Require the printed step, the link anchor, and the proof owner to agree.
    for match in re.finditer(r'\\hyperref\[(step:[\w:.-]+)\]\{\\Cref\*\{([\w:.-]+)\}, Step ([1-9]\d*)\}',body):
        anchor, owner, num = match.groups()
        target = r'\label{'+anchor+r'}\textbf{Step '+num+'}'
        require(body.count(target)==1 and
                body.split(target)[0].rsplit(r'\begin{proof}',1)[-1].startswith(r'[{\Cref{'+owner+'}}]'),
                'Check step link '+anchor)
    for k in re.findall(r'\\Cref\*?\{([\w:.-]+)\}',body):
        require(k in labels, 'Unknown theorem link '+k)
    for m in re.finditer(r'\\hyperref\[([\w:.-]+)\]\{Step ([1-9]\d*)\}',body):
        dest,num = m.groups()
        target = r'\\label\{'+re.escape(dest)+r'\}(?:\\phantomsection\\label\{step:[\w:.-]+\})?\\textbf\{Step '+num+r'\}'
        chunk = body[:m.start()].rsplit(r'\begin{proof}',1)[-1]
        require(len(re.findall(target,chunk))==1, 'Broken local step '+dest)
    for key in re.findall(r'\\eqref\{([\w:.-]+)\}', body):
        require(key in labels, 'Unknown equation link '+key)
    return body

def math_tokens(part):
    def upright(m):
        tag = m[1]
        require(len(tag)==1 or tag in INDICES, 'Unregistered math index '+tag)
        return ' '
    part = re.sub(r'\\mathrm\{([a-zA-Z]+)\}',upright,part)
    part = re.sub(r'\\rm\s+([a-zA-Z]+)\b',upright,part)
    return re.sub(r'\\operatorname\{(?:rank|span|pen|tr|diag|supp)\}', ' ',part)

def require(condition, message):
    if not condition:
        raise ValueError(message)


def table(folder, key):
    with (folder / ('theory_' + key + '.tsv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def approved_terms(folder):
    """Index each accepted definition by both term and edition."""
    approved = {}
    seen = set()
    for row in table(folder, 'terms'):
        pair = row['term'], row['source']
        require(row['use'] in {'term', 'formula-only'}, 'Invalid use for ' + pair[0])
        require(all(pair) and pair not in seen, 'Duplicate or empty term and source')
        seen.add(pair)
        if row['use'] == 'term':
            approved[pair] = row
    return approved


def result_catalogue(folder):
    """Keep distinct versions of a theorem separate, including their constants."""
    sources = {r['source'] for r in table(folder, 'sources')}
    entries = {}
    for r in table(folder, 'results'):
        pair = r['name'], r['source']
        require(set(r) in ({'source','name','locator','page'},
                           {'source','name','locator','page','conditions','conclusion'})
                and all(r.values()) and pair not in entries and r['source'] in sources
                and re.fullmatch(r'(?:Thm\.|Prop\.|Lemma|Cor\.) \d[\d.\-a-zA-Z()]*', r['locator']),
                'Check the source and locator of ' + r['name'])
        entries[pair] = r
    require(entries and list(entries) == sorted(entries, key=lambda p: p[0].casefold()),
            'Result names and order')
    return entries


def check_proofs(tex, folder=HOME, metadata=None):
    """Return counts or raise ValueError. A folder may be an archived spec."""
    folder = Path(folder)
    if r'\documentclass{theorynote}' in tex:
        from check_note import audit_note
        require(metadata is None, 'theorynote does not use legacy proof metadata')
        note = audit_note(tex, folder=folder)
        return dict(proofs=len(note.proofs), inferences=note.inferences, standard_results=note.uses,
                    scope='Language and structure only. Use check_note.py with a manifest for dependencies.')
    rows = result_catalogue(folder).values()
    terms = {term for term, _ in approved_terms(folder)}
    marker = r'\section{Proofs}'
    require(tex.count(marker) == 1, 'Expected one Proofs section')
    head, body = tex.split(marker)
    first = head.count('\n') + 1
    body = re.sub(r'(?<!\\)%[^\n]*', '', body)
    require(body.count(r'\end{document}') == 1 and body.count(r'\begin{proof}') > 0,
            'Missing proof or end of document')
    body = re.sub(r'(?m)^\\fi\s*(?=\\end\{document\})', '', body)
    for unit in re.split(r'\\(?:begin\{proof\}|subsection\{)', body):
        steps = [int(n) for n in re.findall(r'\\textbf\{Step (\d+)\}',unit)]
        require(steps == list(range(1,len(steps)+1)), 'Check local Step numbers')
    meta = metadata if metadata is not None else dict(headings=[],methods=[],sources=[],books=[])
    require(set(meta)=={'headings','methods','sources','books'}, 'Metadata fields')
    patterns = {
        'headings': r'[A-Za-z0-9][A-Za-z0-9 -]{0,90}',
        'methods': r'[A-Za-z][A-Za-z0-9-]{0,30}',
        'sources': r'\\hyperref\[ref:[\w:-]+\]\{\[[A-Za-z0-9 -]+, (?:(?:\\S|Thms?\.~|Eqs?\.~)?[0-9.()\-]+(?:, )?)+\]\}',
        'books': r'\{\\small\s*\\phantomsection\\label\{ref:[\w:-]+\}\\textbf\{[\w .\[\]-]+\}\\quad [\w.~ ,\-]+\\emph\{[\w .:,\-]+\}, [\w .,\-]+\d{4}\.\\par\}'
    }
    for key, pattern in patterns.items():
        items = meta[key]
        require(isinstance(items,list) and len(items)==len(set(items)), 'Invalid array ' + key)
        for item in items:
            require(re.fullmatch(pattern,item) is not None, 'Invalid ' + key + ' entry ' + item)
            if key=='headings':
                item = r'\subsection{'+item+'}'
            elif key=='methods':
                item = r'\text{\textit{'+item+'}}'
            require(item in body, 'Stale metadata: ' + item)
            if key=='books':
                require(item in body.splitlines(), 'Bibliography must occupy one line')
            if key=='sources':
                require(r'\label{'+item.split('[')[1].split(']')[0]+'}' in body, 'Missing source')
            body = body.replace(item, '')
    extra_math = notation(head, body)
    body = check_links(head, body)
    body = re.sub(r'\\Needspace\{\d+(?:\.\d+)?\\baselineskip\}', '', body)
    uses = Counter()
    for r in rows:
        key = r['name']
        entry = r'\textit{'+key+'} ['+r['source']+', '+r['locator'].replace('. ','.~')+']'
        if entry in body:
            uses[key] += body.count(entry)
            body = body.replace(entry, '')
    # A predicate must refer to its own row in the definitions table.
    for anchor, term in re.findall(r'\\label\{(src:[\w:-]+)\}([^&\n]+) &',head):
        term = term.strip().replace(r'$\sigma$', 'σ')
        if term not in terms:
            continue
        singular = 'is '+('an ' if term[0] in 'aeiou' else 'a ')+term
        plural = 'are '+term+'s'
        if term == 'Borel measurable':
            singular,plural = 'is '+term,'are '+term
        for form in (singular, plural):
            for text in (form, r'\text{'+form+'}'):
                body = body.replace(r'\hyperref['+anchor+r']{\color{black}'+text+'}', '')
    controls = Counter(re.findall(r'\\textbf\{(Step [1-9]\d*|Suppose|Define|If|then|Then|Case)\}',body))
    require(controls['Then'] > 0 and controls['If']==controls['then'], 'Check Then and If/then')
    body = re.sub(r'\\textbf\{(?:Step [1-9]\d*|Suppose|Define|If|then|Then|Case)\}', '',body)
    body = re.sub(r'\\textup\{\([a-z]\)\}', '',body)
    body = re.sub(r'\\setlength\{\\(?:jot|parskip|(?:above|below)display(?:short)?skip)\}\{\d+(?:\.\d+)?pt\}', '',body)
    body = re.sub(r'\\color\{(?:black|noterule)\}', '',body)
    body = re.sub(r'\\hyperref\[[\w:.-]+\]\{(?:[AD](?=\\ref))?', '{',body)
    body = re.sub(r'\\(?:label|ref|[cC]ref|eqref)\*?\{[\w:.-]+\}', '',body)
    body = re.sub(r'(?<=[{ ])Step [1-9]\d*(?=\})', '',body)
    body = re.sub(r'\\(?:begin|end)\{(?:proof|cases|aligned|gathered|pmatrix|bmatrix|document)\}', '',body)
    body = body.replace(r'\mathrm{TV}', '')
    body = body.replace(r'\\', '  ')
    in_math = False
    mode = re.compile(r'(\\[()\[\]]|\\(?:begin|end)\{(?:equation|align|gather)\*?\})')
    for n, line in enumerate(body.splitlines(),first):
        for part in mode.split(line):
            if mode.fullmatch(part):
                opening = part.startswith((r'\(', r'\[', r'\begin'))
                require(in_math != opening, f'Line {n}: math delimiters')
                in_math = opening
                continue
            part = part.replace(r'\\',' ')
            if in_math:
                part = math_tokens(part)
            for cmd in re.findall(r'\\([a-zA-Z]+)',part):
                require(cmd in LAYOUT or (in_math and (cmd in MATH or cmd in extra_math)), f'Line {n}: unregistered command \\{cmd}')
            plain = re.sub(r'\\(?:[a-zA-Z]+|[^a-zA-Z])',' ',part)
            if in_math:
                # Juxtaposed factors and two-index subscripts.
                plain = re.sub(r'_\{[a-z]{2}\}|(?<![A-Za-z])[A-Z]{2}(?![A-Za-z])', ' ', plain)
            word = re.search(r'[A-Za-z]{2,}|[^\x00-\x7f]' if in_math else r'[A-Za-z]|[^\x00-\x7f]',plain)
            require(not word, f'Line {n}: unregistered text {plain.strip()[:90]}')
    require(not in_math, 'Unclosed math')
    return dict(logic=dict(controls), standard_results=dict(uses), metadata={k:len(v) for k,v in meta.items()})


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('tex',type=Path)
    cli.add_argument('--metadata',type=Path)
    args=cli.parse_args()
    try:
        metadata=load_json(args.metadata) if args.metadata else None
        print(json.dumps(check_proofs(args.tex.read_text(encoding='utf8'),metadata=metadata),indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        cli.error(f"{args.tex}: {exc}")
