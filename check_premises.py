"""Check explicit A references against an independent clause-level manifest.

Use check_rows for label-based notes or call compare on expanded group members
from a different TeX layout. The caller supplies one record per conclusion.
The individual A labels are stable names without the 'sd:' prefix. Inspect
the rendered PDF separately to check link positions and printed numbers.
Grouped titles come only from assumption environment arguments. Supply --aux
to compare the compiled names with their corresponding group declarations.
"""
from pathlib import Path
import argparse
import re
from note_manifest import load_json


def check_keys(name, expected):
    if not isinstance(expected, list) or not all(isinstance(s,str) and s for s in expected):
        raise ValueError(f'{name}: expected a list of nonempty keys')
    if len(set(expected)) != len(expected):
        raise ValueError(f'{name}: duplicate in premise manifest')


def compare(name, actual, expected):
    check_keys(name, expected)
    if list(actual) != list(expected):
        raise ValueError(f'{name}: expected {expected}, found {actual}')


# The label-based format spells out the two halves of a family declaration.
# Count the complete marker once. A stray For or let is never a premise.
_MARKER = re.compile(r'\\textbf\{(Let|For|let|Suppose|Define)\}')


def entry_role(head, label):
    markers = list(_MARKER.finditer(head))
    words = [m[1] for m in markers]
    if words == ['For', 'let']:
        middle = head[markers[0].end():markers[1].start()]
        indices = re.fullmatch(r'[\s~]*\\\((.*?)\\\)\s*,[\s~]*', middle, re.S)
        if indices and indices[1].strip():
            return 'ForLet'
    if len(words) == 1 and words[0] in ('Let', 'Suppose', 'Define'):
        return words[0]
    raise ValueError('missing, malformed or repeated entry type for ' + label)


def check_separation(tex):
    """Require assumption and result environments to be disjoint, including subparts."""
    results = {'theorem', 'corollary', 'lemma', 'proposition', 'counterexample',
               'result', 'thm', 'cor', 'lem', 'prop'}
    results.update(re.findall(r'\\(?:newtheorem|newtcbtheorem|declaretheorem)\*?'
                              r'\s*(?:\[[^]]*\]\s*)?\{([\w:@-]+)\}', tex))
    opened = []
    frames = []
    for m in re.finditer(r'\\(begin|end)\s*\{([\w:@-]+)(\*?)\}', tex):
        action, name, star = m.groups()
        if name != 'assumption' and name not in results:
            continue
        env = name + star
        if name == 'assumption':
            if star:
                raise ValueError('use the unstarred assumption environment')
            frames.append(m)
        if action == 'begin':
            if opened and (name == 'assumption' or opened[-1] == 'assumption'):
                line = tex.count('\n', 0, m.start()) + 1
                raise ValueError(f'line {line}: {env} nested in {opened[-1]}')
            opened.append(env)
        elif not opened or opened.pop() != env:
            raise ValueError('unmatched end of ' + env)
    if opened:
        raise ValueError('unclosed ' + opened[-1])
    return frames


def check_frames(tex, groups):
    """An assumption frame encloses just its declared members and intervening Ds."""
    ranges = check_separation(tex)
    names = {}
    if groups and r'\begin{document}' in tex:
        preamble = tex.split(r'\begin{document}', 1)[0]
        if not re.search(r'\\newtcolorbox\{assumption\}\[1\]\{[^{}]*\bnameref\s*=\s*\{#1\}', preamble):
            raise ValueError('bind the assumption argument to nameref={#1}')
    if [m[1] for m in ranges] != ['begin','end'] * len(groups):
        raise ValueError('missing, nested or unbalanced assumption frame')
    for g, first, last in zip(groups, ranges[::2], ranges[1::2]):
        name, parts = g['key'], g['members']
        if 'title' in g:
            raise ValueError(name + ': remove title from the manifest; the declaration supplies it')
        body = tex[first.end():last.start()]
        title = re.match(r'\s*\{([A-Za-z]+(?:[ -][A-Za-z]+)*)\}', body)
        if not title:
            raise ValueError('missing or invalid title argument: ' + name)
        label = ('sg:' if len(parts) > 1 else 'sd:') + name
        names[label] = title[1]
        for member in parts:
            names['sd:' + member] = title[1]
        if not parts or re.search(
                r'\\(?:label\{(?:pt:|pr:)|section|subsection|subsubsection|'
                r'(?:begin|end)\{(?:theorem|corollary|lemma|proof|proposition)\}|'
                r'textbf\{(?:If|then|Then|Step [0-9]+)\})', body):
            raise ValueError('scope boundary in assumption ' + name)
        heads = re.findall(r'\\label\{sg:([\w:-]+)\}',body)
        compare(name+' heading',heads,[name] if len(parts)>1 else [])
        items = re.findall(r'\\label\{sd:([\w:-]+)\}(.*?)\\end\{list\}',body,re.S)
        ids = [key for key, _ in items]
        compare(name+' frame',ids,g.get('entries',parts))
        compare(name+' contents',re.findall(r'\\label\{sd:([\w:-]+)\}',body),ids)
        if not ids or ids[0]!=parts[0] or ids[-1]!=parts[-1]:
            raise ValueError('an assumption must start and end with a premise: '+name)
        compare(name+' premises', [key for key, content in items
                                   if entry_role(content, key) != 'Define'], parts)
        if _MARKER.findall(body) != [word for _, content in items for word in _MARKER.findall(content)]:
            raise ValueError('unregistered entry inside group: '+name)
        heading = r'\textbf{Assumption (\nameref*{' + label + r'})}'
        if (body.count(heading) != 1 or body.count(r'\textbf{Assumption') != 1 or
                body.count(r'\nameref*{') != 1 or r'\label{' + label + '}' not in body or
                not body.index(r'\label{' + label + '}') < body.index(heading) < _MARKER.search(body).start()):
            raise ValueError('the heading must read its own label: ' + name)
    return names


