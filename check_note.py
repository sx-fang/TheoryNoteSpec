"""Static checks for the theorynote v1 source language. No TeX execution.

The manifest is an independent review of the hypotheses, never inferred from
the printed list. Restrictions on notation are deliberate. Reject unfamiliar
syntax rather than guess how arbitrary TeX expands. This is not a proof checker.
"""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

from audit_report import check_audit
from check_delimiters import check_sizes, unsized
from check_proof_language import INDICES, MATH, approved_terms, result_catalogue, table
from check_reading_guide import check_guide, template
from note_manifest import load_json, validate_manifest

HOME = Path(__file__).resolve().parent
CLASS = r"\documentclass{theorynote}"
RESULTS = {"theorem", "corollary", "lemma", "proposition", "counterexample"}
TITLES = {"section", "subsection", "subsubsection"}
PREMISE_ROLES = {"Let", "ForLet", "Suppose"}
ENTRY_ROLES = PREMISE_ROLES | {"Define"}
INFERENCES = {"ProofBy", "ProofByDisplay", "ProofSince", "ProofSinceDisplay"}
ARGS = {
    "section": 1, "subsection": 1, "subsubsection": 1, "Source": 7, "Book": 2,
    "Let": 2, "Suppose": 2, "Define": 2, "Premises": 1, "Conclusion": 1, "Then": 1,
    "ResultPart": 1, "SharedPremises": 1, "SupplementaryResults": 0, "Proofs": 0, "MainProofs": 0,
    "SupplementaryProofs": 0, "ProofPart": 1, "Step": 0, "ProofLine": 2,
    "ForLet": 3, "ProofForLet": 2, "ProofDisplay": 1, "ProofAligned": 1, "FormulaPart": 2,
    **dict.fromkeys(INFERENCES, 2),
}
PROOF_LINES = {"ProofDisplay", "ProofAligned", "ProofLine", "ProofForLet"}
KEY = r"[A-Za-z][A-Za-z0-9_-]*"
ATOM = r"(?:\\math(?:bb|cal|sf|scr|frak)\{[A-Za-z]\}|\\[A-Za-z]+|[A-Za-z])"
GREEK = set("alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa "
            "lambda mu nu xi pi rho sigma tau upsilon phi varphi chi psi omega Gamma Delta "
            "Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega ell".split())
OPERATORS = (MATH - GREEK) | set("subsetneq supsetneq sqrt geq leq lbrace rbrace liminf "
    "longmapsto mapsto colon wedge vee rightarrow Rightarrow iff implies infty ldots "
    "dotsc dotsb dotsm neg bigcup bigcap cdots lVert rVert textstyle mathord vert Vert "
    "langle rangle mid left right mathop limits nolimits".split())
PRIMITIVES = {r"\mathbb{R}"}
# A registered name can contain a braced accent, as in It\^{o}.
# Each argument still has to match its key or catalogue entry exactly.
REF_VALUE = r"(?:[^{}]|\\\^\{[A-Za-z]\})*"
REF = re.compile(r"\\(EntryRef|ResultRef|PartRef|StepRef|EqRef|Basis)"
                 r"((?:\{" + REF_VALUE + r"\}){1,3})")
TERM = re.compile(r"\\(Term|CClass)\{("+KEY+r")\}\{([^{}]+)\}")
FINITE_ORDER = "k-times continuously differentiable"
DERIVATIVES = {"differentiable", "continuously differentiable", FINITE_ORDER, "smooth"}
ORDER = r"(?:[1-9][0-9]*|[a-zA-Z])"
NAMES = ATOM + r"(?:\s*,\s*" + ATOM + r")*"
VARIABLES = r"(" + NAMES + r"|\(\s*" + NAMES + r"\s*\))"
MAP_HEAD = re.compile(r"\s*" + VARIABLES + r"\s*\\(?:long)?mapsto\b")
BINDER = re.compile(r"\\(?:forall|exists)\b!?\s*" + VARIABLES + r"\s*\\(?:in|subseteq)\b")
FAMILY_SUBJECT = re.compile(r"\(\s*(" + ATOM + r")\s*_\s*(?:\{\s*(" + NAMES +
                            r")\s*\}|(" + ATOM + r"))\s*\)")
FAMILY_INDEX = re.compile(r"\s*_\s*\{\s*" + VARIABLES + r"\s*\\in\b")
FOR_INDEX = re.compile(r"\s*" + VARIABLES + r"\s*\\in\b")
# A direct family name can use scripts in either order or function arguments.
FAMILY_NAME = re.compile(r"(" + ATOM + r")((?:\s*(?:[_^]\s*(?:" + ATOM +
                         r"|\{\s*" + NAMES + r"\s*\})|\(\s*" + NAMES + r"\s*\)))+)")
INDEX = re.compile(r"\\(?:lim|limsup|liminf|sum|prod|sup|inf|min|max|bigcap|bigcup)_\{"
                   r"\s*("+NAMES+r")\s*(?:\\(?:to|in|ge|le)\b|[=<>])")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clean(text):
    return re.sub(r"(?<!\\)%[^\n]*", "", text).strip()


def key(name):
    require(re.fullmatch(KEY, name), f"invalid label {name!r}")
    return name


def title(text):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,'-]{0,99}", text), f"check title {text!r}")
    require(not re.search(r"\b(?:if|then|let|suppose|assume|since|suitable|sufficiently|enough|"
                          r"as above|under the same assumptions|etc)\b", text, re.I),
            "do not put conditions or assertions in titles")


def argument(s, pos, opening="{"):
    """Read braces, respecting escaped braces and grouped optional arguments."""
    levels = ["}" if opening == "{" else "]"]
    require(s.startswith(opening, pos), f"expected {opening} at {s[pos:pos+50]!r}")
    i = pos + 1
    while i < len(s):
        if s[i] == "\\":
            i += 2
            continue
        if s[i] == "{":
            levels.append("}")
        elif s[i] == levels[-1]:
            levels.pop()
            if not levels:
                return s[pos+1:i].strip(), i + 1
        i += 1
    raise ValueError(f"unclosed argument at {s[pos:pos+40]!r}")


@dataclass
class Call:
    name: str
    args: list[str]
    option: str = ""
    offset: int = 0
    end: int = 0


def parse(s, *, first_line=1):
    previous = 0
    try:
        for call in parse_calls(s):
            previous = call.end
            yield call
    except ValueError as exc:
        pos = re.compile(r"\s*").match(s, previous).end()
        line = first_line + s.count("\n", 0, pos)
        raise ValueError(f"line {line}: {exc}") from exc


def parse_calls(s):
    """Only public commands are allowed between the fixed guide and document end."""
    pos = 0
    while pos < len(s):
        if s[pos].isspace():
            pos += 1
            continue
        m = re.compile(r"\\([a-zA-Z]+)\s*").match(s, pos)
        require(m, f"unexpected prose or markup: {s[pos:pos+60]!r}")
        name, pos = m[1], m.end()
        option = ""
        if name in PROOF_LINES | {"Conclusion"} and s.startswith("[", pos):
            option, pos = argument(s, pos, "[")
        if name in {"begin", "end"}:
            env, pos = argument(s, pos)
            require(env in RESULTS | {"assumption", "noteproof", "sources"}, f"unknown {env}")
            count = 0 if name == "end" or env == "sources" else (1 if env == "noteproof" else 2)
            name = name + ":" + env
        else:
            require(name in ARGS, f"unsupported command: {name}")
            count = ARGS[name]
        args = []
        for _ in range(count):
            while pos < len(s) and s[pos].isspace():
                pos += 1
            val, pos = argument(s, pos)
            args.append(val)
        yield Call(name, args, option, m.start(), pos)


def entries_by(rows, field):
    require(isinstance(rows, list), f"expected list of {field} records")
    result = {r[field]: r for r in rows}
    require(len(result) == len(rows), f"duplicate {field} in manifest")
    return result


def formula_parts(expr, where, *, declaration=False):
    """Turn explicit part boundaries into logical brackets, preserving one prefix."""
    match = re.match(r"\\FormulaParts\b\s*", expr)
    prefix, pos = argument(expr, match.end())
    pos = re.compile(r"\s*").match(expr, pos).end()
    parts, end = argument(expr, pos)
    require(end == len(expr), f"{where}: FormulaParts must enclose the whole formula")
    if prefix:
        require(not declaration, f"{where}: declare each family directly after Let")
        prefix = formula_body(prefix, where)
        require(BINDER.match(prefix) and prefix.endswith(r"\colon"),
                f"{where}: expected a shared quantifier prefix ending in a colon")
        for token in list(logical_groups(prefix))[-1][3]:
            if token[0] == r"\colon" and token.end() < len(prefix):
                tail = re.sub(r"^(?:\s|\\(?:quad\b|qquad\b|[ ,;:!]))+", "", prefix[token.end():])
                require(BINDER.match(tail), f"{where}: only quantifiers may precede the parts")
    bodies = {}
    for call in parse(parts):
        require(call.name == "FormulaPart", f"{where}: expected FormulaPart")
        letter, body = call.args
        require(letter == chr(97 + len(bodies)) and len(bodies) < 26,
                f"{where}: use consecutive part letters from a")
        require(not body.removesuffix(r"\end{cases}").rstrip().endswith((",", ";")),
                f"{where}: the class separates the parts")
        # A delimiter in one part cannot be closed by a sibling's delimiter.
        list(logical_groups(body))
        bodies[letter] = formula_body(body, where, part=True)
    require(len(bodies) >= 2, f"{where}: use at least two formula parts")
    return prefix + " " + " ".join(f"[{body}]" for body in bodies.values()), bodies


