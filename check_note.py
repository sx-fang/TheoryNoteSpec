"""Static checks for the theorynote v1 source language. No TeX execution.

The manifest is an independent review of the hypotheses, never inferred from
the printed list. Restrictions on notation are deliberate. Reject unfamiliar
syntax rather than guess how arbitrary TeX expands. This is not a proof checker.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

from audit_report import check_audit
from check_proof_language import INDICES, MATH, approved_terms, result_catalogue, table
from check_reading_guide import check_guide, template

HOME = Path(__file__).resolve().parent
CLASS = r"\documentclass{theorynote}"
RESULTS = {"theorem", "corollary", "lemma", "proposition", "counterexample"}
TITLES = {"section", "subsection", "subsubsection"}
ARGS = {
    "section": 1, "subsection": 1, "subsubsection": 1, "Source": 7, "Book": 2,
    "Suppose": 2, "Define": 2, "Premises": 1, "Conclusion": 1, "Then": 1,
    "ResultPart": 1, "SupplementaryResults": 0, "Proofs": 0, "MainProofs": 0,
    "SupplementaryProofs": 0, "ProofPart": 1, "Step": 0, "ProofLine": 2,
    "ProofDisplay": 1, "ProofAligned": 1,
}
PROOF_LINES = {"ProofDisplay", "ProofAligned", "ProofLine"}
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
TERM = re.compile(r"\\Term\{("+KEY+r")\}\{([^{}]+)\}")
BINDER = re.compile(r"\\(?:forall|exists)!?\s*("+ATOM+r"(?:\s*,\s*"+ATOM+r")*)\s*\\in\b")
INDEX = re.compile(r"\\(?:lim|limsup|liminf|sum|prod|sup|inf|min|max|bigcap|bigcup)_\{"
                   r"\s*("+ATOM+r")\s*(?:\\(?:to|in|ge|le)\b|[=<>])")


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
    require(not re.search(r"\b(?:if|then|suppose|assume|suitable|sufficiently|enough|"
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


def parse(s):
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
        yield Call(name, args, option)


def entries_by(rows, field):
    require(isinstance(rows, list), f"expected list of {field} records")
    result = {r[field]: r for r in rows}
    require(len(result) == len(rows), f"duplicate {field} in manifest")
    return result


def formula_body(expr, where, *, aligned=False):
    """Check outer rows without treating matrix or cases cells as separate claims."""
    wrapper = re.match(r"\\FormulaRows\b\s*", expr)
    if wrapper:
        require(not aligned, f"{where}: ProofAligned already supplies its rows")
        expr, end = argument(expr, wrapper.end())
        require(end == len(wrapper.string), f"{where}: FormulaRows must enclose the entire formula")
    require(not re.search(r"\\FormulaRows\b", expr), f"{where}: misplaced or nested FormulaRows")

    # The class inserts one stop, inside the last branch of a terminal cases.
    final = expr.removesuffix(r"\end{cases}").rstrip()
    require(not re.search(r"(?<!\\right)(?<!\\left)\.$", final),
            f"{where}: remove the final period supplied by the class")
    stack, start = [], 0
    for token in re.finditer(r"\\(begin|end)\{([A-Za-z*]+)\}|\\ClauseBreak\b|\\\\|&|\\.", expr):
        kind, env = token.groups()
        if kind == "begin":
            require(env in {"cases", "pmatrix", "bmatrix"},
                    f"{where}: use FormulaRows or ProofAligned instead of {env}")
            stack.append(env)
        elif kind == "end":
            require(stack and stack.pop() == env, f"{where}: unmatched end of {env}")
        elif not stack and token[0] == "&":
            require(aligned, f"{where}: only ProofAligned takes alignment marks")
        elif token[0] == r"\ClauseBreak" or (not stack and token[0] == r"\\"):
            require(not stack, f"{where}: ClauseBreak belongs between outer rows")
            require(wrapper or aligned, f"{where}: use FormulaRows for a multiline formula")
            require(expr[start:token.start()].replace("&", "").strip(), f"{where}: empty row")
            require(not expr[token.end():].lstrip().startswith(("[", "*")), f"{where}: custom row spacing")
            start = token.end()
    require(not stack, f"{where}: unclosed math environment")
    require(expr[start:].replace("&", "").strip(), f"{where}: empty final row")
    require(not wrapper or start, f"{where}: FormulaRows needs at least two rows")
    require(not expr.endswith("&"), f"{where}: empty final alignment cell")
    return re.sub(r"\\ClauseBreak\b", " ", expr)


def math_symbols(expr, strict):
    """Check the supported binders and return free symbol heads, including indices."""
    require(expr.strip(), "empty formula")
    expr = re.sub(r"\\mathrm\{([a-zA-Z]+)\}",
                  lambda m: " " if m[1] in INDICES or len(m[1]) == 1 else m[0], expr)
    expr = re.sub(r"\\operatorname\{(?:rank|span|pen|tr|diag|supp)\}", " ", expr)
    expr = re.sub(r"\\(?:begin|end)\{(?:cases|pmatrix|bmatrix)\}", " ", expr)
    bound = {}
    for m in BINDER.finditer(expr):
        for symbol in re.findall(ATOM, m[1]):
            bound.setdefault(symbol, m.start())
    for m in INDEX.finditer(expr):
        bound.setdefault(m[1], m.start())
    if strict:
        require(len(list(BINDER.finditer(expr))) == len(re.findall(r"\\(?:forall|exists)\b", expr)),
                f"use an explicit quantified domain: {expr[:80]}")
        for quantifier in BINDER.finditer(expr):
            tail = expr[quantifier.end():]
            require(r"\colon" in tail, "quantifier needs a domain and a colon")
            domain = tail.split(r"\colon", 1)[0]
            require(not re.match(r"\s*"+ATOM+r"\s*,\s*(?!\s*\\(?:forall|exists)\b)\S", domain),
                    "ambiguous restricted quantifier")
    free = set()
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
        if tok not in PRIMITIVES and bound.get(tok, len(expr)) > m.start():
            free.add(tok)
    return free


class Audit:
    def __init__(self, folder, manifest):
        self.folder = Path(folder)
        self.manifest = manifest
        self.terms = approved_terms(self.folder)
        self.results = result_catalogue(self.folder)
        self.books = entries_by(table(self.folder, "sources"), "source")
        self.sources, self.book_keys, self.term_use = {}, set(), {}
        self.entries, self.groups, self.symbols, self.labels = {}, {}, {}, {}
        self.conditions, self.order, self.scope = {}, {}, {}
        self.clauses, self.proofs, self.equations = {}, {}, {}
        self.deps, self.uses = {}, {}
        self.number = 0
        self.stage = "front"
        self.group = self.result = self.part = self.proof = None
        self.pending = None
        self.group_items = []
        self.members = []
        self.proof_rows = self.steps = self.last_part_step = 0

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
                require(book in self.books and book not in self.book_keys and data, "invalid bibliography key")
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
                term = term.replace(r"\(\sigma\)", "σ")
                require((term, book) in self.terms and key(tag) not in self.sources,
                        "unknown term, wrong edition or repeated key")
                row = self.terms[term, book]
                location = row["location"].split(" (PDF", 1)[0]
                definition, _, pages = location.partition(", p")
                require(book == row["source"] and
                        locator.replace("--", "–") == re.sub(r"^Definitions? ", "", definition) and
                        page.replace("--", "–") == re.sub(r"^p?\. ", "", pages),
                        "check source, definition number and page for " + term)
                if notation:
                    require(notation.startswith(r"\(") and notation.endswith(r"\)"), "expected math in Notation")
                    math_symbols(notation[2:-2], False)
                self.sources[tag] = (term, key(first), book)
                names.append(term.casefold())
        require(closed and (not has_table or names) and names == sorted(set(names)),
                "sources must be unique and sorted")
        require(all(book in self.book_keys for _, _, book in self.sources.values()),
                "missing bibliography entry")

    def term(self, match, at):
        tag, phrase = match.groups()
        require(tag in self.sources, f"unknown term {tag}")
        term, first, _ = self.sources[tag]
        forms = ({"is "+term, "are "+term} if term == "Borel measurable" else
                 {"is " + ("an " if term[0] in "aeiou" else "a ") + term, "are "+term+"s"})
        require(phrase.replace(r"\(\sigma\)", "σ") in forms, f"mismatched predicate for {tag}")
        require(self.term_use.setdefault(tag, at) == first, f"wrong first use: {tag}")
        return " "

    def formula(self, expr, where, role, active=None, *, aligned=False):
        expr = formula_body(expr, where, aligned=aligned)
        expr = TERM.sub(lambda m: self.term(m, where), expr)
        require((":=" in expr) == (role == "Define"), f"{where}: check definition vs assertion")
        if self.proof:
            ref_only = REF.fullmatch(expr)
            expr = REF.sub(self.reference, expr)
            if ref_only:
                require(ref_only[1] == "EqRef" and role == "Then", "empty proof assertion")
                return
        free = math_symbols(expr, not self.proof)
        if self.manifest is None:
            return
        if self.proof:
            # Locally chosen witnesses need a mathematical review. Reusing a
            # declared symbol still requires its own prerequisites in this part.
            active = set(self.clauses[where]["premises"])
            for sym in free & self.symbols.keys():
                missing = self.conditions[self.symbols[sym]] - active
                require(not missing, f"{where}: {sym} needs {sorted(missing)}")
            return
        if active is None:
            record = self.manifest["entries"][where]
            new = record["introduces"]
            require(len(new) == len(set(new)) and set(new) <= free, f"{where}: check introduced symbols")
            for sym in new:
                require(sym not in self.symbols, f"{where}: redefinition of {sym}")
            if role == "Define":
                require(new, f"{where}: a definition must introduce a symbol")
                for sym in new:
                    require(sym not in math_symbols(expr.split(":=", 1)[-1], False)
                            or expr.count(":=") > 1, f"{where}: check recursive definition of {sym}")
            free -= set(new)
            needs = record["needs"]
            require(len(needs) == len(set(needs)) and set(needs) <= self.conditions.keys(),
                    f"{where}: missing, cyclic or forward dependency")
            require(all(self.symbols.get(s) in needs for s in free),
                    f"{where}: undeclared or missing dependency {sorted(free - self.symbols.keys())}")
            self.symbols.update(dict.fromkeys(new, where))
            self.conditions[where] = set().union(*(self.conditions[n] for n in needs))
            if role == "Suppose":
                self.conditions[where].add(where)
        else:
            require(free <= self.symbols.keys(), f"{where}: undeclared {sorted(free-self.symbols.keys())}")
            used = set().union(*(self.conditions[self.symbols[s]] for s in free))
            require(used <= active, f"{where}: missing conditions {sorted(used-active)}")

    def declare(self, c):
        name, expr = c.args
        kind = c.name
        require(not self.result and not self.proof and key(name) not in self.entries and
                (name not in self.groups or name == self.group), f"invalid or duplicate entry {name}")
        self.entries[name] = kind
        self.order[name] = len(self.entries)
        if self.group:
            self.group_items.append(name)
        if self.group and kind == "Suppose":
            self.members.append(name)
            if name != self.group:
                suffix = chr(96+len(self.members))
                base, group_title = self.labels[self.group]
                self.labels[name] = (base + f"({suffix})", group_title)
        else:
            self.number += 1
            self.labels[name] = (("A" if kind == "Suppose" else "D") + str(self.number), "")
        self.formula(expr, name, kind)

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
        if members != items:
            self.groups[k]["entries"] = items
        self.group = None

    def clause(self):
        return self.result + (":" + self.part if self.part else "")

    def premises(self, names):
        clause = self.clause()
        require(self.pending is None and clause not in self.clauses, f"{clause}: second If needs a new part")
        refs = [key(n.strip()) for n in names.split(",")]
        expanded, positions = [], []
        for k in refs:
            if k in self.groups:
                members = self.groups[k]["members"]
            else:
                require(self.entries.get(k) == "Suppose", f"{clause}: not a prior A: {k}")
                members = [k]
            expanded.extend(members)
            positions.append(self.order[members[0]])
        require(positions == sorted(positions) and len(set(expanded)) == len(expanded),
                f"{clause}: duplicate or unordered premises")
        self.pending = refs, expanded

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
                require(n in {"Suppose", "Define"}, "illegal item or nested frame inside an assumption")
                self.declare(c)
        elif self.result:
            if n == "ResultPart":
                require(self.pending is None and self.result not in self.clauses and
                        (not self.part or self.clause() in self.clauses), "inherited or incomplete If")
                expected = chr(ord(self.part)+1) if self.part else "a"
                require(args[0] == expected, "invalid result part order")
                self.part = expected
            elif n == "Premises":
                self.premises(args[0])
            elif n in {"Conclusion", "Then"}:
                self.conclusion(c)
            else:
                require(n == "end:"+self.scope[self.result][0] and self.pending is None
                        and self.clause() in self.clauses, "incomplete or nested result")
                self.result = self.part = None
        elif n in TITLES:
            title(args[0])
        elif n in {"Suppose", "Define"}:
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
            require(row and args[1] in self.book_keys and
                    args[2].replace("~", " ") == row["locator"], f"unregistered mathematical result {args}")
            self.uses[k] = self.uses.get(k, 0)+1
        elif kind == "EntryRef":
            require(k in self.labels, f"undefined A/D reference: {k}")
            active = set(self.clauses[here]["premises"])
            for item in self.groups.get(k, {"members":[k]})["members"]:
                if self.entries[item] == "Suppose":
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
        else:
            require(n in PROOF_LINES, f"unexpected {n} in proof")
            name = self.clause()
            require(name in self.clauses, "no corresponding statement for " + name)
            if not self.proof_rows:
                self.proofs[self.proof].append(name)
            self.proof_rows += 1
            role = args[0] if n == "ProofLine" else "Then"
            require(role in {"Then","Suppose","Define","Case"}, "unregistered proof role")
            require(re.fullmatch(r"[\s,]*", REF.sub(self.reference, c.option)), "unregistered justification")
            self.formula(args[-1], name, role, aligned=n == "ProofAligned")

    def check_aux(self, aux):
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

    def run(self, tex, aux=None):
        spec = (self.folder / "theory_note_spec.md").read_text(encoding="utf-8-sig")
        check_guide(tex, spec)
        head, tail = tex.split(template(spec))
        require(re.fullmatch(r"\\documentclass\{theorynote\}\s*\\title\{[A-Za-z0-9 ,'-]+\}\s*"
                             r"\\begin\{document\}\s*\\maketitle\s*\\tableofcontents", clean(head)),
                "use the standard class, title, and contents without local overrides")
        title(re.search(r"\\title\{([^{}]+)\}", clean(head))[1])
        front, marker, body = clean(tail).partition(r"\MainStatements")
        require(marker and body.endswith(r"\end{document}"), "missing main statements or document end")
        self.front(front.strip())
        self.stage = "main"
        for c in parse(body.removesuffix(r"\end{document}")):
            if self.stage.startswith("proof"):
                self.proof_command(c)
            else:
                self.statement(c)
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
    parser.add_argument("--export", type=Path, help="new, self-contained TeX file with the MIT notice")
    args = parser.parse_args()
    try:
        tex = args.tex.read_text(encoding="utf-8-sig")
        manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
        aux = args.aux.read_text(encoding="utf-8-sig") if args.aux else None
        cls = (HOME/"template"/"theorynote.cls").read_bytes()
        require((args.tex.parent/"theorynote.cls").read_bytes() == cls, "class differs from this release")
        require(isinstance(manifest, dict), "expected an independent manifest")
        report = audit_note(tex, manifest, aux=aux)
        review = "No audit report checked."
        if args.audit:
            count = check_audit(args.audit.read_text(encoding="utf-8-sig"), report.deps)
            review = f"Audit structure checked. Findings reported as resolved: {count}."
        if args.export:
            exported = standalone(tex, cls.decode("utf-8"))
            with args.export.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(exported)
        print(f"PASS {len(report.scope)} results, {len(report.clauses)} clauses, "
              f"{sum(len(v['references']) for v in report.clauses.values())} printed and "
              f"{sum(len(v['premises']) for v in report.clauses.values())} expanded premises. "
              f"{review} Static checks only. Verify mathematical scope and rendered links separately.")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