def check_aux_names(aux, names):
    # nameref uses the third label field. Ignore cleveref companion records.
    observed = {}
    for label, title in re.findall(
            r'\\newlabel\{(s[gd]:[\w:-]+)\}\{\{[^{}]*\}\{[^{}]*\}\{([^{}]*)\}', aux):
        if label not in names:
            continue
        if label in observed or title != names[label]:
            raise ValueError('duplicate or stale compiled name: ' + label)
        observed[label] = title
    missing = names.keys() - observed.keys()
    if missing:
        raise ValueError('uncompiled title labels: ' + ', '.join(sorted(missing)))


def group_index(tex, groups, *, names=None):
    """Read explicit group and member counters. D entries may intervene."""
    declared = check_frames(tex, groups)
    if names is not None:
        names.update(declared)
    group_keys = [g['key'] for g in groups]
    compare('groups', group_keys, group_keys)
    all_members = [m for g in groups for m in g['members']]
    compare('members', all_members, all_members)
    members, labels, found = {}, {}, []
    for g in groups:
        key, parts = g['key'], g['members']
        if len(parts) == 1 and parts != [key]:
            raise ValueError('a singleton uses its own label: ' + key)
        if len(parts) > 1 and key in all_members:
            raise ValueError('a group cannot also be a part: ' + key)
        label = ('sg:' if len(parts) > 1 else 'sd:') + key
        labels[label] = g
        members[label] = list(parts)
        for part in parts:
            members['sd:' + part] = [part]
    current, pending = None, []
    pattern = (r'\\refstepcounter\{(logicentry|condition)\}\s*'
               r'\\label\{(s[gd]):([\w:-]+)\}')
    matches = list(re.finditer(pattern, tex))
    if [m[2]+':'+m[3] for m in matches] != re.findall(r'\\label\{(s[gd]:[\w:-]+)\}',tex):
        raise ValueError('missing or malformed assumption or definition counter')
    positions = {}
    for i, m in enumerate(matches):
        counter, kind, key = m.groups()
        label = kind + ':' + key
        if label in positions:
            raise ValueError('duplicate declaration: ' + label)
        positions[label] = m.start()
        body = tex[m.end():matches[i+1].start() if i+1 < len(matches) else len(tex)]
        head = body.split(r'\end{list}',1)[0]
        role = entry_role(head, label) if kind == 'sd' else None
        if pending:
            between = tex[matches[i-1].end():m.start()]
            if re.search(r'\\(?:section|subsection|subsubsection|(?:begin|end)\{(?:theorem|lemma|corollary|proposition)\}|label\{pt:|textbf\{(?:If|Then)\})',between):
                raise ValueError('group crosses a scope boundary: ' + current)
        if counter == 'condition':
            if kind != 'sd' or not pending or key != pending.pop(0):
                raise ValueError('incorrect group member: ' + key)
            if role == 'Define':
                raise ValueError('a group member must be a premise: ' + key)
            continue
        if role == 'Define':
            if key in all_members:
                raise ValueError('a definition is not a premise: ' + key)
            continue
        if pending:
            raise ValueError('interleaved or incomplete group: ' + current)
        if kind == 'sg' or label in labels:
            if label not in labels:
                raise ValueError('unregistered group: ' + key)
            g = labels[label]
            titles = re.findall(r'\\textbf\{([A-Za-z][A-Za-z ()-]*)\}',head)
            expected = ['For', 'let'] if role == 'ForLet' else [role] if role else []
            if titles != expected:
                raise ValueError('wrong group heading: ' + key)
            found.append(key)
            if kind == 'sg':
                current, pending = key, list(g['members'])
                if not re.search(r'\\setcounter\{parententry\}\{\\value\{logicentry\}\}\s*'
                                 r'\\setcounter\{condition\}\{0\}',head):
                    raise ValueError('missing group counter setup: ' + key)
        elif groups:
            raise ValueError('premise outside its registered group: ' + key)
        else:
            # Earlier manifests with no named groups use individual A labels.
            members[label] = [key]
    if pending:
        raise ValueError('incomplete group: ' + current)
    compare('declared groups', found, group_keys)
    return members, positions