def formula_body(expr, where, *, aligned=False, part=False):
    """Check outer rows without treating matrix or cases cells as separate claims."""
    wrapper = re.match(r"\\FormulaRows\b\s*", expr)
    if wrapper:
        require(not (aligned or part), f"{where}: the surrounding command already supplies rows")
        expr, end = argument(expr, wrapper.end())
        require(end == len(wrapper.string), f"{where}: FormulaRows must enclose the entire formula")
    require(not re.search(r"\\Formula(?:Rows|Parts?)\b", expr), f"{where}: misplaced formula wrapper")

    # The class inserts one stop, inside the last branch of a terminal cases.
    final = expr.removesuffix(r"\end{cases}").rstrip()
    require(not re.search(r"(?<!\\right)(?<!\\left)\.$", final),
            f"{where}: remove the final period supplied by the class")
    stack, start, rows, substack_end = [], 0, [], 0
    for token in re.finditer(r"\\(begin|end)\{([A-Za-z*]+)\}|\\substack\b\s*|\\ClauseBreak\b|\\\\|&|\\.", expr):
        kind, env = token.groups()
        if token[0].startswith(r"\substack"):
            _, stop = argument(expr, token.end())
            substack_end = max(substack_end, stop)
        elif token[0] == r"\\" and token.start() < substack_end:
            continue
        elif kind == "begin":
            require(env in {"cases", "pmatrix", "bmatrix"},
                    f"{where}: use FormulaRows or ProofAligned instead of {env}")
            stack.append(env)
        elif kind == "end":
            require(stack and stack.pop() == env, f"{where}: unmatched end of {env}")
        elif not stack and token[0] == "&":
            require(aligned, f"{where}: only ProofAligned takes alignment marks")
        elif token[0] == r"\ClauseBreak" or (not stack and token[0] == r"\\"):
            require(not stack, f"{where}: ClauseBreak belongs between outer rows")
            require(not part or token[0] != r"\ClauseBreak", f"{where}: use ordinary breaks within a part")
            require(wrapper or aligned or part, f"{where}: use FormulaRows for a multiline formula")
            rows.append((start, token.start()))
            require(not expr[token.end():].lstrip().startswith(("[", "*")), f"{where}: custom row spacing")
            start = token.end()
    require(not stack, f"{where}: unclosed math environment")
    rows.append((start, len(expr)))
    require(not wrapper or start, f"{where}: FormulaRows needs at least two rows")
    require(not expr.endswith("&"), f"{where}: empty final alignment cell")
    check_sizes(expr, where)
    expr = unsized(expr)
    # Size commands carry no scope. Preserve row coordinates for layout.
    check_logic_rows(expr, rows, where)
    return re.sub(r"\\(?:ClauseBreak|LogicIndent)\b", " ", expr)


OPEN = {"(": ")", "[": "]", r"\{": r"\}", r"\lbrace": r"\rbrace"}
QUANTIFIERS = {r"\forall", r"\exists"}
CONNECTIVES = {r"\land", r"\lor", r"\wedge", r"\vee", r"\implies", r"\iff",
               r"\Longrightarrow", r"\Rightarrow", r"\Longleftarrow", r"\Longleftrightarrow"}
SET_HEAD = re.compile(r"\s*" + VARIABLES + r"\s*\\(?:in|subseteq|colon)\b")


def logical_groups(expr, *, split_cells=False):
    """Yield each visible group with just its own tokens. TeX braces are invisible."""
    stack = [("", 0, [])]
    for token in re.finditer(r"\\[A-Za-z]+|\\.|[][(),|=<>&]", expr):
        mark = token[0]
        # A cases/matrix cell is a separate formula for layout review only.
        # Never split binding ranges at line breaks or alignment marks.
        if split_cells and mark == r"\begin":
            stack.append((mark, token.end(), []))
        elif split_cells and stack[-1][0] == r"\begin" and mark in {"&", r"\\", r"\end"}:
            opening, start, inside = stack.pop()
            yield opening, start, token.start(), inside
            if mark != r"\end":
                stack.append((opening, token.end(), []))
        elif mark in OPEN:
            stack.append((mark, token.end(), []))
        elif mark in OPEN.values():
            require(len(stack) > 1, f"unmatched delimiter {mark}")
            opening, start, inside = stack.pop()
            # The brackets of a half-open interval can have different shapes.
            interval = (opening in "([" and mark in ")]" and
                        any(t[0] == "," for t in inside) and
                        not any(t[0] in QUANTIFIERS for t in inside))
            require(OPEN.get(opening) == mark or interval, "mismatched logical delimiters")
            yield opening, start, token.start(), inside
        elif mark != "&":
            stack[-1][2].append(token)
    require(len(stack) == 1, "unclosed logical delimiter")
    yield "", 0, len(expr), stack[0][2]


ARROWS = {r"\implies", r"\Longrightarrow", r"\Rightarrow", r"\Longleftarrow",
          r"\Longleftrightarrow", r"\iff", r"\longleftrightarrow"}
AND = {r"\land", r"\wedge"}
OR = {r"\lor", r"\vee"}
ROW_PREFIX = re.compile(r"\s*&?\s*((?:\\LogicIndent\b\s*)*)")


def check_logic_rows(expr, rows, where):
    """Check visible grouping independently of line breaks and indentation."""
    levels = {}
    for start, stop in rows:
        lead = ROW_PREFIX.match(expr, start, stop)
        level = lead[1].count(r"\LogicIndent")
        body = expr[lead.end():stop]
        require((start or not level) and r"\LogicIndent" not in body,
                f"{where}: LogicIndent belongs at the start of a continuation")
        visible = strip_layout(body).replace("{}", "").strip()
        require(visible, f"{where}: empty formula row")
        require(not re.search(r"\\(?:land|lor|wedge|vee)$", visible),
                f"{where}: break before the connective")
        levels[lead.end()] = level

    for _, start, _, tokens in logical_groups(expr, split_cells=True):
        signs = {t[0] for t in tokens}
        if not signs & (AND | OR):
            continue
        require(not signs & ARROWS and not (signs & AND and signs & OR),
                f"{where}: use visible brackets to group mixed connectives")
        # A prefix before all operands may bind one shared witness. A binder
        # inside a later operand must stay inside that operand's brackets.
        first = next(t for t in tokens if t[0] in AND | OR)
        prefix_end = max((t.end() for t in tokens if t[0] == r"\colon" and t.start() < first.start()),
                         default=start)
        indents = set()
        # Compare the first operand too if it begins a row of its own.
        for pos, level in levels.items():
            if prefix_end <= pos < first.start() and not strip_layout(expr[prefix_end:pos]):
                indents.add(level)
        for t in tokens:
            if t[0] in AND | OR:
                if t.start() in levels:
                    indents.add(levels[t.start()])
            elif t.start() > first.start() and t[0] in QUANTIFIERS:
                raise ValueError(f"{where}: bracket the independently quantified operand")
        require(len(indents) <= 1, f"{where}: align connectives at the same logical level")


RELATION = re.compile(
    r"[=<>]|\\(?:in|notin|ne|neq|leq?|geq?|prec|succ|preceq|succeq|sim|approx|equiv|"
    r"subset(?:eq|neq)?|supset(?:eq|neq)?|models|perp|to|xrightarrow|longrightarrow|"
    r"land|lor|wedge|vee|iff|implies|Longrightarrow|Rightarrow|Longleftarrow|"
    r"Longleftrightarrow|longleftrightarrow)\b")


def check_inference(expr, where, *, predicate=False, fact=False, reasoned=False):
    """Reject malformed proof steps. Establishing truth needs a mathematical review."""
    for opening, _, _, tokens in logical_groups(expr):
        require(sum(t[0] in ARROWS for t in tokens) <= 1,
                f"{where}: separate successive implications or bracket their logical scopes")
        if fact and not opening:
            require(not any(t[0] in QUANTIFIERS | ARROWS for t in tokens),
                    f"{where}: bracket a quantified or conditional Since fact")
        if (fact or reasoned) and not opening:
            # Ignore commas in matrix cells, cases, indices and binders.
            binders = [m.span() for m in BINDER.finditer(expr)]
            environments = 0
            for t in tokens:
                if t[0] == r"\begin":
                    environments += 1
                elif t[0] == r"\end":
                    environments -= 1
                if environments or t[0] != "," or any(a <= t.start() < b for a, b in binders):
                    continue
                left, right = expr[:t.start()], expr[t.end():]
                if left.count("{") == left.count("}"):
                    require(not (RELATION.search(left) and RELATION.search(right)),
                            f"{where}: use a connective or split the inference")
    body = strip_layout(expr)
    require(body and not body.endswith((",", ";", ":")) and not re.search(r":\s*=", body)
            and not RELATION.match(body) and not re.search(r"(?:" + RELATION.pattern + r")$", body),
            f"{where}: expected a complete assertion without final punctuation")
    # Accept relations, registered predicates and predicate applications. A
    # bare object, a label or an isolated numerical expression gives no reason.
    require(predicate or RELATION.search(body) or re.search(ATOM + r"\s*\(", body),
            f"{where}: expected a mathematical proposition")


def binding_ranges(expr, strict):
    """A binder covers its declaration and body, excluding its own domain."""
    bound = {}

    def bind(head, start, stop):
        for symbol in re.findall(ATOM, head[1]):
            bound.setdefault(symbol, []).extend([(head.start(), head.end()), (start, stop)])

    for opening, start, end, tokens in logical_groups(expr):
        # Bind only a parenthesized map's own arguments. Neither a fixed
        # parameter nor the point following the closing parenthesis is local.
        if opening == "(" and (head := MAP_HEAD.match(expr, start, end)):
            names = re.findall(ATOM, head[1])
            require(len(names) == len(set(names)) and expr[head.end():end].strip(),
                    "expected distinct map arguments and a nonempty image")
            require(not any(t.start() >= head.end() and t[0] in
                            CONNECTIVES | {r"\mapsto", r"\longmapsto", ","} for t in tokens),
                    "close the map before the next assertion")
            bind(head, head.end(), end)
        # In (x_i)_{i\in I} the suffix binds i only in the preceding
        # parentheses. Its domain and the following type remain outside.
        if opening == "(" and (index := FAMILY_INDEX.match(expr, end + 1)):
            bind(index, start, end)
        if opening in {r"\{", r"\lbrace"}:
            bar = next((t for t in tokens if t[0] in {r"\mid", "|"}), None)
            if bar:
                # Both a predicate set and the image of a set bind a local name.
                if head := SET_HEAD.match(expr, start, bar.start()):
                    bind(head, bar.end(), end)
                elif head := SET_HEAD.match(expr, bar.end(), end):
                    bind(head, start, bar.start())
        for i, token in enumerate(tokens):
            if index := INDEX.match(expr, token.start(), end):
                bind(index, index.end(), end)
            if token[0] not in QUANTIFIERS:
                continue
            head = BINDER.match(expr, token.start(), end)
            if not head:
                require(not strict, f"use an explicit quantified domain: {expr[token.start():end][:80]}")
                continue
            # A later variable's domain may depend on a preceding variable in
            # the same prefix. A colon inside a nested group cannot close it.
            split = next((t for t in tokens[i+1:] if t[0] in QUANTIFIERS | CONNECTIVES | {r"\colon"}), None)
            if not split or split[0] in CONNECTIVES:
                require(not strict, "quantifier needs a domain and a colon in its own group")
                continue
            domain = expr[head.end():split.start()].strip()
            if split[0] in QUANTIFIERS:
                domain = domain.removesuffix(",").rstrip()
            if strict:
                require(domain and expr[split.end():end].strip(), "empty quantifier domain or body")
                require(not re.match(r"\s*" + ATOM + r"\s*,", domain),
                        "ambiguous restricted quantifier")
            bind(head, split.start(), end)
    return bound


def declaration_tokens(expr):
    """Commas in X_{i,j}, intervals and argument lists do not split declarations."""
    scripts = [(m.end(), argument(expr, m.end())[1]) for m in re.finditer(r"[_^]\s*(?=\{)", expr)]
    return [t for t in list(logical_groups(expr))[-1][3]
            if not any(a <= t.start() < b for a, b in scripts)]


CONDITIONS = CONNECTIVES | {"=", "<", ">", r"\le", r"\leq", r"\ge", r"\geq",
                            r"\ne", r"\notin", r"\equiv", r"\approx", r"\neg"}


def family_indices(expr, where):
    """Read the For header left to right. Only earlier indices bind in a domain."""
    require(not re.search(r"\\Formula|\\\\|\\ClauseBreak\b", expr),
            f"{where}: use one index header")
    expr = normalize_math(strip_layout(formula_body(expr, where)))
    tokens = declaration_tokens(expr)
    local, external = set(), set()
    pos = 0
    while True:
        head = FOR_INDEX.match(expr, pos)
        require(head, f"{where}: expected an index or tuple and its domain after For")
        names = re.findall(ATOM, head[1])
        require(all(v.isalpha() or v[1:] in GREEK for v in names),
                f"{where}: invalid index name")
        require(len(set(names)) == len(names) and not local.intersection(names),
                f"{where}: duplicate index")
        comma = next((t for t in tokens if t.start() >= head.end() and t[0] == ","), None)
        domain = expr[head.end():comma.start() if comma else len(expr)].strip()
        invalid = CONDITIONS | QUANTIFIERS | {r"\in", r"\subseteq", r"\colon", "|", r"\mid"}
        require(domain and not domain.endswith((":", ";")) and
                not any(t[0] in invalid for t in declaration_tokens(domain)),
                f"{where}: expected an index domain without extra conditions")
        external.update(math_symbols(domain, True) - local)
        require(not external.intersection(names), f"{where}: circular or forward index dependency")
        local.update(names)
        if not comma:
            return local, external
        pos = comma.end()


def declaration_heads(expr, where, indices=frozenset(), *, fixed=None):
    """Read typed subjects, excluding local indices and symbols in the type."""
    expr = normalize_math(strip_layout(expr))
    tokens = declaration_tokens(expr)
    require(not any(t[0] in QUANTIFIERS for t in tokens),
            f"{where}: Let needs a named object or family, not a quantified clause")
    require(not any(t[0] in CONDITIONS for t in tokens), f"{where}: move independent conditions to Suppose")
    names = set()
    pos = 0
    while pos < len(expr):
        family = FAMILY_SUBJECT.match(expr, pos)
        if family:
            index = FAMILY_INDEX.match(expr, family.end())
            ids = re.findall(ATOM, family[2] or family[3])
            require(index and re.findall(ATOM, index[1]) == ids and len(set(ids)) == len(ids)
                    and family[1] not in ids and not indices,
                    f"{where}: missing or mismatched family index")
            # Skip the membership marker in the index, including nested
            # braces in its domain, before reading the type of the family.
            _, pos = argument(expr, expr.index("{", family.end()))
            require(expr[index.end():pos-1].strip(), f"{where}: empty index domain")
        marker = next((t for t in tokens if t.start() >= pos and t[0] in
                       {r"\in", r"\subseteq", r"\colon", r"\Term", r"\text"}), None)
        require(marker, f"{where}: give each new object a type or domain")
        if family:
            require(not expr[pos:marker.start()].strip(), f"{where}: unexpected family suffix")
        subject = family[1] if family else expr[pos:marker.start()].strip()
        if indices:
            if subject.startswith("(") and subject.endswith(")"):
                subject = subject[1:-1].strip()
            # Match an entire name at a time. The commas in x_{i,j} and
            # x(i,j) belong to one subject, those in x_i, y_i separate two.
            while True:
                item = FAMILY_NAME.match(subject)
                require(item and indices <= set(re.findall(ATOM, item[2])),
                        f"{where}: each declared family must carry all For indices")
                names.add(item[1])
                rest = subject[item.end():].lstrip()
                if not rest:
                    break
                require(rest.startswith(","), f"{where}: expected a list of family names")
                subject = rest[1:].lstrip()
        elif re.fullmatch(VARIABLES, subject):
            names.update(re.findall(ATOM, subject))
        else:
            cuts = [t.start() for t in declaration_tokens(subject) if t[0] == ","]
            for left, right in zip([0]+[i+1 for i in cuts], cuts+[len(subject)]):
                item = subject[left:right].strip()
                head = re.match(ATOM + r"(?=\s*[_^(]|\Z)", item)
                require(head, f"{where}: expected a declaration subject")
                names.add((fixed or {}).get(numeric_name(item), head[0]))
        comma = next((t for t in tokens if t.start() >= marker.end() and t[0] == ","), None)
        domain = expr[marker.end():comma.start() if comma else len(expr)].strip()
        require(domain and (marker[0] != r"\colon" or r"\to" in domain),
                f"{where}: missing type or codomain")
        if not comma:
            break
        pos = re.compile(r"\s*").match(expr, comma.end()).end()
        require(pos < len(expr), f"{where}: missing declaration after comma")
    require(names, f"{where}: empty declaration")
    return names


def strip_layout(expr):
    return re.sub(r"\\(?:quad|qquad|ClauseBreak|LogicIndent)\b|\\[\\ ,;:!]|&", " ", expr).strip()


def normalize_math(expr):
    """Normalize only single-token math arguments. Never join TeX control words."""
    expr = re.sub(r"\\mathrm\s+d(?![a-zA-Z])", r"\\mathrm{d}", expr)
    expr = re.sub(r"(\\math(?:bb|cal|frak|sf|scr))\s*\{\s*(?:\{\s*([a-zA-Z])\s*\}|([a-zA-Z]))\s*\}",
                  lambda m: m[1]+"{"+(m[2] or m[3])+"}", expr)
    # Remove redundant grouping only inside a script. In particular,
    # {i,j}, {ij}, {10} and a following token have different meanings.
    while True:
        expr, count = re.subn(r"([_^])\s*\{\s*\{\s*(" + ATOM + r"|\d+)\s*\}\s*\}",
                              r"\1{\2}", expr)
        if not count:
            break
    return re.sub(r"([_^])\s*\{\s*(" + ATOM + r"|\d+)\s*\}", r"\1{\2}", expr)


NUMERIC_SCRIPT = re.compile(r"\s*_\s*(?:\{(\d+)\}|(\d))")


def numeric_name(symbol):
    head = re.match(ATOM, symbol)
    if head and (suffix := NUMERIC_SCRIPT.fullmatch(symbol, head.end())):
        return (head[0], suffix[1] or suffix[2])
    return None


# Recognize the explicit measure notation in the probability rule. Keep
# integral limits, measure parameters and following operands outside the scope.
MEASURE = (r"(?:\\mathrm\{[A-Za-z]\}|" + ATOM + r")"
           r"(?:\s*_\s*(?:\{[^{}]+\}|" + ATOM + r"|\d))?"
           r"(?:\s*\^\s*\{\s*\\otimes\s*(?:" + ATOM + r"|\d+)\s*\})?")
DIFFERENTIAL = r"\\mathrm\{d\}\s*(\\[A-Za-z]+|[A-Za-z])"
INTEGRAL_TOKEN = re.compile(
    r"(?P<measure>" + MEASURE + r")\s*\(\s*(?P<variables>" + DIFFERENTIAL +
    r"(?:\s*,\s*" + DIFFERENTIAL + r")*)\s*\)|\\[A-Za-z]+|\\.|[][(){}=<>;,+\-&]")
LIMIT = re.compile(r"\s*[_^]\s*(" + ATOM + r"|\d|\{)")


def integral_ranges(expr):
    """Bind explicit differentials only to their own integral."""
    if r"\int" not in expr or r"\mathrm{d}" not in expr:
        return
    pending = [[]]
    after = 0
    for token in INTEGRAL_TOKEN.finditer(expr):
        if token.start() < after:
            continue
        mark = token[0]
        if mark == r"\int":
            after = token.end()
            while limit := LIMIT.match(expr, after):
                after = limit.end()
                if limit[1] == "{":
                    _, after = argument(expr, after - 1)
            pending[-1].append(after)
        elif token["measure"] and pending[-1]:
            start = pending[-1].pop()
            variables = re.findall(DIFFERENTIAL, token["variables"])
            if all(len(v) == 1 or v[1:] in GREEK for v in variables) and expr[start:token.start()].strip():
                require(len(set(variables)) == len(variables), "duplicate integration variable")
                for var in variables:
                    yield var, (start, token.start()), token.span("variables")
        elif mark in OPEN or mark in {"{", r"\lVert", r"\lvert", r"\langle", r"\lfloor", r"\lceil"}:
            pending.append([])
        elif mark in OPEN.values() or mark in {"}", r"\rVert", r"\rvert", r"\rangle", r"\rfloor", r"\rceil"}:
            if len(pending) > 1:
                pending.pop()
        elif mark in CONDITIONS | QUANTIFIERS or mark in {",", ";", "+", "-", "&", r"\\", r"\colon"}:
            pending[-1].clear()