_PLAIN = re.compile(r'\\hyperref\[(s[gd]:[\w:-]+)\]\{A\\ref\*\{\1\}\}')
_NAMED = re.compile(r'\\hyperref\[(s[gd]:[\w:-]+)\]\{A\\ref\*\{\1\}~'
                    r'\{\\color\{black\}\(\\nameref\*\{\1\}\)\}\}')
# A width measurement contains no visible If. Only ignore the literal prefix being measured.
_MEASURE = re.compile(r'\\settowidth\{\\hangindent\}\{(?:\\textbf\{\([a-z]\)\}\\quad)?\\textbf\{If\} \}')
# A single source newline behaves like an ordinary space. A blank line ends the paragraph.
_GAP = re.compile(r',(?:[ \t]*\r?\n[ \t]*|[ \t]+)')


def premise_links(name, expr, names):
    """Check the two ties and preserve ordinary, breakable spaces inside and between references."""
    if re.search(r'\n[ \t]*\r?\n', expr):
        raise ValueError(name + ': paragraph break in premises')
    expr = expr.lstrip()
    labels = []
    while expr:
        named = _NAMED.match(expr)
        unit = named or _PLAIN.match(expr)
        if not unit:
            raise ValueError(name + ': use an unboxed link with the number tied to the automatic name')
        label = unit[1]
        if bool(named) != (label in names):
            raise ValueError(name + ': inconsistent title for ' + label)
        labels.append(label)
        tail = expr[unit.end():]
        if tail == ',~':
            return labels
        gap = _GAP.match(tail)
        if not gap:
            raise ValueError(name + ': use ordinary spaces between items and a tie before then')
        expr = tail[gap.end():]
    raise ValueError(name + ': missing premise or final nonbreaking space')


def check_prefixes(tex):
    """Validate visible A/D markers and numbered links, including the sources table and proofs."""
    entries = list(re.finditer(
        r'\\refstepcounter\{(logicentry|condition)\}\s*\\label\{(s[gd]:[\w:.-]+)\}', tex))
    marker = re.compile(r'\\textbf\{([A-Za-z]?)\\(arabic\{logicentry\}|thecondition)\}')
    explicit = marker.search(tex) is not None
    kinds = {}
    for i, entry in enumerate(entries):
        counter, label = entry.groups()
        stop = entries[i+1].start() if i+1 < len(entries) else len(tex)
        head = tex[entry.end():stop].split(r'\end{list}', 1)[0]
        kinds[label] = 'D' if label.startswith('sd:') and entry_role(head, label) == 'Define' else 'A'
        number = 'thecondition' if counter == 'condition' else 'arabic{logicentry}'
        if explicit and marker.findall(head) != [(kinds[label], number)]:
            raise ValueError('wrong number or prefix at ' + label)
    # Links displaying mathematical symbols instead of entry numbers are unaffected.
    for target, prefix, key in re.findall(
            r'\\hyperref\[([\w:.-]+)\]\{([A-Za-z]?)\\ref\*?\{(s[gd]:[\w:.-]+)\}', tex):
        if key != target or prefix not in ('A', 'D') or (entries and kinds.get(key) != prefix):
            raise ValueError('incorrect link or A/D prefix for ' + target)