def symbol_sites(expr, strict, fixed=None):
    """Locate free occurrences on one common coordinate system with binders."""
    require(expr.strip(), "empty formula")
    def mask(m):
        return " " * len(m[0])

    integrals = list(integral_ranges(expr))
    expr = re.sub(r"\\mathrm\{([a-zA-Z]+)\}",
                  lambda m: mask(m) if m[1] in INDICES or len(m[1]) == 1 else m[0], expr)
    expr = re.sub(r"\\operatorname\{(?:rank|span|pen|tr|diag|supp)\}", mask, expr)
    expr = re.sub(r"\\(?:begin|end)\{(?:cases|pmatrix|bmatrix)\}", mask, expr)
    bound = binding_ranges(expr, strict)
    for name, body, differential in integrals:
        bound.setdefault(name, []).extend([body, differential])
    sites = {}
    for m in re.finditer(r"\\[^A-Za-z]|\\math(?:bb|cal|scr|sf|frak)\{[A-Za-z]\}|"
                         r"\\[A-Za-z]+|[A-Za-z]+|[^\x00-\x7F]", expr):
        tok = m[0]
        if tok.startswith("\\") and len(tok) == 2 and not tok[1].isalpha():
            require(tok[1] in r",;:!| {}%_\\" or tok[1] == " ", f"unsupported escape {tok}")
            continue
        if tok.startswith("\\") and tok[1:] in OPERATORS:
            continue
        if tok.startswith("\\"):
            require(tok[1:] in GREEK or "{" in tok, f"unregistered math command {tok}")
        else:
            require(tok.isascii() and len(tok) == 1, f"unregistered text {tok!r} in formula")
        if fixed and (idx := NUMERIC_SCRIPT.match(expr, m.end())):
            tok = fixed.get((tok, idx[1] or idx[2]), tok)
        if tok not in PRIMITIVES and not any(a <= m.start() < b for a, b in bound.get(tok, ())):
            sites[m.start()] = tok
    return sites


def math_symbols(expr, strict, *, rhs_only=False):
    expr = normalize_math(strip_layout(expr))
    first = expr.index(":=") + 2 if rhs_only else 0
    return {sym for pos, sym in symbol_sites(expr, strict).items() if pos >= first}


# Explicit conventions have no free variable head. Keep their operands in
# math_symbols and recognize a convention only on the left of an assignment.
INDEXED_SET = re.compile(r"(\\math(?:bb|cal)\{[A-Z]\})\s*_\s*(?:\{([0-9])\}|([0-9]))")
CONVENTIONS = {
    r"\top": r"\^\s*(?:\{\\top\}|\\top\b)",
    r"\|\cdot\|": r"\\\|",
    "0^0": r"(?<!\d)0\s*\^\s*(?:\{0\}|0(?!\d))",
    r"\sum": r"\\sum\s*_\s*\{\s*[a-z]\s*\\in\s*\\varnothing\s*\}",
    r"\prod": r"\\prod\s*_\s*\{\s*[a-z]\s*\\in\s*\\varnothing\s*\}",
}


def notation_uses(expr):
    uses = {m[1] + "_" + (m[2] or m[3]) for m in INDEXED_SET.finditer(expr)}
    return uses | {name for name, pattern in CONVENTIONS.items() if re.search(pattern, expr)}


@dataclass(frozen=True)
class Assignment:
    start: int
    op: int
    end: int


def assignments(expr, where):
    """Find assignments in their own logical groups, preserving source order."""
    scripts = [(m.end(), argument(expr, m.end())[1])
               for m in re.finditer(r"[_^]\s*(?=\{)", expr)]
    environments = []
    for m in re.finditer(r"\\(begin|end)\{(?:cases|pmatrix|bmatrix)\}", expr):
        if m[1] == "begin":
            environments.append(m.start())
        elif environments:
            scripts.append((environments.pop(), m.end()))
    records, boundaries = [], []
    for opening, start, end, tokens in logical_groups(expr):
        separators = [t for t in tokens if t[0] in {",", r"\colon"} | CONNECTIVES
                      and not any(a <= t.start() < b for a, b in scripts)]
        for t in tokens:
            if t[0] != "=" or expr[t.start()-1:t.start()] != ":":
                continue
            op = t.start()-1
            left = max((p.end() for p in separators if p.end() <= op), default=start)
            # A closed bracketed definition can be followed by a new row
            # without an intervening comma.
            left = max([left] + [b for b in boundaries if left < b <= op])
            right = next((p.start() for p in separators if p.start() > op), end)
            while left < op and expr[left].isspace():
                left += 1
            require(left < op and expr[op+2:right].strip(), f"{where}: missing definition head or body")
            records.append(Assignment(left, op, right))
            if opening in ("[", "("):
                boundaries.append(end+1)
    records.sort(key=lambda item: item.op)
    require(len(records) == expr.count(":=") and all(a.end <= b.start for a,b in zip(records, records[1:])),
            f"{where}: nested or ambiguous assignments")
    return records


def head_positions(lhs, offset):
    """Find the head of a name, a decorated family or each component of a tuple."""
    if lhs.startswith("{") and not lhs.startswith("{}"):
        inner, end = argument(lhs, 0)
        if inner and (not lhs[end:].strip() or lhs[end:].lstrip().startswith(("(", "_", "^"))):
            yield from head_positions(inner, offset+lhs.find(inner, 1))
            return
    if lhs.startswith("("):
        end = next(stop for op, start, stop, _ in logical_groups(lhs) if op == "(" and start == 1)
        inner = lhs[1:end]
        cuts = [t.start() for t in declaration_tokens(inner) if t[0] == ","]
        if cuts and lhs[end+1:].lstrip().startswith("_"):
            return  # a projection of a tuple, not simultaneous definitions
        for start, stop in zip([0] + [p+1 for p in cuts], cuts+[len(inner)]):
            yield from head_positions(inner[start:stop], offset+1+start)
        return
    lead = re.match(r"\s*(?:\\(?:bar|hat|widehat|tilde|widetilde|overline|underline|vec|dot|ddot)\s*"
                    r"\{?\s*)?(" + ATOM + ")", lhs)
    if lead:
        yield offset + lead.start(1)


def symbol_form(expr, pos):
    """Identify accents, primes and scripts without swallowing a following atom."""
    start = pos
    head = re.compile(ATOM).match(expr, pos)
    pos = head.end()
    accent = re.search(r"\\(bar|hat|widehat|tilde|widetilde|overline|underline|vec|dot|ddot)"
                       r"\s*(\{?)\s*$", expr[:start])
    if accent and accent[2]:
        close = re.compile(r"\s*\}").match(expr, pos)
        if close:
            pos = close.end()
    primes = re.compile(r"\s*('*)").match(expr, pos)
    pos = primes.end()
    scripts = {}
    for _ in range(2):
        mark = re.compile(r"\s*([_^])\s*").match(expr, pos)
        if not mark or mark[1] in scripts:
            break
        pos = mark.end()
        if expr.startswith("{", pos):
            value, pos = argument(expr, pos)
        else:
            token = re.compile(r"\\[a-zA-Z]+|.").match(expr, pos)
            if not token:
                break
            value, pos = token[0], token.end()
        scripts[mark[1]] = re.sub(r"\s+", "", value)
    return (accent[1] if accent else "", primes[1], scripts.get("_"), scripts.get("^"))


def subscript(expr, pos):
    return symbol_form(expr, pos)[2]


def check_local_order(expr, sites, where, review):
    """Compare exact local names within a proof line, without inventing a ledger."""
    declarations = {}
    for row in assignments(expr, where):
        for pos in head_positions(expr[row.start:row.op], row.start):
            if pos in sites:
                key = sites[pos], symbol_form(expr, pos)
                declarations.setdefault(key, []).append((pos, row))
    for pos, symbol in sites.items():
        key = symbol, symbol_form(expr, pos)
        matches = declarations.get(key)
        if not matches:
            continue
        for i, (head, row) in enumerate(matches):
            if row.op < pos < row.end:
                lhs = re.sub(r"\s+", "", expr[head:row.op])
                rhs = re.sub(r"\s+", "", expr[pos:row.end])
                # A previously defined object can be extended to an
                # argument, or a limit can extend a map to a larger space.
                if ("(" in lhs and not rhs.startswith(lhs) and
                        (i or re.search(r"\\lim(?![a-zA-Z])", expr[row.op:pos]))):
                    review.add((where, symbol))
                    continue
                raise ValueError(f"{where}: recursive local definition of {symbol}")
        first = matches[0][0]
        if pos < first:
            require(re.match(r"\s*\\colon\b", expr[pos+len(symbol):]) and r"\to" in expr[pos:first],
                    f"{where}: forward reference to local symbol {symbol}")


def convention(lhs, where):
    """Only operator assignments whose operands are bound can define notation."""
    if re.fullmatch(CONVENTIONS["0^0"], lhs):
        return "0^0", ()
    if m := re.fullmatch(r"([a-z])\s*" + CONVENTIONS[r"\top"] + r"\s*([a-z])", lhs):
        return r"\top", (m.start(1), m.start(2))
    if m := re.fullmatch(r"\\\|\s*([a-z])\s*\\\|", lhs):
        return r"\|\cdot\|", (m.start(1),)
    if m := re.fullmatch(r"(\\sum|\\prod)\s*_\s*\{\s*([a-z])\s*\\in\s*\\varnothing\s*\}"
                         r"\s*([a-z])\s*\(\s*\2\s*\)", lhs):
        require(m[2] != m[3], f"{where}: shadowed operand")
        return m[1], (m.start(3),)
    return None


def indexed_dependency(expr, row, use, index, target, known, branches):
    """Recognize structural recursion only. Bounds and termination need review."""
    if target is None:
        return None in known and index is not None
    if target == index:
        # Componentwise extension of an operator already defined on scalars.
        # The operand, not the operator's own index, gains a bound index.
        operand = re.search(r"\s([A-Za-z])\s*\(", expr[row.start:row.op])
        return bool(known and operand and re.search(
            r"\s" + operand[1] + r"\s*_", expr[use:row.end]) and
            re.search(r"\)\s*_\s*\{[^{}]*\\in\b", expr[use:row.end]))
    if target in known:
        return True
    if known and index and re.search(r"[a-zA-Z]\s*[+-]", target + " " + index):
        return True
    # Indexed collections: the enclosing tuple ranges over components
    # explicitly specified in the same definition.
    if len(branches) > 1 and re.search(r"\)\s*_\s*\{[^{}]*\\in\b", expr[use:row.end]):
        return "," in target and any(b and "," in b for b in branches)
    # A branch may specialize a previous multi-index family.
    if "," in target and any(k and k.split(",")[0] == target.split(",")[0]
                             and k.count(",") == target.count(",") for k in known):
        return True
    # Guarded mutual recurrences must have a separate terminal branch.
    before, after = expr[row.op:use], expr[use:row.end]
    return (r"\begin{cases}" in before and r"\end{cases}" in after
            and re.search(r"[a-zA-Z][+-]", target) and
            any(b and "," in b for b in branches))


def definition_heads(expr, sites, where, existing, requested, review=None):
    """Derive introductions from LHS positions before consulting the symbol ledger.

    A literal operator convention may be registered separately. Ordinary
    subscripted families still share a base symbol. Neither choice makes
    a symbol occurring only in an argument, domain or RHS a declaration.
    """
    records = assignments(expr, where)
    heads, conventions = {}, {}
    explicit = bool(requested & CONVENTIONS.keys() or re.search(CONVENTIONS["0^0"] + r"\s*:=", expr))
    for row in records:
        lhs = expr[row.start:row.op].rstrip()
        special = convention(lhs, where)
        require(not re.fullmatch(ATOM, lhs) or row.start in sites,
                f"{where}: empty, bound or reserved head {lhs}")
        require(not re.match(ATOM + r"\s*(?:[+\-=<>]|\\(?:times|cdot|in)\b)", lhs)
                and (not lhs[0].isdigit() or special), f"{where}: invalid definition head {lhs}")
        if special and explicit:
            name, args = special
            require(all(row.start+i not in sites for i in args), f"{where}: unbound operand of {name}")
            require(name not in conventions, f"{where}: repeated head {name}")
            conventions[name] = row
            continue
        if m := INDEXED_SET.fullmatch(lhs):
            name = m[1] + "_" + (m[2] or m[3])
            if explicit or name in requested:
                require(name not in conventions, f"{where}: repeated head {name}")
                conventions[name] = row
        for pos in head_positions(lhs, row.start):
            name = sites.get(pos)
            if name is None:
                continue  # a bound operand or an operator, not a free declaration
            if name in existing:
                require(any(symbol_form(expr, pos)), f"{where}: redefinition of {name}")
                continue
            heads.setdefault(name, []).append((pos, row))

    for row in records:
        rhs = expr[row.op+2:row.end]
        for name in notation_uses(rhs) & conventions.keys():
            require(conventions[name].op < row.op, f"{where}: recursive or forward reference to {name}")

    for name, definitions in heads.items():
        declared = {pos for pos, _ in definitions}
        branches = [subscript(expr, pos) for pos, _ in definitions]
        known = set()
        for pos, row in definitions:
            index = subscript(expr, pos)
            lhs = expr[row.start:row.op].strip()
            require(not (known and (lhs == name or (index and index.isdigit() and index in known))),
                    f"{where}: repeated definition of {name}")
            # A family can have a terminal or initial value and then a
            # shifted recurrence. Its current branch cannot use itself.
            for use, token in sites.items():
                if token != name or use in declared:
                    continue
                if use < definitions[0][0]:
                    signature = re.match(r"\s*\\colon\b", expr[use+len(name):])
                    owner = next((a for a in records if a.op < use < a.end), None)
                    if owner and indexed_dependency(expr, owner, use, None, subscript(expr, use),
                                                    set(), branches):
                        if review is not None:
                            review.add((where, name))
                        continue
                    require(not owner and signature and r"\to" in expr[use:definitions[0][0]],
                            f"{where}: forward reference to {name}")
                if row.op < use and (use < row.end or len(records) == 1):
                    target = subscript(expr, use)
                    require(len(definitions) > 1 and indexed_dependency(
                            expr, row, use, index, target, known, branches),
                            f"{where}: recursive or forward reference to {name} in {lhs}")
                    if review is not None and (target not in known or target == index):
                        review.add((where, name))
            known.add(index)
    return set(heads) | set(conventions)


def derivative_predicate(match, term, where):
    """Keep mathematical arguments visible to the dependency checker."""
    expr, phrase = match.string, match[3]
    order = ""
    if term == FINITE_ORDER:
        m = re.fullmatch(r"(?:is|are) \\\((" + ORDER + r")\\\)-times continuously differentiable", phrase)
        require(m, f"{where}: give a positive integer order or an order variable")
        order = m[1]
    else:
        forms = {verb + term for verb in ("is ", "are ")}
        if term == "differentiable":
            forms.update({"is differentiable at", "are differentiable at"})
        require(phrase in forms, f"{where}: mismatched predicate for {term}")

    # Read only the current logical operand. The point belongs to the
    # surrounding formula, never to the map's own argument list.
    _, start, end, tokens = next(g for g in logical_groups(expr)
                                 if g[1] <= match.start() < g[2])
    for t in tokens:
        if t[0] in CONNECTIVES | {r"\colon", r"\mid", "|", ","}:
            if t.end() <= match.start():
                start = t.end()
            elif t.start() >= match.end():
                end = t.start()
                break
    subject = strip_layout(expr[start:match.start()])
    require(subject and not any(t[0] in {r"\mapsto", r"\longmapsto"}
                                and start <= t.start() < match.start() for t in tokens),
            f"{where}: name the map or parenthesize its argument list and image")
    point = re.sub(r"\\(?:right|[bB]igg?r)\s*$", "", strip_layout(expr[match.end():end])).strip()
    if phrase.endswith(" at"):
        require(point and not RELATION.match(point) and not point.startswith((r"\Term", r"\colon"))
                and not any(t[0] == r"\Term" and match.end() <= t.start() < end for t in tokens),
                f"{where}: missing point of differentiability")
    else:
        require(not point, f"{where}: unexpected text after {term}")
    return " " + order + " "