def check_rows(tex, manifest, *, aux=None):
    """Check each physical row, then expand common and local references.

    A list is the original flat format. A mapping adds ordered groups and
    per-clause references. The independent premises list is always required.
    """
    if r'\documentclass{theorynote}' in tex:
        from check_note import audit_note
        if not isinstance(manifest, dict):
            raise ValueError('theorynote needs a clause and symbol manifest')
        note = audit_note(tex, manifest, aux=aux)
        return {name: c['premises'] for name, c in note.clauses.items()}
    tex = re.sub(r'(?<!\\)%[^\n]*','',tex)
    check_prefixes(tex)
    grouped = isinstance(manifest, dict)
    names = {}
    if grouped:
        if not isinstance(manifest.get('groups'),list) or not isinstance(manifest.get('clauses'),list):
            raise ValueError('manifest: expected groups and clauses arrays')
        for group in manifest['groups']:
            if not isinstance(group,dict) or not isinstance(group.get('key'),str):
                raise ValueError('manifest: invalid assumption group')
            check_keys(group['key'],group.get('members'))
        members, positions = group_index(tex, manifest['groups'], names=names)
        if aux is not None:
            check_aux_names(aux, names)
        manifest = manifest['clauses']
    elif re.search(r'\\(?:begin|end)\s*\{assumption\*?\}', tex):
        raise ValueError('assumption environments require a grouped manifest')
    if not isinstance(manifest,list):
        raise ValueError('manifest: expected a clause array')
    seen = set()
    result = {}
    def offset(label):
        hits = list(re.finditer(r'\\label(?:\[[^]]+\])?\{' + re.escape(label) + r'\}', tex))
        if len(hits) != 1:
            raise ValueError('missing or duplicate label ' + label)
        return hits[0].start()
    for item in manifest:
        if (not isinstance(item,dict) or not isinstance(item.get('name'),str)
                or not item['name'] or not isinstance(item.get('premises'),list)
                or not isinstance(item.get('unconditional',False),bool)):
            raise ValueError('manifest: invalid clause name, premises or unconditional flag')
        name = item['name']
        if name in seen:
            raise ValueError('duplicate clause ' + name)
        seen.add(name)
        refs, printed = [], []
        spans = item.get('rows', [[item.get('start'),item.get('end')]])
        if not isinstance(spans,list) or not spans or not all(
                isinstance(pair,(list,tuple)) and len(pair)==2 and
                all(isinstance(s,str) and s for s in pair) for pair in spans):
            raise ValueError(name + ': expected nonempty start and end label pairs')
        for first,last in spans:
            a,b = offset(first),offset(last)
            if a >= b:
                raise ValueError('reversed clause ' + name)
            part = _MEASURE.sub(lambda m: ' ' * len(m[0]), tex[a:b])
            lines = re.findall(r'\\textbf\{If\}(.*?)\\textbf\{then\}',part,re.S)
            if not item['premises'] and item.get('unconditional') and not lines:
                if r'\textbf{Then}' not in part:
                    raise ValueError(name + ': missing conclusion')
                continue
            if (len(lines) != 1 or part.count(r'\textbf{If}') != 1
                    or part.count(r'\textbf{then}') != 1):
                raise ValueError('expected one explicit If paragraph in ' + name)
            expr = lines[0]
            if names:
                local = premise_links(name, expr, names)
            else:
                # The flat, ungrouped notation predates the title convention.
                if not re.fullmatch(r'[\s,~]*', _PLAIN.sub('',expr)):
                    raise ValueError(name + ': check the A links and their targets')
                local = _PLAIN.findall(expr)
            if not local:
                raise ValueError(name + ': missing premises')
            indices = []
            for label in local:
                where = a + part.index(lines[0])
                indices.append(offset(label))
                if indices[-1] >= where:
                    raise ValueError(name + ': premature reference to ' + label)
                printed.append(label[3:])
                if grouped:
                    if label not in members:
                        raise ValueError(name + ': unregistered A label ' + label)
                    for key in members[label]:
                        if positions['sd:'+key] >= where:
                            raise ValueError(name + ': premature group member ' + key)
                        refs.append(key)
                else:
                    if not label.startswith('sd:'):
                        raise ValueError(name + ': group requires a group manifest')
                    refs.append(label[3:])
            if grouped and indices != sorted(indices):
                raise ValueError(name + ': premise order')
        if grouped:
            compare(name+' visible',printed,item['references'])
        compare(name,refs,item['premises'])
        result[name]=refs
    if not result:
        raise ValueError('no conclusions in manifest')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tex',type=Path)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--aux', type=Path, help='compiled LaTeX labels for checking automatic titles')
    args = parser.parse_args()
    try:
        rows=check_rows(args.tex.read_text(encoding='utf-8-sig'), load_json(args.manifest),
                        aux=args.aux.read_text(encoding='utf-8-sig') if args.aux else None)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        parser.error(f"{args.tex} ({args.manifest}): {exc}")
    print(f'PASS {len(rows)} clauses, {sum(map(len,rows.values()))} expanded A references')