class Audit:
    def __init__(self, folder, manifest):
        self.folder = Path(folder)
        self.manifest = manifest
        self.terms = approved_terms(self.folder)
        self.results = result_catalogue(self.folder)
        self.books = entries_by(table(self.folder, "sources"), "source")
        self.sources, self.book_keys, self.term_use = {}, set(), {}
        self.entries, self.groups, self.symbols, self.labels = {}, {}, {}, {}
        self.premise_keys = set()
        self.fixed = {}
        self.recursions = set()
        self.review_lines = {}
        self.line = None
        self.known_heads = set()
        self.readers = {}
        self.conditions, self.order, self.scope = {}, {}, {}
        self.clauses, self.proofs, self.equations = {}, {}, {}
        self.step_labels = []
        self.proof_steps = {}
        self.shared = {}
        self.printed_count = self.star_count = 0
        self.deps, self.uses = {}, {}
        self.number = 0
        self.stage = "front"
        self.group = self.result = self.part = self.proof = None
        self.pending = None
        self.group_items = []
        self.members = []
        self.proof_rows = self.steps = self.last_part_step = 0
        self.inferences = dict.fromkeys(("Since", "By", "Then"), 0)

    def front(self, front):
        if not front:
            return
        marker = r"\section*{Sources of definitions}"
        has_table = front.startswith(marker)
        calls = list(parse(front.removeprefix(marker)))
        if has_table:
            require(calls and calls[0].name == "begin:sources", "missing sources table")
            calls = calls[1:]
        closed = not has_table
        names = []
        for c in calls:
            if c.name == "end:sources" and not closed:
                closed = True
            elif c.name == "Book" and closed:
                book, data = c.args
                require(book in self.books, f"unregistered source {book!r} in theory_sources.tsv")
                require(book not in self.book_keys and data, f"duplicate or empty bibliography entry: {book}")
                link = self.books[book].get("online", "-")
                if link.startswith("https://"):
                    suffix = r"\href{" + link.replace("#", r"\#") + "}{Online text}"
                    data = data.removesuffix(suffix).strip()
                    require(data, "an online link needs a bibliography entry")
                require("\\" not in data.replace(r"\emph", ""), "unsupported bibliography markup")
                self.book_keys.add(book)
            else:
                require(not closed and c.name == "Source", "unexpected front matter")
                tag, term, notation, book, locator, page, first = c.args
                term = term.replace(r"\(\sigma\)", "σ").replace(r"\(k\)-times ", "k-times ")
                require((term, book) in self.terms and key(tag) not in self.sources,
                        "unknown term, wrong edition or repeated key")
                row = self.terms[term, book]
                location = row["location"].split(" (PDF", 1)[0].replace("–", "--")
                match = re.fullmatch(r"Definitions? (.+), pp?\. (\d+(?:--\d+)?)", location)
                require(match, f"invalid indexed definition for {term} in {book}")
                require((locator, page) == match.groups(),
                        f"{term} in {book}: use {{{match[1]}}}{{{match[2]}}} from theory_terms.tsv")
                if notation:
                    require(notation.startswith(r"\(") and notation.endswith(r"\)"), "expected math in Notation")
                    math_symbols(notation[2:-2], False)
                self.sources[tag] = (term, key(first), book)
                names.append(term.casefold())
        require(closed and (not has_table or names) and names == sorted(set(names)),
                "sources must be unique and sorted")
        require(all(book in self.book_keys for _, _, book in self.sources.values()),
                "missing bibliography entry")

    def term(self, match, at, role):
        command, tag, phrase = match.groups()
        require(tag in self.sources, f"unknown term {tag}")
        term, first, _ = self.sources[tag]
        require(self.term_use.setdefault(tag, at) == first, f"wrong first use: {tag}")
        if command == "CClass":
            expected = {"continuously differentiable": "1", FINITE_ORDER: ORDER,
                        "smooth": r"\\infty"}
            require(term in expected and re.fullmatch(expected[term], phrase),
                    f"{at}: check derivative order against {tag}")
            domain, pos = argument(match.string, match.end())
            target, _ = argument(match.string, pos)
            require(strip_layout(domain) and strip_layout(target),
                    f"{at}: specify domain and target of the function space")
            require(not re.fullmatch(r"\[[^][]+,[^][]+\]", strip_layout(domain)),
                    f"{at}: CClass requires an open set, specify boundary conditions separately")
            # Keep the two braced arguments and order in the free-symbol audit.
            return r"\mathrm{C}^{" + phrase + "}"
        # A predicate inside a set builder still takes "is" or "are",
        # even when the containing expression declares a new object.
        declaration = role == "Let" and not any(
            opening in {r"\{", r"\lbrace"} and start <= match.start() < end
            for opening, start, end, _ in logical_groups(match.string))
        property_only = term == "Borel measurable" or term in DERIVATIVES
        require(not declaration or not property_only, f"{at}: put the property in Suppose")
        article = "an " if term[0] in "aeiou" else "a "
        if declaration:
            forms = {"be " + article + term, "be " + term + "s"}
        elif term in DERIVATIVES:
            return derivative_predicate(match, term, at)
        elif property_only:
            forms = {"is " + term, "are " + term}
        else:
            forms = {"is " + article + term, "are " + term + "s"}
        require(phrase.replace(r"\(\sigma\)", "σ") in forms, f"mismatched predicate for {tag}")
        return " "

    def formula(self, expr, where, role, active=None, *, aligned=False, indices=None, reasoned=False):
        require(not re.search(r"\(\s*(?:\*|\\ast)\s*\)", strip_layout(unsized(expr))),
                f"{where}: use * in a premise list, never a hand-written (*)")
        local, external = set(), set()
        if indices is not None:
            local, external = family_indices(indices, where)
            role = "Let"
        parts = {}
        if re.match(r"\\FormulaParts\b", expr):
            require(not aligned, f"{where}: ProofAligned already supplies its rows")
            expr, parts = formula_parts(expr, where, declaration=role == "Let")
            if role == "Define" and not self.proof:
                for letter, body in parts.items():
                    require(":=" in body, f"{where}({letter}): expected a definition")
                    self.labels[where + ":" + letter] = (self.labels[where][0] + f"({letter})", "")
        else:
            expr = formula_body(expr, where, aligned=aligned)
        fixed = self.fixed.copy()
        if role == "Let":
            if not self.proof and self.manifest is not None and not local:
                for name in self.manifest["entries"][where]["introduces"]:
                    if literal := numeric_name(normalize_math(name)):
                        require(literal not in fixed and literal[0] not in self.symbols,
                                f"{where}: duplicate or ambiguous fixed index {name}")
                        fixed[literal] = name
            subjects = set().union(*(declaration_heads(body, where, local, fixed=fixed)
                                     for body in (parts.values() or [expr])))
            require(not subjects & (local | external), f"{where}: family used in its own index header")
            expr = expr.replace(r"\text{be a set}", " ")
        expr, predicates = TERM.subn(lambda m: self.term(m, where, role), expr)
        require((":=" in expr) == (role == "Define"), f"{where}: check definition vs assertion")
        if self.proof:
            ref_only = REF.fullmatch(expr)
            if role in {"Since", "Then"} and REF.search(expr):
                require(role == "Then" and ref_only and ref_only[1] == "EqRef",
                        f"{where}: put references in By and cite a target equation only as a conclusion")
            expr = REF.sub(self.reference, expr)
            if ref_only:
                require(ref_only[1] == "EqRef" and role == "Then", "empty proof assertion")
                return
            if role in {"Since", "Then"}:
                check_inference(expr, where, predicate=bool(predicates), fact=role == "Since",
                                reasoned=reasoned)
        expr = normalize_math(strip_layout(expr))
        sites = symbol_sites(expr, not self.proof or role == "Since", fixed)
        free = (set(sites.values()) - local) | external
        if role == "Define":
            review = set()
            if self.proof:
                check_local_order(expr, sites, where, review)
            else:
                requested = set(self.manifest["entries"][where]["introduces"]) if self.manifest else set()
                heads = definition_heads(expr, sites, where, self.known_heads, requested, review)
                self.known_heads.update(heads)
            self.recursions.update(review)
            for item in review:
                if self.line is not None:
                    self.review_lines.setdefault(item, []).append(self.line)
        if role == "Let" and not self.proof:
            self.known_heads.update(subjects)
        if self.manifest is None:
            return
        free |= notation_uses(expr) & self.symbols.keys()
        if self.proof:
            # Locally chosen witnesses need a mathematical review. Reusing a
            # declared symbol still requires its own prerequisites in this part.
            active = set(self.clauses[where]["premises"])
            for sym in free & self.symbols.keys():
                missing = self.conditions[self.symbols[sym]] - active
                require(not missing, f"{where}: {sym} needs {sorted(missing)}")
            return
        # Count statement sites, not raw occurrences or proof-local names.
        for sym in free & self.symbols.keys():
            self.readers.setdefault(sym, []).append(where)
        if active is None:
            record = self.manifest["entries"][where]
            new = record["introduces"]
            if role == "Define":
                require(heads == set(new), f"{where}: check introduced symbols, "
                        f"missing from manifest {sorted(heads-set(new))}, "
                        f"not definition heads {sorted(set(new)-heads)}")
                free |= heads
            require(len(new) == len(set(new)), f"{where}: check introduced symbols for duplicates")
            require(set(new) <= free,
                    f"{where}: check introduced symbols, unrecognized heads {sorted(set(new)-free)}")
            if role == "Let":
                require(set(new) == subjects, f"{where}: Let must declare exactly the new data")
            if role == "Suppose":
                require(not new, f"{where}: declare free data with Let before Suppose")
            for sym in new:
                require(sym not in self.symbols, f"{where}: redefinition of {sym}")
            if role == "Define":
                require(new, f"{where}: a definition must introduce a symbol")
            free -= set(new)
            needs = record["needs"]
            require(len(needs) == len(set(needs)) and set(needs) <= self.conditions.keys(),
                    f"{where}: missing, cyclic or forward dependency")
            require(free <= self.symbols.keys(),
                    f"{where}: undeclared or missing dependency {sorted(free - self.symbols.keys())}")
            missing = {s: self.symbols[s] for s in sorted(free) if self.symbols[s] not in needs}
            require(not missing, f"{where}: missing dependency (symbol -> entry) {missing}")
            self.symbols.update(dict.fromkeys(new, where))
            self.fixed = fixed
            self.conditions[where] = set().union(*(self.conditions[n] for n in needs))
            if role in PREMISE_ROLES:
                self.conditions[where].add(where)
        else:
            require(free <= self.symbols.keys(), f"{where}: undeclared {sorted(free-self.symbols.keys())}")
            used = set().union(*(self.conditions[self.symbols[s]] for s in free))
            require(used <= active, f"{where}: missing conditions {sorted(used-active)}")

    def usage_lines(self):
        """Evidence for expansion and local binding, never a frequency cutoff."""
        for key, symbol in sorted(self.recursions):
            lines = self.review_lines.get((key, symbol), [])
            site = " at line " + ", ".join(map(str, lines)) if lines else ""
            yield f"Review definition {key} ({symbol}){site}: verify branch coverage and dependency order."
        yield "Statement symbols and direct uses (entry or clause keys)"
        for symbol, key in self.symbols.items():
            sites = ", ".join(self.readers.get(symbol, ())) or "-"
            yield f"{self.labels[key][0]} {key} {symbol} -> {sites}"
        yield "Declared data and clauses requiring them (expanded premises)"
        for group, record in self.groups.items():
            members = record["members"]
            data_only = all(self.entries[m] != "Suppose" for m in members)
            for m in members:
                if self.entries[m] == "Suppose":
                    continue
                clauses = [k for k, c in self.clauses.items() if m in c["premises"]]
                kind = " (data only)" if data_only else ""
                yield f"{self.labels[m][0]} {group}{kind} {m} -> {', '.join(clauses) or '-'}"

    def declare(self, c):
        name, expr = c.args[0], c.args[-1]
        if self.manifest is not None:
            require(name in self.manifest["entries"], f"{name}: missing manifest entry")
        kind = c.name
        require(kind not in PREMISE_ROLES or self.group,
                f"{name}: put {kind} inside a named assumption group")
        require(not self.result and not self.proof and key(name) not in self.entries and
                (name not in self.groups or name == self.group), f"invalid or duplicate entry {name}")
        self.entries[name] = kind
        self.order[name] = len(self.entries)
        if self.group:
            self.group_items.append(name)
        if kind in PREMISE_ROLES:
            self.members.append(name)
            if name != self.group:
                suffix = chr(96+len(self.members))
                base, group_title = self.labels[self.group]
                self.labels[name] = (base + f"({suffix})", group_title)
        else:
            self.number += 1
            self.labels[name] = ("D" + str(self.number), "")
        self.formula(expr, name, kind, indices=c.args[1] if kind == "ForLet" else None)

    def open_group(self, label, group):
        require(not self.group and not self.result and key(group) not in self.labels,
                "misplaced or duplicate assumption group")
        title(label)
        require(re.fullmatch(r"[A-Za-z]+(?:[ -][A-Za-z]+)*", label), "invalid assumption title")
        self.group, self.members, self.group_items = group, [], []
        self.number += 1
        self.labels[group] = ("A"+str(self.number), label)

    def close_group(self):
        k, members, items = self.group, self.members, self.group_items
        require(k and members and items[0] == members[0] and items[-1] == members[-1],
                "an assumption must start and end with a premise")
        require(members == [k] if len(members)==1 else k not in members, "check singleton key")
        self.groups[k] = {"key": k, "members": members}
        self.premise_keys.update(members)
        self.order[k] = self.order[members[0]]
        if members != items:
            self.groups[k]["entries"] = items
        self.group = None

    def clause(self):
        return self.result + (":" + self.part if self.part else "")

    def expand_references(self, refs):
        """Check one printed list before merging it with any other list."""
        expanded = []
        for k in refs:
            if k in self.groups:
                members = self.groups[k]["members"]
            else:
                require(k in self.premise_keys, f"{self.clause()}: not a prior A: {k}")
                members = [k]
            expanded.extend(members)
        require(expanded == sorted(set(expanded), key=self.order.__getitem__),
                f"{self.clause()}: duplicate or unordered premises")
        return expanded

    def shared_premises(self, names):
        result = self.result
        require(result not in self.shared and not self.part and self.pending is None
                and result not in self.clauses, f"{result}: put one shared list before the first part")
        refs = [key(n.strip()) for n in names.split(",")]
        self.expand_references(refs)
        self.shared[result] = refs
        self.printed_count += len(refs)

    def premises(self, names):
        clause = self.clause()
        require(self.pending is None and clause not in self.clauses, f"{clause}: second If needs a new part")
        tokens = [n.strip() for n in names.split(",")]
        shared = self.shared.get(self.result)
        if shared:
            require(self.part and tokens[0] == "*", f"{clause}: start each part's premises with *")
            tokens = tokens[1:]
            self.star_count += 1
        refs = [key(n) for n in tokens]
        expanded = self.expand_references(refs)
        self.printed_count += len(refs)
        if shared:
            # A shared member may precede or follow a local member in the
            # original declaration order. The manifest always keeps that order.
            members = self.expand_references(shared)
            require(set(members).isdisjoint(expanded), f"{clause}: repeated shared premise")
            refs = sorted(shared + refs, key=self.order.__getitem__)
            expanded = sorted(members + expanded, key=self.order.__getitem__)
        self.pending = refs, expanded

    def check_shared(self):
        """Every member common to the full clauses must be in the shared list."""
        parts = [set(c["premises"]) for k, c in self.clauses.items()
                 if k.startswith(self.result + ":")]
        require(len(parts) >= 2, f"{self.result}: shared premises need at least two parts")
        shared = set(self.expand_references(self.shared[self.result]))
        require(shared == set.intersection(*parts),
                f"{self.result}: the shared list must be the exact intersection of the parts")

    def conclusion(self, c):
        name = self.clause()
        require(name not in self.clauses and (self.pending is None) == (c.name == "Then"),
                f"{name}: expected exactly one complete implication")
        refs, expanded = self.pending or ([], [])
        if c.option:
            require(key(c.option) not in self.equations, "duplicate equation")
            self.equations[c.option] = name
        active = set(expanded)
        if self.manifest is not None:
            for a in active:
                require(self.conditions[a] <= active, f"{name}: missing prerequisites of {a}")
        self.formula(c.args[0], name, c.name, active)
        self.clauses[name] = {"name": name, "references": refs, "premises": expanded}
        if not expanded:
            self.clauses[name]["unconditional"] = True
        self.deps[name] = set()
        self.pending = None

    def statement(self, c):
        n, args = c.name, c.args
        if self.group:
            if n == "end:assumption":
                self.close_group()
            else:
                require(n in ENTRY_ROLES, "illegal item or nested frame inside an assumption")
                self.declare(c)
        elif self.result:
            if n == "ResultPart":
                require(self.pending is None and self.result not in self.clauses and
                        (not self.part or self.clause() in self.clauses), "inherited or incomplete If")
                expected = chr(ord(self.part)+1) if self.part else "a"
                require(args[0] == expected, "invalid result part order")
                self.part = expected
            elif n == "SharedPremises":
                self.shared_premises(args[0])
            elif n == "Premises":
                self.premises(args[0])
            elif n in {"Conclusion", "Then"}:
                require(n != "Then" or self.result not in self.shared,
                        f"{self.clause()}: use a conditional clause with * for shared premises")
                self.conclusion(c)
            else:
                require(n == "end:"+self.scope[self.result][0] and self.pending is None
                        and self.clause() in self.clauses, "incomplete or nested result")
                if self.result in self.shared:
                    self.check_shared()
                self.result = self.part = None
        elif n in TITLES:
            title(args[0])
        elif n in ENTRY_ROLES:
            self.declare(c)
        elif n == "begin:assumption":
            self.open_group(*args)
        elif n.startswith("begin:") and n[6:] in RESULTS:
            title(args[0])
            self.result = key(args[1])
            require(self.result not in self.scope, "duplicate result")
            self.scope[self.result] = (n[6:], self.stage)
        elif n in {"SupplementaryResults", "Proofs"}:
            require(self.scope and any(s == self.stage for _,s in self.scope.values()), "empty zone")
            require(n != "SupplementaryResults" or self.stage == "main", "invalid zone order")
            self.stage = "extra" if n == "SupplementaryResults" else "proofs"
        else:
            raise ValueError(f"unexpected {n} in {self.stage}")

    def reference(self, m):
        kind, tail = m.groups()
        args = re.findall(r"\{(" + REF_VALUE + r")\}", tail)
        require(len(args) == {"Basis": 3, "PartRef": 2}.get(kind, 1), f"invalid {kind}")
        k = args[0]
        here = self.clause()
        if kind == "Basis":
            row = self.results.get((k, args[1]))
            require(row and args[1] in self.book_keys, f"unregistered result or missing book: {k}, {args[1]}")
            require(args[2] == row["locator"],
                    f"{k} in {args[1]}: use {row['locator']!r} from theory_results.tsv")
            self.uses[k] = self.uses.get(k, 0)+1
        elif kind == "EntryRef":
            require(k in self.labels, f"undefined A/D reference: {k}")
            k = k.partition(":")[0]  # A definition part has its parent's prerequisites.
            active = set(self.clauses[here]["premises"])
            for item in self.groups.get(k, {"members":[k]})["members"]:
                if self.entries[item] in PREMISE_ROLES:
                    require(item in active, f"{here}: premise from another part: {item}")
                elif self.manifest is not None:
                    require(self.conditions[item] <= active, f"{here}: unmet conditions of {item}")
        elif kind == "StepRef":
            require(k.isdigit() and self.last_part_step < int(k) < self.steps, "invalid local step")
        elif kind == "EqRef":
            require(self.equations.get(k) == here, f"{here}: use a result reference across clauses")
        else:
            dest = ":".join(args)
            require(dest in self.clauses, f"unknown or ambiguous result: {dest}")
            self.deps[here].add(dest)
        return " "

    def justification(self, refs):
        """Parse each reference with its own arguments, including commas in titles."""
        pos = 0
        for ref in REF.finditer(refs):
            require(refs[pos:ref.start()].strip() == ("," if pos else ""),
                    "separate proof references with one comma")
            require(ref[1] != "EqRef", "the target equation cannot justify its own proof")
            self.reference(ref)
            pos = ref.end()
        require(pos and not refs[pos:].strip(), "expected a nonempty list of proof references")

    def proof_command(self, c):
        n, args = c.name, c.args
        if not self.proof:
            if n in {"MainProofs","SupplementaryProofs"}:
                expected = "proofs" if n == "MainProofs" else "proof-main"
                require(self.stage == expected, "proof division out of order")
                self.stage = "proof-main" if n=="MainProofs" else "proof-extra"
                return
            require(n == "begin:noteproof" and args[0] in self.scope, "invalid proof header")
            self.proof = self.result = args[0]
            require(self.stage == "proof-"+self.scope[self.result][1], "wrong proof division")
            require(self.proof not in self.proofs, "duplicate proof")
            self.proofs[self.proof] = []
            self.proof_rows = self.steps = self.last_part_step = 0
            return
        if n == "ProofPart":
            require(not self.part and not self.proof_rows or self.part and self.proof_rows,
                    "empty or unlabelled proof part")
            self.part = key(args[0])
            self.last_part_step, self.proof_rows = self.steps, 0
        elif n == "end:noteproof":
            require(self.proof_rows, "empty proof")
            self.proof = self.result = self.part = None
        elif n == "Step":
            self.steps += 1
            self.step_labels.append(f"step:{self.proof}:{self.steps}")
            self.proof_steps[self.proof] = self.steps
        else:
            require(n in PROOF_LINES | INFERENCES, f"unexpected {n} in proof")
            name = self.clause()
            require(name in self.clauses, "no corresponding statement for " + name)
            if not self.proof_rows:
                self.proofs[self.proof].append(name)
            self.proof_rows += 1
            role = args[0] if n == "ProofLine" else "Then"
            require(role in {"Let", "Suppose", "Define", "Then", "Case"}, "unregistered proof role")
            since = n.startswith("ProofSince")
            if since:
                require(not re.search(r"\\(?:FormulaRows|FormulaParts|ClauseBreak)\b|\\\\", args[0]),
                        f"{name}: keep the Since fact in one formula")
                require(re.sub(r"\s+", "", strip_layout(unsized(args[0]))) !=
                        re.sub(r"\s+", "", strip_layout(unsized(args[1]))),
                        f"{name}: the conclusion cannot be its own reason")
                self.formula(args[0], name, "Since")
            elif n.startswith("ProofBy"):
                self.justification(args[0])
            elif c.option:
                self.justification(c.option)
            reasoned = n in INFERENCES or bool(c.option)
            if role == "Then" and n != "ProofForLet":
                self.inferences["Since" if since else "By" if reasoned else "Then"] += 1
            self.formula(args[-1], name, role, aligned=n == "ProofAligned",
                         indices=args[0] if n == "ProofForLet" else None, reasoned=reasoned)

    def check_aux(self, aux):
        sources = re.findall(r"\\newlabel\{src:([^{}]+)\}", aux)
        require(sources == list(self.sources), "stale, missing or duplicate definition sources")
        for tag, (_, first, _) in self.sources.items():
            require(first in self.labels, f"{tag}: missing first-use entry {first}")
        shared = re.findall(r"\\newlabel\{shared:([^{}]+)\}", aux)
        anchors = re.findall(r"\\newlabel\{shared:([^{}]+)\}\{\{\(\*\)\}\{[^{}]+\}"
                             r"\{Premises\}\{([^{}]+)\}", aux)
        require(shared == list(self.shared) == [k for k, _ in anchors]
                and len({dest for _, dest in anchors}) == len(shared),
                "stale, missing, malformed or duplicate shared premise anchors")
        records = re.findall(r"\\newlabel\{tn:([^{}]+)\}\{\{([^{}]*)\}\{[^{}]*\}\{([^{}]*)\}", aux)
        require(len(records) == len(self.labels) and
                {tag:(num, label) for tag,num,label in records} == self.labels,
                "stale, missing or incorrect compiled numbers or group names")
        for result in self.scope:
            require(all(r"\newlabel{"+x+result+"}" in aux for x in ("res:", "pr:")),
                    "uncompiled result links: "+result)
        for clause in self.clauses:
            if ":" in clause:
                require(all(r"\newlabel{"+x+clause+"}" in aux for x in ("stmt:", "proofpart:")),
                        "uncompiled part links: "+clause)
        # Independent parsers may supply ordered per-proof counts. Both
        # representations come from source, never from the compiled labels.
        compiled = re.findall(r"\\newlabel\{(step:[^{}]+)\}", aux)
        expected = self.step_labels
        if self.proof_steps:
            require(all(isinstance(k, str) and re.fullmatch(KEY, k) and type(n) is int and n >= 0
                        for k, n in self.proof_steps.items()), "invalid source Step counts")
            require(sum(self.proof_steps.values()) == len(compiled), "wrong compiled Step count")
            counted = [f"step:{k}:{i}" for k, n in self.proof_steps.items() for i in range(1, n+1)]
            require(not expected or expected == counted, "inconsistent source Step records")
            expected = counted
        steps = re.findall(r"\\newlabel\{(step:[^{}]+)\}\{\{[^{}]*\}\{\d+\}\{[^{}]*\}\{([^{}]+)\}", aux)
        require(compiled == expected
                == [name for name, _ in steps] and len({dest for _, dest in steps}) == len(steps),
                "missing, stale or duplicate compiled Step labels or destinations")

    def run(self, tex, aux=None):
        spec = (self.folder / "theory_note_spec.md").read_text(encoding="utf-8-sig")
        check_guide(tex, spec)
        head, tail = tex.split(template(spec))
        require(re.fullmatch(r"\\documentclass\{theorynote\}\s*\\title\{[A-Za-z0-9 ,'-]+\}\s*"
                             r"\\begin\{document\}\s*\\maketitle\s*\\tableofcontents", clean(head)),
                "standard template check stopped before the body: "
                "use the standard class, title, and contents without local overrides")
        title(re.search(r"\\title\{([^{}]+)\}", clean(head))[1])
        if self.manifest is not None:
            validate_manifest(self.manifest)
        front, marker, body = clean(tail).partition(r"\MainStatements")
        require(marker and body.endswith(r"\end{document}"), "missing main statements or document end")
        self.front(front.strip())
        self.stage = "main"
        # Removing comments preserves newlines. Report the enclosing command
        # even when a multiline argument is normalized before parsing.
        line = tex[:len(tex)-len(tail)].count("\n") + 1
        raw = re.sub(r"(?<!\\)%[^\n]*", "", tail)
        line += raw.partition(marker)[0].count("\n")
        previous = 0
        for c in parse(body.removesuffix(r"\end{document}"), first_line=line):
            line += body.count("\n", previous, c.offset)
            self.line = line
            previous = c.offset
            try:
                if self.stage.startswith("proof"):
                    self.proof_command(c)
                else:
                    self.statement(c)
            except ValueError as exc:
                raise ValueError(f"line {line}, \\{c.name}: {exc}") from exc
        require(not self.proof and not self.group and not self.result and self.proofs
                and list(self.proofs) == list(self.scope) and
                [p for parts in self.proofs.values() for p in parts] == list(self.clauses),
                "missing, repeated or reordered results or proof parts")
        require(self.sources.keys() == self.term_use.keys(), "unused term row")
        pending = set(self.clauses)
        while pending:
            ready = {k for k in pending if not (self.deps[k] & pending)}
            require(ready, "circular proof dependencies: "+str(sorted(pending)))
            pending -= ready
        if self.manifest is not None:
            require(self.manifest["groups"] == list(self.groups.values()), "check assumption groups")
            require(list(self.manifest["entries"]) == list(self.entries), "check declaration order")
            expected = entries_by(self.manifest["clauses"], "name")
            require(list(expected) == list(self.clauses), "check clause coverage and order")
            for k,v in self.clauses.items():
                require(expected[k] == v, f"{k}: expected {expected[k]}, observed {v}")
        if aux is not None:
            self.check_aux(aux)
        return self


def audit_note(tex, manifest=None, *, folder=HOME, aux=None):
    try:
        return Audit(folder, manifest).run(tex, aux)
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError(f"missing or invalid entry in manifest or note: {exc}") from exc


def diagnose_usage(tex, manifest):
    """Compare literal premise lists with a manifest, without interpreting project macros."""
    validate_manifest(manifest, diagnostic=True)
    note = Audit(HOME, None)
    expected = manifest["clauses"]
    for group in manifest["groups"]:
        name, members = group["key"], group["members"]
        for m in members:
            note.order[m] = len(note.order)
            note.premise_keys.add(m)
        note.order[name] = note.order[members[0]]
        note.groups[name] = group

    source = clean(tex)
    require(source.count(r"\begin{document}") == source.count(r"\end{document}") == 1,
            "expected one document")
    body = source.partition(r"\begin{document}")[2].partition(r"\end{document}")[0]
    kinds = "|".join(sorted(RESULTS | {"example"}))
    result = re.compile(r"\\begin\{(" + kinds + r")\}(.*?)\\end\{\1\}", re.S)
    marker = re.compile(r"\\(SharedPremises|Premises|ResultPart|statementpart)\b\s*"
                        r"|\\Then\b|\\textbf\{Then\}")
    blocks = list(result.finditer(body))
    lists = re.compile(r"\\(?:SharedPremises|Premises)\b")
    require(sum(len(lists.findall(b[2])) for b in blocks) == len(lists.findall(body)),
            "premise list outside a supported result")
    for block in blocks:
        text = block[2].lstrip()
        # Standard result arguments, or a labelled theorem with an optional title.
        if text.startswith("["):
            _, pos = argument(text, 0, "[")
            label = re.match(r"\s*\\label\s*", text[pos:])
            require(label, "expected a labelled result")
            pos += label.end()
        else:
            _, pos = argument(text, 0)
        note.result, pos = argument(text, pos)
        require(re.fullmatch(r"[\w:-]+", note.result) and note.result not in note.scope,
                "missing or repeated result key")
        note.scope[note.result] = True
        note.part = None
        next_part = ord("a")
        for match in marker.finditer(text, pos):
            cmd = match[1]
            if cmd:
                value, stop = argument(text, match.end())
            if cmd == "SharedPremises":
                note.shared_premises(value)
                continue
            if cmd in {"ResultPart", "statementpart"}:
                require(not note.part or note.clause() in note.clauses, "part without a premise list")
                if cmd == "statementpart":
                    require(value == note.result, "part belongs to a different result")
                    value, _ = argument(text, stop)
                require(value == chr(next_part) and next_part <= ord("z"), "missing or unordered part")
                next_part += 1
                note.part = value
                continue
            name = note.clause()
            require(name not in note.clauses, f"{name}: repeated clause")
            if cmd == "Premises":
                note.premises(value)
            refs, expanded = note.pending or ([], [])
            note.pending = None
            note.clauses[name] = dict(name=name, references=refs, premises=expanded)
        require(note.clause() in note.clauses, f"{note.clause()}: missing premise list or Then")
        if note.result in note.shared:
            note.check_shared()

    observed = list(note.clauses.values())
    require(len(observed) == len(expected), "check clause coverage")
    for actual, record in zip(observed, expected):
        require(record["name"] == actual["name"] and record["premises"] == actual["premises"],
                f"{actual['name']}: check clause key, references and expanded premises")
        if record["references"] != actual["references"]:
            actual["manifest_references"] = record["references"]
    return observed


def standalone(tex, cls):
    """Embed the class and its MIT notice without adding text to the PDF."""
    license_text = (HOME / "LICENSE").read_text(encoding="utf-8").strip()
    require(license_text.startswith("MIT License\n") and "Copyright (c)" in license_text
            and "Permission is hereby granted" in license_text and license_text.endswith("SOFTWARE."),
            "Restore the complete MIT notice in LICENSE before exporting")
    notice = "\n".join("% " + line if line else "%" for line in license_text.splitlines())
    start = r"\LoadClass[10pt,a4paper]{article}"
    body = cls.split(start, 1)[1].split(r"\endinput", 1)[0]
    return tex.replace(CLASS, r"\documentclass[10pt,a4paper]{article}" + "\n" +
                       "% This notice covers the embedded TheoryNoteSpec template and class.\n" +
                       notice + "\n" +
                       r"\makeatletter" + body + r"\makeatother", 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--aux", type=Path)
    parser.add_argument("--audit", type=Path, help="check the separate Markdown audit for final review")
    parser.add_argument("--usage", action="store_true", help="list statement uses and expanded data dependencies")
    parser.add_argument("--diagnose-usage", action="store_true",
                        help="only compare literal premise lists using manifest groups, without acceptance")
    parser.add_argument("--export", type=Path, help="new, self-contained TeX file with the MIT notice")
    args = parser.parse_args()
    try:
        tex = args.tex.read_text(encoding="utf-8-sig")
        manifest = load_json(args.manifest)
        require(isinstance(manifest, dict), "expected an independent manifest")
        if args.diagnose_usage:
            require(not (args.aux or args.audit or args.export or args.usage),
                    "run --diagnose-usage separately from standard checks and export")
            rows = diagnose_usage(tex, manifest)
            print("DIAGNOSTIC ONLY. Literal references -> premises using manifest groups. "
                  "No class, declaration, symbol use, dependency, proof, audit or PDF checks.")
            for row in rows:
                print(f"{row['name']}: {','.join(row['references'])} -> {','.join(row['premises'])}")
                if "manifest_references" in row:
                    print(f"  DIFFERENT manifest references: {','.join(row['manifest_references'])}")
            print(f"{len(rows)} clauses, {sum(len(r['premises']) for r in rows)} expanded premises.")
            differences = sum("manifest_references" in r for r in rows)
            require(not differences, f"{differences} reference lists differ despite identical expansions")
            raise SystemExit(0)
        aux = args.aux.read_text(encoding="utf-8-sig") if args.aux else None
        cls = (HOME/"template"/"theorynote.cls").read_bytes()
        local_class = args.tex.parent/"theorynote.cls"
        require(local_class.is_file() and local_class.read_bytes() == cls,
                "standard template check stopped before the body: missing or modified theorynote.cls")
        report = audit_note(tex, manifest, aux=aux)
        review = "No audit report checked."
        if args.audit:
            count = check_audit(args.audit.read_text(encoding="utf-8-sig"), report.deps)
            review = f"Audit structure checked. Findings reported as resolved: {count}."
        if args.export:
            exported = standalone(tex, cls.decode("utf-8"))
            with args.export.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(exported)
        if args.usage:
            print("\n".join(report.usage_lines()))
        elif report.recursions:
            print(f"Review {len(report.recursions)} definitions for branch coverage and dependency "
                  "order. Use --usage to list them.")
        print(f"PASS {len(report.scope)} results, {len(report.clauses)} clauses, "
              f"{report.printed_count} printed A references, {report.star_count} (*) links, "
              f"{sum(len(v['premises']) for v in report.clauses.values())} expanded premises. "
              f"{review} Static checks only. Verify mathematical scope, delimiter heights, "
              "nesting and rendered links separately.")
    except (ValueError, OSError) as exc:
        source = args.manifest if str(exc).startswith("manifest ") else args.tex
        parser.error(str(exc) if str(exc).startswith(str(args.manifest)) else f"{source}: {exc}")
