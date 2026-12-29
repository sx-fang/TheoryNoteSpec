"""Regression tests for v1. Each test mutates a private in-memory string."""
from pathlib import Path
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from check_note import (Audit, audit_note, declaration_heads, diagnose_usage, family_indices,
                        formula_body, formula_parts, math_symbols, standalone)
from check_premises import check_rows
from check_proof_language import approved_terms, check_proofs, table
from check_reading_guide import check_guide, template

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "template" / "theory_note_template"
TEX = BASE.with_suffix(".tex").read_text(encoding="utf-8")
DATA = json.loads(BASE.with_suffix(".json").read_text(encoding="utf-8"))
SPEC = (ROOT / "theory_note_spec.md").read_text(encoding="utf-8")
GUIDE = (ROOT / "OPEN_REFERENCES.md").read_text(encoding="utf-8")
CLS = (BASE.parent / "theorynote.cls").read_text(encoding="utf-8")
SHARED = r"\SharedPremises{space,map,fixed,path}"
FIRST = r"\Premises{*,window}"
SECOND = r"\Premises{*,vanishing}"
PATH = r"\ForLet{path}{i \in \mathbb{N}_{0}}{x_{i} \in X}"


DERIVATIVE_TEX = TEX.split(r"\section*{Sources of definitions}")[0].replace(
    "Residual Bounds and Inexact Fixed Point Iterations", "Differentiability with a Fixed Parameter"
) + r"""\section*{Sources of definitions}
\begin{sources}
  \Source{one}{continuously differentiable}{\(C^1\)}{Lebl 2026 II}{8.4.5}{48}{first}
  \Source{diff}{differentiable}{\(D f(x)\)}{Lebl 2026 II}{8.3.1}{35}{point}
  \Source{finite}{\(k\)-times continuously differentiable}{\(C^k\)}{GQ 2026}{39.20}{1484}{second}
  \Source{all}{smooth}{\(C^\infty\)}{GQ 2026}{39.20}{1484}{every}
\end{sources}
\Book{Lebl 2026 II}{Jiří Lebl, \emph{Basic Analysis II}, version 6.3, May 15, 2026.
  \href{https://www.jirka.org/ra/realanal2.pdf\#page=35}{Online text}}
\Book{GQ 2026}{Jean Gallier and Jocelyn Quaintance, \emph{Algebra, Topology, Differential Calculus,
  and Optimization Theory For Computer Science and Machine Learning}, November 16, 2026.
  \href{https://www.cis.upenn.edu/~jean/math-deep.pdf\#page=1484}{Online text}}
\MainStatements
\section{Spatial derivatives}
\Define{every}{S := \{f \in \mathbb{R}^{\mathbb{R}^3} \mid \forall t \in \mathbb{R} \colon
  ((x, y) \mapsto f(t, x, y))\ \Term{all}{is smooth}\}}
\Define{second}{B := \{f \in \mathbb{R}^{\mathbb{R}^3} \mid \forall t \in \mathbb{R} \colon
  ((x, y) \mapsto f(t, x, y)) \in \CClass{finite}{2}{\mathbb{R}^2}{\mathbb{R}}\}}
\Define{first}{H := \{f \in \mathbb{R}^{\mathbb{R}^3} \mid \forall t \in \mathbb{R} \colon
  ((x, y) \mapsto f(t, x, y))\ \Term{one}{is continuously differentiable}\}}
\Define{point}{\FormulaRows{
  P := \{f \in \mathbb{R}^{\mathbb{R}^3} \mid \forall t \in \mathbb{R},
  \ \forall (a, b) \in \{(v, w) \in \mathbb{R}^2 \mid v^2 + w^2 \le 1\} \colon\\
  \LogicIndent ((x, y) \mapsto f(t, x, y))\ \Term{diff}{is differentiable at}\ (a, b)\}}}
\begin{proposition}{Inclusions}{chain}
  \Then{S \subseteq B \subseteq H \subseteq P}
\end{proposition}
\Proofs
\MainProofs
\begin{noteproof}{chain}
  \ProofBy{\EntryRef{every}, \EntryRef{second}}{S \subseteq B}
  \ProofBy{\EntryRef{second}, \EntryRef{first}}{B \subseteq H}
  \ProofBy{\EntryRef{first}, \EntryRef{point}}{H \subseteq P}
\end{noteproof}
\end{document}
"""
DERIVATIVE_DATA = {
    "groups": [],
    "entries": {key: {"introduces": [sym], "needs": []}
                for key, sym in (("every", "S"), ("second", "B"), ("first", "H"), ("point", "P"))},
    "clauses": [{"name": "chain", "references": [], "premises": [], "unconditional": True}],
}


class TemplateChecks(unittest.TestCase):
    def reject(self, pairs, tex=TEX):
        for old, new in pairs:
            with self.subTest(old=old, new=new):
                self.assertIn(old, tex)
                with self.assertRaises(ValueError):
                    audit_note(tex.replace(old, new, 1), DATA)

    def test_normal(self):
        note = audit_note(TEX, DATA)
        self.assertEqual(note.labels["factor"], ("A2(b)", "Contractive map"))
        self.assertEqual(note.labels["rate"], ("A2(c)", "Contractive map"))
        self.assertEqual(note.labels["residual"], ("D3", ""))
        self.assertEqual(check_proofs(TEX)["proofs"], 3)
        rows = check_rows(TEX, DATA)
        self.assertEqual(rows["iteration:b"], ["space", "self", "factor", "rate", "point",
                                              "invariance", "path", "vanishing"])
        self.assertIn("iteration:a", note.deps["iteration:b"])
        self.assertNotIn("interval", rows["iteration:b"])
        self.assertNotIn("bound", rows["iteration:b"])
        self.assertNotIn("rate", rows["variation"])
        self.assertEqual(audit_note(TEX.replace("Local error bounds", "Iteration errors"), DATA).clauses,
                         note.clauses)

    def test_derivative_definitions_and_sources(self):
        note = audit_note(DERIVATIVE_TEX, DERIVATIVE_DATA)
        self.assertEqual(note.term_use, {"one": "first", "diff": "point",
                                         "finite": "second", "all": "every"})
        self.assertEqual(check_proofs(DERIVATIVE_TEX)["proofs"], 1)
        self.assertEqual(note.readers, {s: ["chain"] for s in "SBHP"})
        self.assertTrue(set(["Lipschitz continuous", "locally Lipschitz continuous",
                             "Hölder continuous", "regular", "sufficiently smooth"])
                        .isdisjoint(name for name, book in note.terms))
        for old, new in (("8.3.1}{35", "8.3}{35"), ("8.4.5}{48", "8.4.6}{48"),
                         ("39.20}{1484", "39.20}{1448"), ("{39.20}", "{}"),
                         ("{Lebl 2026 II}{8.3.1}", "{Lebl 2026}{8.3.1}"),
                         ("{GQ 2026}{39.20}{1484}", "{Lebl 2026 II}{8.6.1}{60}"),
                         ("{1484}{every}", "{1484}{first}"), ("page=1484", "page=1448")):
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                audit_note(DERIVATIVE_TEX.replace(old, new, 1), DERIVATIVE_DATA)

    def test_point_and_joint_derivative_scope(self):
        # x in the map does not bind the evaluation point following the map.
        self.assertEqual(math_symbols(r"((x,y)\mapsto f(t,x,y))", True), {"f", "t"})
        self.assertEqual(math_symbols(r"(x\mapsto f(t,x,y))", True), {"f", "t", "y"})
        self.assertEqual(math_symbols(r"(x\mapsto f(x))+g(x)", True), {"f", "x", "g"})
        point = r"\Term{diff}{is differentiable at}\ (a, b)"
        self.assertIn(point, DERIVATIVE_TEX)
        for new in (r"\Term{diff}{is differentiable at}", r"\Term{diff}{is differentiable at} x",
                    r"\Term{one}{is continuously differentiable at} a",
                    r"\Term{diff}{is a differentiable}", r"\Term{diff}{is differentiable} a",
                    r"\Term{diff}{is differentiable at} (a, b, z)"):
            with self.subTest(new=new), self.assertRaises(ValueError):
                audit_note(DERIVATIVE_TEX.replace(point, new), DERIVATIVE_DATA)
        for bad in ("((x,x) \\mapsto f(t,x,x))", "((x,y) \\mapsto )",
                    "(x,y) \\mapsto f(t,x,y)", "((x,y) \\mapsto f(s,x,y))"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit_note(DERIVATIVE_TEX.replace(r"((x, y) \mapsto f(t, x, y))", bad), DERIVATIVE_DATA)

    def test_linked_function_spaces_and_orders(self):
        before = r"\in \CClass{finite}{2}{\mathbb{R}^2}{\mathbb{R}}"
        self.assertIn(before, DERIVATIVE_TEX)
        for order in ("2", "10"):
            audit_note(DERIVATIVE_TEX.replace(before,
                       r"\Term{finite}{is \(" + order + r"\)-times continuously differentiable}"),
                       DERIVATIVE_DATA)
        for bad in ("0", "1.5", "-1", "k", r"\infty", "1,2", "2+1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit_note(DERIVATIVE_TEX.replace("{finite}{2}", "{finite}{" + bad + "}"), DERIVATIVE_DATA)
        for bad in (r"\in \CClass{finite}{2}{}{\mathbb{R}}", r"\in \CClass{finite}{2}{U}{Y}",
                    r"\in \CClass{one}{2}{U}{Y}", r"\in \CClass{diff}{1}{U}{Y}",
                    r"\Term{finite}{is \(k\)-times continuously differentiable}",
                    r"\Term{finite}{is k-times continuously differentiable}"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit_note(DERIVATIVE_TEX.replace(before, bad), DERIVATIVE_DATA)
        for old, new in ((r"\Term{all}{is smooth}", r"\in \CClass{all}{\infty}{\mathbb{R}^2}{\mathbb{R}}"),
                         (r"\Term{one}{is continuously differentiable}", r"\in \CClass{one}{1}{\mathbb{R}^2}{\mathbb{R}}")):
            audit_note(DERIVATIVE_TEX.replace(old, new), DERIVATIVE_DATA)
        # A bound order remains visible after expanding both linked forms.
        for form in (r"\in \CClass{finite}{k}{\mathbb{R}^2}{\mathbb{R}}",
                     r"\Term{finite}{is \(k\)-times continuously differentiable}"):
            body = DERIVATIVE_TEX.replace(before, form).replace(
                r"B := \{f \in \mathbb{R}^{\mathbb{R}^3} \mid ",
                r"B := \{f \in \mathbb{R}^{\mathbb{R}^3} \mid \forall k \in \{2\} \colon ")
            audit_note(body, DERIVATIVE_DATA)

    def test_derivative_predicates_require_assertions(self):
        note = Audit(ROOT, None)
        note.sources = {"d": ("differentiable", "slice", "Lebl 2026 II")}
        note.formula(r"\forall t\in I\colon ((x,y)\mapsto f(t,x,y))\ \Term{d}{is differentiable}",
                     "slice", "Suppose")
        note.formula(r"\forall w\in A\colon g\ \Term{d}{is differentiable at}\ w", "slice", "Suppose")
        note.formula(r"f,g\ \Term{d}{are differentiable}", "slice", "Suppose")
        for body in (r"f\ \Term{d}{be a differentiable}", r"f\ \Term{d}{is differentiable}"):
            with self.assertRaises(ValueError):
                note.formula(body, "slice", "Let")
        with self.assertRaises(ValueError):
            note.formula(r"\Term{d}{is differentiable}", "slice", "Suppose")

    def test_fixed_parameters_domains_and_mixed_orders(self):
        # The evaluation point, domain, codomain and parameter must all be
        # known outside the map. A declared order is a dependency as well.
        data = {"entries": {"slice": {"introduces": [], "needs": ["input"]}}}
        for name in ("t", "k", "U", "Y", "f"):
            a = Audit(ROOT, data)
            a.conditions["input"] = {"input"}
            a.symbols = {x: "input" for x in ["t", "k", "U", "Y", "f"] if x != name}
            a.sources = {"finite": ("k-times continuously differentiable", "slice", "GQ 2026")}
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "missing dependency"):
                a.formula(r"((x,y)\mapsto f(t,x,y)) \in \CClass{finite}{k}{U}{Y}", "slice", "Suppose")
        with self.assertRaisesRegex(ValueError, "open set"):
            audit_note(DERIVATIVE_TEX.replace(r"{finite}{2}{\mathbb{R}^2}", r"{finite}{2}{[0,1]}"),
                       DERIVATIVE_DATA)
        # Time/space C^{1,2} is a separate convention, not a single Euclidean order.
        self.assertEqual(math_symbols(
            r"u\in\mathrm{C}^{1,2}([0,T]\times\mathbb{R}^d,\mathbb{R})", True), {"u", "T", "d"})
        self.assertEqual(math_symbols(
            r"\forall j,l\in I\colon 3\le 2l+j\le5\Longrightarrow "
            r"\partial_{\mathrm{t}}^l D_{\mathrm{x}}^j u\in\mathrm{C}(U,Y)", True),
            {"I", "D", "u", "U", "Y"})

    def test_derivative_source_anchors(self):
        note = audit_note(DERIVATIVE_TEX, DERIVATIVE_DATA)
        with self.assertRaisesRegex(ValueError, "definition sources"):
            note.check_aux(r"\newlabel{src:one}{}")
        labels = "".join(r"\newlabel{src:" + k + "}{}" for k in note.sources)
        del note.labels["point"]
        with self.assertRaisesRegex(ValueError, "first-use entry"):
            note.check_aux(labels)

    def test_edition_specific_locators_and_links(self):
        book = next(line for line in TEX.splitlines() if line.startswith(r"\Book{"))
        old = TEX.replace("{Lebl 2026}{7.1.1}{255}", "{Ziemer 2017}{3.24}{40--41}")
        old = old.replace(book, r"\Book{Ziemer 2017}{William P. Ziemer, \emph{Modern Real Analysis}, 2nd ed., 2017.}")
        self.assertEqual(audit_note(old, DATA).clauses, audit_note(TEX, DATA).clauses)
        self.reject([
            ("{Lebl 2026}{7.1.1}{255}", "{Lebl 2026}{3.24}{40--41}"),
            ("{Lebl 2026}{7.1.1}{255}", "{Ziemer 2017}{7.1.1}{255}"),
            ("{Lebl 2026}{7.1.1}{255}", "{Ziemer 2017}{3.24}{40--41}"),
            (r"\#sec_metric-6", r"\#sec_metric-25"),
            ("www.jirka.org", "example.org"),
            ("{Online text}", "{Additional hypotheses}"),
            (book, ""),
        ])

    def test_definition_locator_has_one_indexed_form(self):
        def front(term, locator, page):
            Audit(ROOT, None).front(
                r"\section*{Sources of definitions}\begin{sources}"
                rf"\Source{{key}}{{{term}}}{{}}{{Klenke 2014}}{{{locator}}}{{{page}}}{{first}}"
                r"\end{sources}\Book{Klenke 2014}{Klenke, Probability Theory, 2014.}")

        canonical = "8.11(i)--(ii) and Definition 8.13"
        front("conditional expectation", canonical, "173")
        for bad in ("8.11(i)--(ii), 8.13", "8.11(i)--(ii)", "8.11(i)–(ii) and Definition 8.13",
                    canonical.replace("8.13", "8.12")):
            with self.subTest(bad=bad), self.assertRaises(ValueError) as error:
                front("conditional expectation", bad, "173")
            self.assertIn("{" + canonical + "}{173}", str(error.exception))
        front("Markov kernel", "8.25, (i) and the probability case of (ii)", "180")
        with self.assertRaises(ValueError):
            front("Markov kernel", "8.25(i)--(ii)", "180")
        with self.assertRaises(ValueError):
            front("conditional expectation", canonical, "174")

    def test_unlisted_book_and_custom_preamble_stop_standard_check(self):
        with self.assertRaisesRegex(ValueError, "unregistered source"):
            audit_note(TEX.replace(r"\MainStatements", r"\Book{Local}{Extra}\MainStatements"), DATA)
        with self.assertRaisesRegex(ValueError, "standard template check stopped before the body"):
            audit_note(TEX.replace(r"\title", r"\newcommand{\Extra}{x}\title", 1), DATA)

    def test_declarations_and_hypotheses_share_a_numbers(self):
        note = audit_note(TEX, DATA)
        self.assertEqual(note.labels["point"], ("A4(a)", "Fixed point"))
        self.assertEqual(note.labels["invariance"], ("A4(b)", "Fixed point"))
        self.assertEqual(note.labels["path"], ("A6", "Iterate sequence"))
        self.assertEqual(note.labels["vanishing"], ("A9", "Vanishing errors"))
        self.assertEqual(note.conditions["point"], {"space", "point"})
        self.assertEqual(note.conditions["invariance"], {"space", "self", "point", "invariance"})
        self.assertEqual(note.conditions["rate"], {"space", "self", "factor", "rate"})
        self.assertNotIn("i", note.symbols)
        self.assertNotIn("j", note.symbols)
        self.assertNotIn(r"\eta", note.symbols)
        # Local witnesses in a hypothesis never become given data.
        extra = TEX.replace("T(p) = p", r"\exists u \in \{p\} \colon T(u) = p")
        self.assertNotIn("u", audit_note(extra, DATA).symbols)
        with self.assertRaisesRegex(ValueError, "undeclared"):
            audit_note(extra.replace(r"d(x, p) \le \frac", r"d(x, u) \le \frac"), DATA)
        self.reject([
            (r"\Let{point}", r"\Suppose{point}"),
            (PATH, r"\Suppose{path}{\forall i\in\mathbb{N}_0\colon x_i\in X}"),
            (r"\Suppose{invariance}", r"\Let{invariance}"),
            (r"\Let{point}{p \in X}", r"\Let{point}{T(p) \in X}"),
            (r"\Let{point}{p \in X}", r"\Let{point}{p \in X,\quad T(p) = p}"),
            (r"\Let{factor}{q \in [0, 1)}", r"\Let{factor}{q \in [0, 1),\quad q > 0}"),
            (r"\Let{self}{T \colon X \to X}", r"\Let{self}{T \colon X}"),
            (r"\ProofLine{Let}", r"\Let{parameter}"),
            (r"\EntryRef{vanishing}", r"\EntryRef{interval}"),
        ])

    def test_named_groups_in_both_statement_sections(self):
        # Check the source itself, without relying on a manifest mismatch.
        for heading in [r"\begin{theorem}{Finite intervals", r"\begin{lemma}{Variation"]:
            self.assertIn(heading, TEX)
            for entry in [r"\Let{extra}{u\in X}", r"\ForLet{extra}{i\in X}{u_i\in X}",
                          r"\Suppose{extra}{X\ne\varnothing}"]:
                with self.subTest(heading=heading, entry=entry):
                    group = r"\begin{assumption}{Extra data}{extra}" + entry + r"\end{assumption}"
                    source = TEX.replace(heading, group + "\n" + heading)
                    note = audit_note(source)
                    self.assertEqual(note.labels["extra"], ("A10", "Extra data"))
                    self.assertEqual(note.groups["extra"]["members"], ["extra"])
                    with self.assertRaisesRegex(ValueError, "named assumption"):
                        audit_note(source.replace(group, entry))
                    for bad in ["{}", "{   }"]:
                        with self.assertRaises(ValueError):
                            audit_note(source.replace("{Extra data}", bad))
                    with self.assertRaises(ValueError):
                        audit_note(source.replace("{Extra data}{extra}", "{Extra data}{other}"))

    def test_orphan_rejected_even_with_a_matching_old_manifest(self):
        old = copy.deepcopy(DATA)
        old["groups"] = [g for g in old["groups"] if g["key"] != "path"]
        source = re.sub(r"\\begin\{assumption\}\{Iterate sequence\}\{path\}\s*"
                        + re.escape(PATH) + r"\s*\\end\{assumption\}", lambda _: PATH, TEX)
        self.assertNotEqual(source, TEX)
        with self.assertRaisesRegex(ValueError, "named assumption"):
            check_rows(source, old)
        with self.assertRaisesRegex(ValueError, "named assumption"):
            check_proofs(source)

    def test_declaration_subjects_and_types(self):
        for expr, expected in [
            (r"f\colon X\to Y", {"f"}),
            (r"d\in N,\quad U\subseteq R^{d}", {"d", "U"}),
            (r"A\colon M\times I\times X\to 2^{U}", {"A"}),
            (r"U\colon M\to 2^{V}", {"U"}),
            (r"(x_i)_{i\in I}\in X^I", {"x"}),
            (r"(x_{i,j})_{(i,j)\in J}\in X^J", {"x"}),
            (r"(x_{i})_{i\in I}\in\prod_{i\in I}X_i", {"x"}),
            (r"x\in\{y\in X\mid\forall i\in I\colon P(y,i)\}", {"x"}),
            (r"(X,d)\ \Term{metric}{be a metric space}", {"X", "d"}),
            (r"k,N\in I,\\\varepsilon\in[0,1)", {"k","N",r"\varepsilon"}),
        ]:
            with self.subTest(expr=expr):
                self.assertEqual(declaration_heads(expr, "example"), expected)
        for expr in [r"p", r"\exists p\in X\colon T(p)=p", r"\forall i\in I\colon x_i",
                     r"\forall l\in M\ \forall n\in I\colon A_{n}^{l}\colon X\to 2^{U}",
                     r"\forall l\in M\colon U(l)\subseteq V", r"x\in X,\\\forall j\in I\colon z_j\in X",
                     r"(x_i)_{j\in I}\in X^I", r"(x_i)_{i\in }\in X^I", r"(x_i)_{i\in I}",
                     r"(x_{i,j})_{(j,i)\in J}\in X^J", r"(x_{i,i})_{(i,i)\in J}\in X^J",
                     r"p\in X,\quad T(p)=p", r"x\in X \land P(x)", r"x\in "]:
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                declaration_heads(expr, "example")

    def test_let_names_a_family_and_binds_only_its_index(self):
        original = r"(x_{i})_{i \in \mathbb{N}_{0}} \in X^{\mathbb{N}_{0}}"
        self.assertIn(PATH, TEX)
        tex = TEX.replace(PATH, r"\Let{path}{" + original + "}")
        self.assertEqual(audit_note(tex, DATA).conditions, audit_note(TEX, DATA).conditions)
        self.assertEqual(math_symbols(r"(x_{i,j})_{(i,j)\in J}\in X^J", True), {"x", "J", "X"})
        self.assertEqual(math_symbols(original, True), {"x", r"\mathbb{N}", "X"})
        self.assertEqual(math_symbols(r"(x_i)_{i\in I}\in X^I,\quad P(i)", True),
                         {"x", "I", "X", "P", "i"})
        self.assertEqual(math_symbols(r"(x_i)_{i\in I(i)}\in X^I", True), {"x", "i", "I", "X"})
        mapped = tex.replace(original, r"x\colon\mathbb{N}_{0}\to X")
        self.assertEqual(audit_note(mapped, DATA).conditions, audit_note(TEX, DATA).conditions)
        families = (r"\FormulaParts{}{\FormulaPart{a}{" + original +
                    r"}\FormulaPart{b}{z\colon\mathbb{N}_{0}\to X}}")
        data = copy.deepcopy(DATA)
        data["entries"]["path"]["introduces"].append("z")
        note = audit_note(tex.replace(original, families), data)
        self.assertEqual(note.symbols["z"], "path")
        for bad in [families.replace(r"z\colon", r"z_{i}\colon"),
                    families.replace("{}", r"{\forall i\in\mathbb{N}_{0}\colon}"),
                    families.replace("{}", r"{\exists i\in\mathbb{N}_{0}\colon}")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit_note(tex.replace(original, bad), data)
        self.reject([
            (original, r"\forall i \in \mathbb{N}_{0} \colon x_{i} \in X"),
            (original, r"\FormulaRows{\forall i\in\mathbb{N}_{0}\colon\\x_i\in X}"),
            (original, original.replace("i \\in", "j \\in")),
            (original, original.replace(r"X^{\mathbb{N}_{0}}", "Y^{i}")),
            (r"\ProofLine{Let}{\eta", r"\ProofLine{Let}{\forall i\in X\colon\eta"),
            (r"\Let{space}", r"\Introduce{space}"),
            (r"\ProofLine{Let}", r"\ProofLine{Introduce}"),
        ], tex)

    def test_index_headers_bind_left_to_right(self):
        for header, local, deps in [
            (r"i,j\in I", {"i", "j"}, {"I"}),
            (r"i\in\varnothing", {"i"}, set()),
            (r"(i,j)\in J", {"i", "j"}, {"J"}),
            (r"i\in I,\quad j\in J_i, k\in K_{i,j}", {"i", "j", "k"}, {"I", "J", "K"}),
            (r"(\ell,n)\in M\times I", {r"\ell", "n"}, {"M", "I"}),
            (r"i\in [0,1), (j,k)\in H(i,t)", {"i", "j", "k"}, {"H", "t"}),
            (r"i\in\{s\in I\mid s>0\}, j\in J_i", {"i", "j"}, {"I", "J"}),
        ]:
            with self.subTest(header=header):
                self.assertEqual(family_indices(header, "test"), (local, deps))
        for header in ["", "i", r"i\in ", r"i\in I,", r"i\in I, j", r"(i,i)\in J",
                       r"i\in I, i\in J", r"i\in I_i", r"i\in I_j, j\in J",
                       r"i,j\in I_i", r"i\in I\colon", r"\forall i\in I", r"i\in I, j>0",
                       r"i\in I\land i>0", r"i\in I\in J", r"i\in I\\j\in J", r"\in\in I"]:
            with self.subTest(header=header), self.assertRaises(ValueError):
                family_indices(header, "test")

    def test_for_let_declares_only_the_families(self):
        for header, body in [
            (r"i,j\in I", r"x_{i,j}, y_{i,j}\in X_{i,j}"),
            (r"(i,j)\in J", r"(x_{i,j}, y_{i,j})\ \Term{metric}{be a metric space}"),
            (r"i\in I, j\in J_i", r"x_{i,j}\in X_{i,j}, y(i,j)\subseteq Y_j"),
            (r"(\ell,n)\in M\times I", r"x_n^\ell\colon X\to Y,\quad y^\ell_n\in Y"),
            (r"(i,j,k)\in J", r"x_{i,j,k}\in X, y(i,j,k)\colon X\to X"),
        ]:
            with self.subTest(body=body):
                indices, _ = family_indices(header, "test")
                self.assertEqual(declaration_heads(body, "test", indices), {"x", "y"})
        data = copy.deepcopy(DATA)
        data["entries"]["path"]["introduces"].append("y")
        source = TEX.replace(PATH, r"\ForLet{path}{i,j\in\mathbb{N}_0}"
                                   r"{\FormulaRows{x_{i,j}\in X,\\y_{i,j}\in X}}")
        note = audit_note(source, data)
        self.assertEqual(note.symbols["y"], "path")
        self.assertNotIn("j", note.symbols)
        self.assertEqual(note.conditions["path"], {"space", "path"})  # D5 is a definition.
        with self.assertRaisesRegex(ValueError, "undeclared"):
            audit_note(source.replace(r"x_{i + 1}", r"x_{i + j}"), data)
        for missing in ["powers", "space"]:
            bad = copy.deepcopy(data)
            bad["entries"]["path"]["needs"].remove(missing)
            with self.assertRaisesRegex(ValueError, "missing dependency"):
                audit_note(source, bad)
        data["entries"]["path"]["introduces"].append("i")
        with self.assertRaisesRegex(ValueError, "introduced symbols"):
            audit_note(source, data)

    def test_dependent_family_premises(self):
        front = TEX.split(r"\section*{Sources of definitions}", 1)[0]
        tex = front + r"""\MainStatements
\section{Indexed sets}
\begin{assumption}{Domains}{domains}
  \Let{outer}{I\ \text{be a set}}
  \ForLet{middle}{i\in I}{J_i\ \text{be a set}}
  \ForLet{inner}{i\in I, j\in J_i}{K_{i,j}\ \text{be a set}}
\end{assumption}
\begin{assumption}{Indexed array}{array}
  \ForLet{array}{i\in I, j\in J_i, k\in K_{i,j}}{a_{i,j,k}\in\mathbb{R}}
\end{assumption}
\begin{lemma}{Nonnegative squares}{squares}
  \Premises{domains,array}
  \Conclusion[positive]{\forall i\in I\ \forall j\in J_i\ \forall k\in K_{i,j}\colon a_{i,j,k}^2\ge 0}
\end{lemma}
\Proofs
\MainProofs
\begin{noteproof}{squares}
  \ProofLine[\EntryRef{domains},\EntryRef{array}]{Then}{\EqRef{positive}}
\end{noteproof}
\end{document}"""
        data = {
            "groups": [{"key": "domains", "members": ["outer", "middle", "inner"]},
                       {"key": "array", "members": ["array"]}],
            "entries": {
                "outer": {"introduces": ["I"], "needs": []},
                "middle": {"introduces": ["J"], "needs": ["outer"]},
                "inner": {"introduces": ["K"], "needs": ["outer", "middle"]},
                "array": {"introduces": ["a"], "needs": ["outer", "middle", "inner"]},
            },
            "clauses": [{"name": "squares", "references": ["domains", "array"],
                         "premises": ["outer", "middle", "inner", "array"]}],
        }
        note = audit_note(tex, data)
        self.assertEqual(note.labels["inner"], ("A1(c)", "Domains"))
        self.assertEqual(note.labels["array"], ("A2", "Indexed array"))
        self.assertEqual(set(note.symbols), {"I", "J", "K", "a"})
        self.assertEqual(check_rows(tex, data)["squares"], list(data["entries"]))
        with self.assertRaisesRegex(ValueError, "missing prerequisites"):
            audit_note(tex.replace("{domains,array}", "{outer,middle,array}"), data)
        with self.assertRaisesRegex(ValueError, "undeclared"):
            audit_note(tex.replace(r"\forall k\in K_{i,j}", ""), data)

    def test_for_let_rejects_wrong_scope_or_role(self):
        self.reject([(PATH, replacement) for replacement in [
            r"\ForLet{path}{i\in Z}{x_i\in X}",
            r"\ForLet{path}{i\in x}{x_i\in X}",
            r"\ForLet{path}{i\in X}{i_i\in X}",
            r"\ForLet{path}{i\in X}{x\in X_i}",
            r"\ForLet{path}{i,j\in X}{x_i\in X_j}",
            r"\ForLet{path}{i,j\in X}{x_i+j\in X}",
            r"\ForLet{path}{i\in X}{x_{i+1}\in X}",
            r"\ForLet{path}{(i,j)\in X}{x_{i,j},y_i\in X}",
            r"\ForLet{path}{i\in X}{x_i:=p}",
            r"\ForLet{path}{i\in X}{x_i\in X,\quad x_i=p}",
            r"\ForLet{path}{i\in X}{\exists x_i\in X\colon T(x_i)=x_i}",
            r"\ForLet{path}{i\in X}{\forall j\in X\colon x_i\in X}",
            r"\For{i\in X}\Let{path}{x_i\in X}",
            r"\Let{path}{x_i\in X\text{ for }i\in X}",
        ]])

    def test_indexed_group_and_proof_declarations(self):
        point = r"\Let{point}{p \in X}"
        # Change only the declaration in this syntax fixture to exercise A4(a).
        grouped = TEX.replace(point, r"\ForLet{point}{i\in X}{p_i\in X}")
        note = audit_note(grouped, DATA)
        self.assertEqual(note.labels["point"], ("A4(a)", "Fixed point"))
        self.assertEqual(note.groups, audit_note(TEX, DATA).groups)
        step = r"\ProofLine{Let}{\eta"
        proof = r"\ProofForLet[\EntryRef{space}]{i\in X,j\in X}{y_{i,j}\in X}"
        local = TEX.replace(step, proof + step)
        self.assertEqual(audit_note(local, DATA).symbols, audit_note(TEX, DATA).symbols)
        self.assertEqual(check_proofs(local)["proofs"], 3)
        self.reject([(step, bad + step) for bad in [
            proof.replace("y_{i,j}", "y_i"), proof.replace("j\\in X", "i\\in X"),
            proof.replace(r"i\in X", r"i\in [0,N]"), proof.replace("{space}", "{unknown}"),
            r"\ProofLine{ForLet}{y_i\in X}", r"\ForLet{local}{i\in X}{y_i\in X}",
        ]])

    def test_let_uses_be_and_assertions_keep_is(self):
        self.reject([("be a metric space", "is a metric space"),
                     ("be a metric space", "are metric spaces")])
        bare = self.formula_example()
        self.assertIn(r"\text{be a set}", bare)
        with self.assertRaises(ValueError):
            audit_note(bare.replace("be a set", "is a set"), self.axiom_manifest())
        # The same type can occur in a predicate about previously given data.
        assertion = TEX.replace("T(p) = p", r"(X, d)\ \Term{metric}{is a metric space}")
        manifest = copy.deepcopy(DATA)
        manifest["entries"]["invariance"]["needs"] = ["space"]
        audit_note(assertion, manifest)
        with self.assertRaises(ValueError):
            audit_note(assertion.replace("is a metric space", "be a metric space"), manifest)
        nested = TEX.replace(r"\Let{point}{p \in X}",
                             r"\Let{point}{p \in \{y\in X\mid (X,d)\ \Term{metric}{is a metric space}\}}")
        audit_note(nested, DATA)
        with self.assertRaises(ValueError):
            audit_note(nested.replace("is a metric space", "be a metric space"), DATA)

    def formula_example(self):
        axioms = re.findall(r"```tex\n(.*?)\n```", GUIDE, re.S)[0]
        front = TEX.split(r"\section*{Sources of definitions}", 1)[0]
        body = TEX[TEX.index(r"\MainStatements"):]
        line = next(s for s in body.splitlines() if r"\Let{space}" in s)
        return front + body.replace(line, "  " + axioms, 1)

    def axiom_manifest(self):
        data = copy.deepcopy(DATA)
        members = ["carrier", "axioms"]
        data["groups"][0]["members"] = members
        entries = data["entries"]
        data["entries"] = {"carrier": entries.pop("space"),
                           "axioms": {"introduces": [], "needs": ["carrier"]}, **entries}
        for entry in entries.values():
            entry["needs"] = ["carrier" if key == "space" else key for key in entry["needs"]]
        for clause in data["clauses"]:
            clause["premises"][:1] = members
        return data

    def test_explicit_axioms_without_a_bibliography(self):
        note = audit_note(self.formula_example(), self.axiom_manifest())
        self.assertFalse(note.sources)
        self.assertFalse(note.book_keys)
        self.assertEqual(note.labels["axioms"][0], "A1(b)")
        for clause in DATA["clauses"]:
            self.assertEqual(note.clauses[clause["name"]]["references"], clause["references"])

    def test_proof_source_without_named_definitions(self):
        book = re.findall(r"```tex\n(.*?)\n```", GUIDE, re.S)[1]
        basis = r"\Basis{Berry--Esseen}{Shevtsova 2011}{Cor. 1}"
        self.assertIn(basis, GUIDE)
        # Only the syntax and the source key are under test here.
        tex = self.formula_example().replace(r"\MainStatements", book + "\n" + r"\MainStatements")
        tex = tex.replace(r"\ProofBy{", r"\ProofBy{" + basis + ", ", 1)
        self.assertEqual(audit_note(tex, self.axiom_manifest()).uses["Berry--Esseen"], 1)
        for bad in [tex.replace("Cor. 1", "Thm. 15.51"), tex.replace(book, ""),
                    tex.replace("Cor. 1", "Cor.~1"), tex.replace("Cor. 1", "Corollary 1"),
                    tex.replace("page=3", "page=4")]:
            with self.assertRaises(ValueError):
                audit_note(bad, self.axiom_manifest())

    def test_registered_results_in_both_citation_formats(self):
        # Synthetic citations exercise the grammar, not mathematical applicability.
        books = {s["source"]: s["textbook_edition"] for s in table(ROOT, "sources")}
        for row in table(ROOT, "results"):
            name, source, loc = row["name"], row["source"], row["locator"]
            with self.subTest(name=name, source=source):
                book = rf"\Book{{{source}}}{{{books[source]}}}"
                basis = rf"\Basis{{{name}}}{{{source}}}{{{loc}}}"
                tex = self.formula_example().replace(r"\MainStatements", book + "\n" + r"\MainStatements")
                tex = tex.replace(r"\ProofBy{", r"\ProofBy{" + basis + ", ", 1)
                self.assertEqual(audit_note(tex, self.axiom_manifest()).uses, {name: 1})
                legacy = (r"\section{Proofs}\begin{proof}\textbf{Then} \textit{" + name +
                          "} [" + source + ", " + loc.replace(". ", ".~") +
                          r"] \(1 = 1\).\end{proof}\end{document}")
                self.assertEqual(check_proofs(legacy)["standard_results"], {name: 1})
                with self.assertRaises(ValueError):
                    audit_note(tex.replace(basis, basis.replace(name, name + r"\emph{x}")), self.axiom_manifest())

    def test_english_status_in_both_checkers(self):
        accepted = approved_terms(ROOT)
        self.assertIn(("metric space", "Lebl 2026"), accepted)
        self.assertNotIn(("Brownian motion", "Klenke 2014"), accepted)
        self.assertTrue(all(source in {r["source"] for r in table(ROOT, "sources")}
                            for _, source in accepted))
        legacy = r"\section{Proofs}\begin{proof}\textbf{Then} \(1 = 1\).\end{proof}\end{document}"
        self.assertEqual(check_proofs(legacy)["logic"]["Then"], 1)
        for status in ["formula-only", "unknown"]:
            def rows(folder, key):
                data = table(folder, key)
                if key == "terms":
                    for row in data:
                        if row["term"] == "metric space":
                            row["use"] = status
                return data
            with self.subTest(status=status), patch("check_proof_language.table", rows):
                with self.assertRaises(ValueError):
                    audit_note(TEX, DATA)
                if status == "unknown":
                    with self.assertRaises(ValueError):
                        check_proofs(legacy)

    def test_local_proof_reasons_preserve_dependencies(self):
        start = r"\begin{noteproof}{estimate}"
        lines = r"""
  \ProofBy{\EntryRef{space}, \EntryRef{point}}{d(p,p)=0}
  \ProofSince{T(p)=p}{d(p,T(p))=d(p,p)}
  \ProofSince{[\forall x,y\in X\colon d(x,y)\ge 0]}{d(p,T(p))\ge 0}
  \ProofSince{[q<1\Longrightarrow q<2]\land[q<2\Longrightarrow q<3]}{q<1\Longrightarrow q<3}
  \ProofByDisplay{\EntryRef{residual}}{\FormulaRows{\forall x\in X\colon\\r(x)=d(x,T(x))}}
  \ProofSinceDisplay{q\in[0,1)}{\FormulaRows{1-q>0\\\land 1+q>0}}
"""
        self.assertIn(start, TEX)
        source = TEX.replace(start, start + lines)
        original = audit_note(TEX, DATA)
        note = audit_note(source, DATA)
        self.assertEqual(note.deps, original.deps)
        self.assertEqual(note.clauses, original.clauses)
        counts = check_proofs(source)
        self.assertEqual(counts["proofs"], 3)
        self.assertEqual(counts["inferences"], {
            "Since": original.inferences["Since"] + 4, "By": original.inferences["By"] + 2,
            "Then": original.inferences["Then"]})
        # A numbered conclusion is available only in its own clause.
        claim = r"\ProofSince{1-q>0}{\EqRef{distance}}"
        source = TEX.replace(r"\end{noteproof}", claim + r"\end{noteproof}", 1)
        audit_note(source, DATA)
        self.reject([(claim, claim.replace("{distance}", "{limit}"))], source)
        # Older cited inferences remain usable when upgrading the class.
        for line in [r"\ProofLine[\EntryRef{factor}]{Then}{q<1}",
                     r"\ProofDisplay[\EntryRef{factor}]{q<1}",
                     r"\ProofAligned[\EntryRef{factor}]{&q<1}"]:
            with self.subTest(line=line):
                self.assertEqual(audit_note(TEX.replace(start, start + line), DATA).deps, note.deps)

    def test_by_requires_traceable_references(self):
        start = r"\begin{noteproof}{estimate}"
        for command in [r"\ProofBy", r"\ProofByDisplay"]:
            self.reject([(start, start + command + "{" + refs + "}{q<1}") for refs in [
                "", " ", "A2", "Step 1", "q<1", r"\EntryRef{unknown}",
                r"\EntryRef{factor},", r",\EntryRef{factor}",
                r"\EntryRef{factor},,\EntryRef{rate}", r"\EntryRef{factor}\EntryRef{rate}",
                r"\ResultRef{estimate}", r"\EqRef{distance}", r"\StepRef{1}",
                r"\EntryRef{vanishing}", r"\EntryRef{defect}",
                r"\Basis{Measure uniqueness}{Klenke 2014}{Lemma 0}",
            ]])
        # The main proof already uses the supplementary lemma.
        header = r"\begin{noteproof}{variation}"
        self.reject([(header, header + r"\ProofBy{\ResultRef{estimate}}{1=1}")])
        # Older calls that render as By cannot cite the target as a premise.
        self.reject([(start, start + line) for line in [
            r"\ProofLine[\EqRef{distance}]{Then}{q<1}",
            r"\ProofDisplay[\EqRef{distance}]{q<1}",
            r"\ProofAligned[\EntryRef{factor},\EqRef{distance}]{&q<1}",
        ]])

    def test_since_requires_one_mathematical_fact(self):
        start = r"\begin{noteproof}{estimate}"
        for command in [r"\ProofSince", r"\ProofSinceDisplay"]:
            self.reject([(start, start + command + "{" + fact + "}{1-q>0}") for fact in [
                "", " ", "q", "as above", r"\text{by hypothesis}", "q:=0",
                r"\EntryRef{factor}", r"\EqRef{distance}", r"\EntryRef{factor}\colon q<1",
                "q<", "=q", "q<1, q>0", r"\forall x,y\in X\colon d(x,y)\ge 0",
                r"\FormulaRows{q\ge0\\\land q<1}", r"q<1\Longrightarrow 1-q>0\Longrightarrow q<1",
            ]])
            self.reject([(start, start + command + "{q<1}{q<1}")])
        # The first argument must be checked in the same clause as the conclusion.
        part = r"\ProofPart{b}"
        self.reject([(part, part + line) for line in [
            r"\ProofSince{\varepsilon>0}{1>0}", r"\ProofSince{1>0}{\varepsilon>0}",
            r"\ProofBy{\EntryRef{window}}{1>0}", r"\ProofBy{\EntryRef{factor}}{\varepsilon>0}",
        ]])

    def test_reasons_are_proof_only_and_require_a_conclusion(self):
        start = r"\begin{noteproof}{estimate}"
        for reason in [r"\ProofBy{\EntryRef{factor}}", r"\ProofByDisplay{\EntryRef{factor}}",
                       r"\ProofSince{q<1}", r"\ProofSinceDisplay{q<1}"]:
            self.reject([(start, start + reason + "{" + claim + "}") for claim in [
                "", "q", "q<", "=q", "therefore", "q:=0", r"\EntryRef{factor}", r"\EqRef{finite}",
                r"\EqRef{distance}=0", r"q<1\land\EntryRef{factor}", "q<1, 1-q>0",
            ]])
            self.reject([(heading, heading + reason + "{1-q>0}") for heading in [
                r"\MainStatements", r"\SupplementaryResults",
            ]])
        self.reject([(start, start + line) for line in [
            r"\ProofLine{By}{q<1}", r"\ProofLine{Since}{q<1}",
            r"\ProofSince{q<1}\ProofLine{Then}{1-q>0}",
        ]])

    def test_fixed_guide_heading(self):
        heading = "## Fixed reading guide\n"
        self.assertEqual(SPEC.count(heading), 1)
        for changed in (SPEC.replace(heading, ""), SPEC + "\n" + heading):
            with self.assertRaises(ValueError):
                template(changed)

    def test_fixed_guide_connectives(self):
        guide = template(SPEC)
        for reading in (
            r"\(\land\)~and", r"\(\lor\)~or (possibly both)", r"\(\neg\)~not",
            r"\(\Longrightarrow\)~implies", r"\(\Longleftrightarrow\)~if and only if",
        ):
            with self.subTest(reading=reading):
                self.assertEqual(guide.count(reading), 1)
                with self.assertRaises(ValueError):
                    check_guide(TEX.replace(reading, "", 1), SPEC)

    def test_shared_premises_preserve_the_full_manifest(self):
        compact = audit_note(TEX, DATA)
        self.assertEqual(compact.shared, {"iteration": ["space", "map", "fixed", "path"]})
        self.assertEqual((compact.printed_count, compact.star_count), (11, 2))
        self.assertEqual(sum(len(c["premises"]) for c in compact.clauses.values()), 25)
        full = TEX.replace(SHARED, "").replace(r"\Premises{*,", r"\Premises{space,map,fixed,path,")
        explicit = audit_note(full, DATA)
        self.assertEqual((explicit.printed_count, explicit.star_count), (15, 0))
        self.assertEqual(explicit.clauses, compact.clauses)
        self.assertEqual(explicit.labels, compact.labels)
        self.assertEqual(explicit.deps, compact.deps)
        second = r"\Premises{space,map,fixed,path,vanishing}"
        self.reject([
            (second, SECOND),
            (second, r"\Premises{vanishing}"),
            (second, r"\Premises{space,self,rate,fixed,path,vanishing}"),
            (second, r"\Premises{space,fixed,map,path,vanishing}"),
        ], full)
        # The independent ledger must still list the complete premises.
        for field in ("references", "premises"):
            data = copy.deepcopy(DATA)
            data["clauses"][2][field] = ["vanishing"]
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit_note(TEX, data)

    def test_supplementary_shared_premises_and_partial_group(self):
        # A2(a) belongs to both clauses. Only (b) also uses A2(b,c).
        lemma = r"""\begin{lemma}{Pointwise estimates}{pointwise}
  \SharedPremises{space,self,point}
  \ResultPart{a}\Premises{*}\Conclusion{r(p)=d(p,T(p))}
  \ResultPart{b}\Premises{*,factor,rate}\Conclusion{\forall x\in X\colon d(T(x),T(p))\le q\,d(x,p)}
\end{lemma}
"""
        proof = r"""\begin{noteproof}{pointwise}
  \ProofPart{a}\ProofLine[\EntryRef{residual},\EntryRef{point}]{Then}{r(p)=d(p,T(p))}
  \ProofPart{b}\ProofLine[\EntryRef{rate}]{Then}{\forall x\in X\colon d(T(x),T(p))\le q\,d(x,p)}
\end{noteproof}
"""
        tex = TEX.replace(r"\Proofs", lemma + r"\Proofs")
        tex = tex.replace(r"\end{document}", proof + r"\end{document}")
        data = copy.deepcopy(DATA)
        for part, keys in [("a", ["space", "self", "point"]),
                           ("b", ["space", "self", "factor", "rate", "point"])]:
            data["clauses"].append({"name": "pointwise:" + part, "references": keys, "premises": keys})
        note = audit_note(tex, data)
        self.assertEqual(note.shared["pointwise"], ["space", "self", "point"])
        self.assertEqual((note.printed_count, note.star_count), (16, 4))
        self.assertEqual(check_rows(tex, data)["pointwise:a"], ["space", "self", "point"])
        with self.assertRaises(ValueError):
            audit_note(tex.replace(r"\Premises{*}\Conclusion", r"\Then"))

        # Compare expanded members even without a manifest. The printed keys
        # "self" and "map" differ, yet A2(a) occurs in both parts.
        incomplete = lemma.replace("{space,self,point}", "{space,point}").replace(
            "{*}", "{*,self}").replace("{*,factor,rate}", "{*,map}")
        with self.assertRaises(ValueError):
            audit_note(tex.replace(lemma, incomplete))
        with self.assertRaises(ValueError):
            audit_note(tex.replace(proof, proof.replace("{residual}", "{map}")), data)

    def test_shared_header_and_star_are_local_and_explicit(self):
        self.reject([
            (SHARED, ""),
            (SHARED, SHARED + SHARED),
            (SHARED, r"\SharedPremises{}"),
            (SHARED, r"\SharedPremises{space,self,map,fixed,path}"),
            (SHARED, r"\SharedPremises{space,fixed,map,path}"),
            (SHARED, r"\SharedPremises{space,map,fixed,path,defect}"),
            (SHARED, r"\SharedPremises{*,space,map,fixed,path}"),
            (FIRST, r"\Premises{window,*}"),
            (FIRST, r"\Premises{*,*,window}"),
            (FIRST, r"\Premises{*,rate,window}"),
            (FIRST, r"\Premises{*,bound,interval}"),
            (FIRST, r"\Premises{*,}"),
            (SECOND, r"\Premises{space,map,fixed,path,vanishing}"),
            (r"\Premises{space,self}", r"\Premises{*}"),
            (r"\EntryRef{vanishing}", r"\EntryRef{*}"),
            (r"\Conclusion[limit]{", r"\Conclusion[limit]{(*)"),
            (r"\ProofLine{Then}{b_{0}", r"\ProofLine{Then}{(*)b_{0}"),
        ])
        late = TEX.replace(SHARED, "").replace(FIRST, SHARED + FIRST)
        with self.assertRaises(ValueError):
            audit_note(late)
        # A header cannot be used for a single part, even with a matching proof.
        single = TEX.replace(r"\Premises{space,self}",
                             r"\SharedPremises{space,self}\ResultPart{a}\Premises{*}")
        single = single.replace(r"\begin{noteproof}{variation}", r"\begin{noteproof}{variation}\ProofPart{a}")
        with self.assertRaises(ValueError):
            audit_note(single)
        # Ordinary mathematical stars are still valid.
        audit_note(TEX.replace("c_{0} = 1", "c_{0}^* = 1"), DATA)

    def test_no_implicit_if_or_inheritance(self):
        self.reject([
            (r"\ResultPart{b}", ""),
            (r"\ResultPart{a}", r"\Premises{space,map,fixed,path}\ResultPart{a}"),
            (SECOND, SECOND + SECOND),
            (SECOND, ""),
            (SECOND, r"\Premises{vanishing}"),
            (SECOND, FIRST),
            (SECOND, r"\Premises{*,window,vanishing}"),
            (SECOND, r"\Premises{*,defect,vanishing}"),
            (SECOND, r"\Premises{*,\eqref{finite}}"),
            (r"\EntryRef{vanishing}", r"\EntryRef{window}"),
            (r"c_{0} = 1", r"c_{0} = \varepsilon"),
            (r"\PartRef{iteration}{a}", r"\StepRef{2}"),
            (r"\Conclusion[limit]", r"\Then"),
            (r"\Conclusion[limit]{", r"\Conclusion[limit]{\varepsilon + "),
        ])

    def test_multiline_entries_keep_their_dependencies(self):
        old = r"\lim_{i \to \infty} d(x_{i}, p) = 0"
        rows = r"\FormulaRows{\lim_{i \to \infty} d(x_{i}, p)\\= 0}"
        proof_rows = r"\FormulaRows{r(p)\\= 0}"
        tex = TEX.replace(old, rows).replace("r(p) = 0", proof_rows)
        self.assertIn(rows, tex)
        self.assertIn(proof_rows, tex)
        self.assertEqual(audit_note(tex, DATA).clauses, audit_note(TEX, DATA).clauses)
        alternate = tex.replace(rows, rows.replace(r"\\", r"\ClauseBreak "))
        self.assertIn(r"\ClauseBreak", alternate)
        self.assertEqual(audit_note(alternate, DATA).clauses, audit_note(tex, DATA).clauses)
        # A new row cannot borrow a condition from the other clause.
        with self.assertRaisesRegex(ValueError, "missing conditions"):
            audit_note(tex.replace(rows, rows[:-1] + r" + \varepsilon}"), DATA)
        matrix = r"\begin{pmatrix}1&2\\3&4\end{pmatrix}"
        cases = r"\begin{cases}0,&q=0,\\1,&q>0\end{cases}"
        for block in (matrix, cases):
            with self.subTest(block=block):
                audit_note(TEX.replace("r(p) = 0", r"\FormulaRows{r(p)\\= " + block + "}"), DATA)

    def test_reject_ambiguous_rows_and_punctuation(self):
        old = r"\lim_{i \to \infty}\delta_{i} = 0"
        bad = [r"\begin{aligned}&1\\&2\end{aligned}", r"\begin{lgathered}1\\2\end{lgathered}",
               r"\begin{aligned}[t]1\\2\end{aligned}", r"1\\2", r"\FormulaRows{1}",
               r"\FormulaRows{\\2}", r"\FormulaRows{1\\\\2}", r"\FormulaRows{1\\2\\}",
               r"\FormulaRows{1\\[2pt]2}", r"\FormulaRows{1\\&2}", r"\FormulaRows{1\\2} + 3",
               r"\FormulaRows{1\\\FormulaRows{2\\3}}", r"\FormulaRows{1\\2.}", old + ".",
               r"\begin{cases}0,&q=0,\\1,&q>0.\end{cases}",
               r"\begin{pmatrix}1\\2\end{bmatrix}", r"1\ClauseBreak 2",
               r"\FormulaRows{1\ClauseBreak}", r"\FormulaRows{1\\\ClauseBreak 2}",
               r"\FormulaRows{1\\\begin{cases}0,&x=0,\ClauseBreak 1,&x>0\end{cases}}"]
        self.reject([(old, expr) for expr in bad] + [
            (r"\ProofAligned[", r"\ProofDisplay["),
            ("r(p) = 0", r"\begin{aligned}r(p)\\=0\end{aligned}"),
            (r"\Conclusion[limit]{", r"\Conclusion[limit]{\FormulaRows{1\\2}"),
        ])

    def test_local_scope_ends_at_the_matching_delimiter(self):
        for left, right in [("[", "]"), ("(", ")"), (r"\left[", r"\right]")]:
            expr = left + r"\forall x \in X \colon P(x)" + right + r" \land Q(x)"
            with self.subTest(expr=expr):
                self.assertEqual(math_symbols(expr, True), {"P", "Q", "X", "x"})
        self.assertEqual(math_symbols(
            r"\forall x\in X\colon [\exists y\in Y(x)\colon x=y]\land y=x", True),
            {"X", "Y", "y"})
        self.assertEqual(math_symbols(
            r"[\forall x \in X \colon P(x)]\land[\forall x \in Y \colon Q(x)]", True),
            {"P", "Q", "X", "Y"})
        self.reject([(r"\forall x \in X \colon r(x)",
                      r"[\forall x \in X \colon r(x)=0] \land r(x)")])

    def test_layout_never_closes_a_quantifier(self):
        for sep in [r"\land", r"\Longrightarrow", r",\quad", r",\\", r",\ClauseBreak "]:
            with self.subTest(sep=sep):
                body = r"\forall x\in X\colon P(x)" + sep + " Q(x)"
                if "Break" in sep or r"\\" in sep:
                    body = formula_body(r"\FormulaRows{" + body + "}", "example")
                self.assertEqual(math_symbols(body, True), {"P", "Q", "X"})

    def test_logical_boundaries_in_statements_and_proofs(self):
        # The two bracketings can have different truth values. Never guess one.
        for old in (r"d(T(x), T(y)) \le q\,d(x, y)", "r(p) = 0"):
            for body in (r"[q<1\land q\ge0]\Longrightarrow q<2",
                         r"q<1\Longrightarrow[q\ge0\land q<2]",
                         r"q<1\lor[q\ge0\land q<2]",
                         r"q<1\land[\forall y\in X\colon d(y,y)=0]",
                         r"\exists y\in X\colon d(y,y)=0\land d(y,T(y))\ge0"):
                with self.subTest(old=old, body=body):
                    audit_note(TEX.replace(old, body, 1), DATA)
            for bad in (r"q<1\land q\ge0\Longrightarrow q<2",
                        r"q<1\Longrightarrow q\ge0\lor q<2",
                        r"q<1\land q\ge0\lor q<2",
                        r"q<1\lor\exists y\in X\colon d(y,y)=0",
                        r"q<1\land\forall y\in X\colon d(y,y)=0"):
                with self.subTest(old=old, body=bad), self.assertRaisesRegex(ValueError, "bracket"):
                    audit_note(TEX.replace(old, bad, 1), DATA)

    def test_logic_rows_keep_operands_and_shared_witnesses(self):
        expr = (r"\FormulaRows{\exists y\in X\colon\\"
                r"\LogicIndent [P(y)\Longrightarrow Q(y)]\\"
                r"\LogicIndent \land [\forall x\in Y\colon\\"
                r"\LogicIndent\LogicIndent R(x,y)]}")
        free = math_symbols(formula_body(expr, "test"), True)
        self.assertEqual(free, {"X", "P", "Q", "Y", "R"})
        for br in (r"\\", r"\ClauseBreak "):
            for op in (r"\land", r"\lor", r"\wedge", r"\vee"):
                ok = r"\FormulaRows{P" + br + op + " Q}"
                self.assertEqual(math_symbols(formula_body(ok, "test"), True), {"P", "Q"})
                bad = r"\FormulaRows{P" + op + br + " Q}"
                with self.assertRaisesRegex(ValueError, "before the connective"):
                    formula_body(bad, "test")
        for bad in (r"\FormulaRows{\LogicIndent P\\Q}",
                    r"\FormulaRows{P\\Q\LogicIndent R}",
                    r"\FormulaRows{P\\\LogicIndent}",
                    r"\FormulaRows{P\\\land Q\\\LogicIndent\land R}",
                    r"\FormulaRows{P\Longrightarrow\\\LogicIndent Q\\\LogicIndent\land R}"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                formula_body(bad, "test")
        with self.assertRaises(ValueError):
            formula_body(r"&P\lor\\&Q", "test", aligned=True)
        with self.assertRaises(ValueError):
            formula_parts(r"\FormulaParts{}{\FormulaPart{a}{P\land\\Q}\FormulaPart{b}{R}}", "test")

    def test_compound_definition_heads(self):
        expr = r"""\FormulaParts{}{
          \FormulaPart{a}{\mathbb{N} := \{1,2,\ldots\},\quad \mathbb{N}_{0} := \mathbb{N}\cup\{0\}}
          \FormulaPart{b}{\forall k\in\mathbb{N},\ \forall v,w\in\mathbb{R}^k\colon
            v^{\top}w := \sum_{i=1}^k v_i w_i}
          \FormulaPart{c}{\forall k\in\mathbb{N},\ \forall v\in\mathbb{R}^k\colon
            \|v\| := \sqrt{v^{\top}v}}
          \FormulaPart{d}{0^{0} := 1,\quad
            \bigl(\forall k\in\mathbb{N},\ \forall f\in(\mathbb{R}^k)^{\varnothing}\colon
            \sum_{j\in\varnothing} f(j) := 0\bigr),\quad
            \forall f\in\mathbb{R}^{\varnothing}\colon \prod_{j\in\varnothing} f(j) := 1}}"""
        names = [r"\mathbb{N}", r"\mathbb{N}_0", r"\top", r"\|\cdot\|", "0^0", r"\sum", r"\prod"]

        def declare(text, heads):
            note = Audit(ROOT, {"entries": {"index": {"introduces": heads, "needs": []}}})
            note.labels["index"] = ("D1", "")
            note.formula(text, "index", "Define")
            return note

        note = declare(expr, names)
        self.assertEqual(list(note.symbols), names)
        indexed = (r"\mathbb{N} := \{1,2,\ldots\},\quad \mathbb{N}_0 := \mathbb{N}\cup\{0\},"
                   r"\quad\forall j\in\mathbb{N}_0\colon [j] := \{1,\ldots,j\}")
        self.assertEqual(declare(indexed, names[:1]).symbols, {r"\mathbb{N}": "index"})
        note.formula(r"0^0 \in \mathbb{N}_0", "use", "Then", set())
        self.assertEqual(set(note.readers), {r"\mathbb{N}", r"\mathbb{N}_0", "0^0"})
        for bad in [names[:i] + names[i+1:] for i in range(len(names))] + [
                names[:1], names + ["j"], names + [r"\sqrt"], names + ["0^0"]]:
            with self.subTest(heads=bad), self.assertRaises(ValueError):
                declare(expr, bad)
        for old, new in [(r"\|v\|", r"\|w\|"), ("f(j)", "f(k)"), ("w_i", "z_i"),
                         ("0^{0} := 1", "0^0 := 0^{0}"), (r"\prod", r"\sum"),
                         (r"\mathbb{N}_{0}", r"\mathbb{N}_{1}"), ("v,w", "v"),
                         (r"\sqrt{v^{\top}v}", r"\|v\|"), (r"\sqrt", r"\unknown"),
                         (r"\{1,2,\ldots\}", r"\{0^0\}")]:
            with self.subTest(change=new), self.assertRaises(ValueError):
                declare(expr.replace(old, new, 1), names)

    def test_usage_diagnostic_is_separate(self):
        custom = TEX.replace(r"\documentclass{theorynote}", r"\documentclass{article}")
        self.assertEqual(diagnose_usage(custom, DATA), DATA["clauses"])
        with self.assertRaises(ValueError):
            audit_note(custom, DATA)
        for text in [custom.replace(FIRST, r"\Premises{*,path,window}"),
                     custom.replace(SECOND, r"\Premises{vanishing}"),
                     custom.replace(FIRST, r"\Premises{*,unknown}"),
                     custom.replace(SHARED, ""), custom.replace(r"\ResultPart{b}", ""),
                     custom.replace(FIRST, r"\Premises{*,bound,interval}"),
                     custom.replace(r"\MainStatements", r"\MainStatements\Premises{space}")]:
            with self.assertRaises(ValueError):
                diagnose_usage(text, DATA)
        for field in ("name", "references", "premises"):
            data = copy.deepcopy(DATA)
            del data["clauses"][0][field]
            with self.assertRaises(ValueError):
                diagnose_usage(custom, data)

    def test_diagnose_visible_keys_even_when_expansion_agrees(self):
        src = r"""\begin{document}
        \begin{example}[Title]\label{st:x}
        \SharedPremises{space}\statementpart{st:x}{a}\Premises{*,self,factor,rate}
        \statementpart{st:x}{b}\Premises{*}\end{example}
        \begin{lemma}[Title]\label{y}\textbf{Then}\end{lemma}\end{document}"""
        data = dict(groups=DATA["groups"][:2], clauses=[
            dict(name="st:x:a", references=["space", "map"], premises=["space", "self", "factor", "rate"]),
            dict(name="st:x:b", references=["space"], premises=["space"]),
            dict(name="y", references=[], premises=[], unconditional=True)])
        a, b, c = diagnose_usage(src, data)
        self.assertEqual(a["manifest_references"], ["space", "map"])
        self.assertEqual(a["references"], a["premises"])
        self.assertNotIn("manifest_references", b)
        self.assertFalse(c["premises"])
        with self.assertRaises(ValueError):
            diagnose_usage(src.replace("self,factor,rate", "self,factor"), data)

    def test_diagnostic_cannot_accept_or_export(self):
        with tempfile.TemporaryDirectory() as folder:
            tex = Path(folder) / "custom.tex"
            export = tex.with_name("standalone.tex")
            tex.write_text(TEX, encoding="utf-8")

            def run(*args):
                return subprocess.run([sys.executable, "-B", "-X", "utf8", ROOT / "check_note.py",
                                       tex, BASE.with_suffix(".json"), *args],
                                      capture_output=True, encoding="utf-8")

            result = run("--diagnose-usage")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("DIAGNOSTIC ONLY", result.stdout)
            self.assertNotIn("PASS", result.stdout)
            for option in ["--usage", "--audit", "--aux", "--export"]:
                args = [option] if option == "--usage" else [option, export]
                self.assertNotEqual(run("--diagnose-usage", *args).returncode, 0)
            self.assertIn("theorynote.cls", run("--usage", "--export", export).stderr)
            self.assertFalse(export.exists())
            tex.write_text(TEX.replace(FIRST, r"\Premises{*,interval,bound}"), encoding="utf-8")
            result = run("--diagnose-usage")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("DIFFERENT manifest references", result.stdout)
            self.assertIn("identical expansions", result.stderr)
            self.assertNotIn("PASS", result.stdout)

    def test_compiled_steps_must_follow_source(self):
        note = Audit(ROOT, None)
        note.step_labels = ["step:example:1", "step:example:2"]
        first = r"\newlabel{step:example:1}{{1}{3}{Proofs}{a}{}}"
        second = r"\newlabel{step:example:2}{{1}{4}{Proofs}{b}{}}"
        note.check_aux(first + second)
        for bad in [first, second + first, first + first, first + second.replace("{b}", "{a}"),
                    first + second.replace("{4}", "{}"), first + second + second]:
            with self.assertRaisesRegex(ValueError, "Step"):
                note.check_aux(bad)

    def test_legacy_logic_indent_is_math_only(self):
        tex = r"""\section{Proofs}\begin{proof}
        \textbf{Then} \[\begin{aligned}x=1\\\LogicIndent \land y=2\end{aligned}\]
        \end{proof}\end{document}"""
        self.assertEqual(check_proofs(tex)["logic"]["Then"], 1)
        for bad in (r"\LogicIndentExtra", r"\LogicIndent prose", r"\text{because}"):
            with self.assertRaises(ValueError):
                check_proofs(tex.replace(r"\LogicIndent", bad))
        with self.assertRaises(ValueError):
            check_proofs(tex.replace(r"\[", r"\LogicIndent \["))
        with self.assertRaises(ValueError):
            check_proofs(r"\renewcommand{\LogicIndent}{words}" + tex)
        with self.assertRaises(ValueError):
            formula_body(r"\FormulaRows{x=1\\\land\LogicIndent y=2}", "bad")

    def test_usage_separates_direct_uses_from_expanded_premises(self):
        note = audit_note(TEX, DATA)
        rows = list(note.usage_lines())
        self.assertIn("D3 residual r -> estimate, variation", rows)
        self.assertIn("A6 path (data only) path -> iteration:a, iteration:b", rows)
        self.assertIn("A8(a) window interval -> iteration:a", rows)
        self.assertIn("A2(b) factor q -> rate, estimate, iteration:a", rows)
        self.assertIn("A2(b) map factor -> estimate, iteration:a, iteration:b", rows)
        self.assertNotIn("i", note.readers)
        self.assertNotIn("n", note.readers)
        # Repeated uses of the same head within one formula count as one site.
        self.assertEqual(note.readers["r"].count("estimate"), 1)

    def test_independent_logical_cells_and_continuations(self):
        # Different cases need not use the same connective. Each cell must
        # still have explicit grouping within its own condition.
        cases = r"\begin{cases}1,&P\land Q,\\0,&\neg P\lor\neg Q\end{cases}"
        formula_body(cases, "cases")
        formula_body(r"\begin{pmatrix}P\land Q&R\lor S\end{pmatrix}", "matrix")
        with self.assertRaisesRegex(ValueError, "mixed connectives"):
            formula_body(cases.replace("Q,", r"Q\lor R,"), "cases")
        with self.assertRaisesRegex(ValueError, "align"):
            formula_body(r"\FormulaRows{\forall x\in X\colon\\\LogicIndent P(x)\\\land Q(x)}", "peers")

    def test_mixed_derivatives_and_terminal_conditions(self):
        # Keep the original outer implication. Distributing it over the
        # conjunction is a separate mathematical decision.
        prefix = r"\forall j,l\in I\colon 3\le 2l+j\le 5\Longrightarrow "
        tail = r"[2l+j=5\Longrightarrow\forall a\in A\colon R(a,j,l)]"
        bad = prefix + r"P(j,l)\land " + tail
        with self.assertRaisesRegex(ValueError, "mixed connectives"):
            formula_body(bad, "mixed")
        ok = r"\FormulaRows{" + prefix + r"[P(j,l)\\\LogicIndent \land " + tail + "]}"
        self.assertEqual(math_symbols(formula_body(ok, "mixed"), True), {"I", "P", "A", "R"})
        field = r"\{u\in U\mid B(u)\land \forall(t,x)\in X\colon u(1,x)=g(x)\land F(u,t,x)=0\}"
        with self.assertRaisesRegex(ValueError, "independently quantified"):
            formula_body(field, "field")
        grouped = (r"\{u\in U\mid B(u)\land[\forall x\in Y\colon u(1,x)=g(x)]"
                   r"\land[\forall(t,x)\in X\colon F(u,t,x)=0]\}")
        self.assertEqual(math_symbols(formula_body(grouped, "field"), True), {"U", "B", "g", "Y", "X", "F"})

    def test_domains_and_sets(self):
        cases = [
            (r"\forall x\in X,\ \exists y\in Y(x)\colon R(x,y)", {"X","Y","R"}),
            (r"\forall x\in X(x)\colon P(x)", {"x","X","P"}),
            (r"\forall x\in \{y\in X\mid P(y)\}\colon Q(x,y)", {"X","P","Q","y"}),
            (r"\{x\in X\mid \forall y\in Y\colon P(x,y)\}\subseteq Z(y)", {"X","Y","P","Z","y"}),
            (r"\forall(n,z)\in I\colon \{\pi_n(z)\mid \pi\in U\}\subseteq A_n(z)", {"I","U","A"}),
            (r"\exists C\subseteq M\colon C\ne\varnothing\land\{H(m)\mid m\in C\}\subseteq C",
             {"M","H"}),
            (r"\forall c\in V\colon[\forall p\in T\colon\sum_{i\in I}c_i p(i)=0]"
             r"\Longrightarrow c=0", {"V","T","I"}),
            (r"[\forall x\in [0,1)\colon P(x)]\land Q(x)", {"P","Q","x"}),
            (r"[\lim_{j,k\to\infty} D(x_j,x_k)=0]\Longrightarrow P(k)", {"D","x","P","k"}),
        ]
        for expr, free in cases:
            with self.subTest(expr=expr):
                self.assertEqual(math_symbols(expr, True), free)
        for expr in [r"[\forall x\in X] \land f\colon X\to Y", r"\forall x\in X\colon",
                     r"\forall x\in X\land f\colon X\to Y",
                     r"[\forall x\in X\colon P(x))", r"\forall x\in \{y\in Y\mid f\colon Y\to X\}",
                     r"\forall x\in X\colon [P(x)", r"\forall x \in \colon x=x"]:
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                math_symbols(expr, True)

    def test_shared_and_local_parts(self):
        common = (r"\FormulaParts{\exists c\in C\colon}{"
                  r"\FormulaPart{a}{\forall x\in X\colon P(c,x)}"
                  r"\FormulaPart{b}{Q(c)\\\land R(c)}}")
        body, parts = formula_parts(common, "claim")
        self.assertEqual(list(parts), ["a", "b"])
        self.assertEqual(math_symbols(body, True), {"C","X","P","Q","R"})
        leaking, _ = formula_parts(common.replace("Q(c)", "Q(c,x)"), "claim")
        self.assertIn("x", math_symbols(leaking, True))
        nested = common.replace(r"\exists c\in C", r"\forall t\in T\colon\ \exists c\in C(t)")
        self.assertEqual(math_symbols(formula_parts(nested, "claim")[0], True),
                         {"T", "C", "X", "P", "Q", "R"})
        for bad in (common.replace("P(c,x)", "[P(c,x)").replace("Q(c)", "Q(c)]"),
                    common.replace(r"\exists", r"\forall x\in X\colon P(x)\land\exists"),
                    common.replace(r"\\", r"\ClauseBreak "),
                    common.replace("P(c,x)", "P(c,x),")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                formula_parts(bad, "claim")
        note = audit_note(TEX.replace(r"\EntryRef{powers}", r"\EntryRef{powers:b}"), DATA)
        self.assertEqual(note.labels["powers:b"], ("D5(b)", ""))
        self.reject([
            (r"\EntryRef{powers}", r"\EntryRef{powers:c}"),
            (r"\FormulaPart{b}", r"\FormulaPart{a}"),
            (r"\FormulaPart{b}", r"\FormulaPart{c}"),
            (r"\FormulaParts{}", r"\FormulaParts{t=0}"),
            (r"\FormulaPart{a}{", r"\FormulaPart{a}{\forall u \in X\colon "),
            (r"\FormulaPart{b}{", r"\FormulaPart{b}{\FormulaRows{1\\2}"),
        ])
        # A binder in (a) cannot supply a variable for a sibling definition.
        broken = TEX.replace(r"\FormulaPart{a}{", r"\FormulaPart{a}{\forall u\in\mathbb{R}\colon ")
        audit_note(broken, DATA)
        with self.assertRaisesRegex(ValueError, "undeclared"):
            audit_note(broken.replace("t^{0} := 1", "t^{0} := u"), DATA)

    def test_then_without_external_premises(self):
        before_sources = TEX.split(r"\section*{Sources of definitions}", 1)[0]
        note = before_sources + r"""\MainStatements
\section{Identities}
\begin{proposition}{Reflexivity}{identity}
  \Then{\forall t \in \mathbb{R} \colon t = t}
\end{proposition}
\Proofs
\MainProofs
\begin{noteproof}{identity}
  \ProofLine{Then}{\forall t \in \mathbb{R} \colon t = t}
\end{noteproof}
\end{document}"""
        data = {"groups": [], "entries": {}, "clauses": [
            {"name": "identity", "references": [], "premises": [], "unconditional": True}]}
        self.assertTrue(audit_note(note, data).clauses["identity"]["unconditional"])
        multiline = note.replace(r"\forall t \in \mathbb{R} \colon t = t",
                                 r"\FormulaRows{\forall t \in \mathbb{R} \colon\\t = t}")
        self.assertTrue(audit_note(multiline, data).clauses["identity"]["unconditional"])
        with self.assertRaises(ValueError):
            audit_note(note.replace(r"\Then{", r"\Then{q + "), data)
        del data["clauses"][0]["unconditional"]
        with self.assertRaises(ValueError):
            audit_note(note, data)

    def test_lexical_boundaries(self):
        self.reject([
            (SECOND, SECOND + " under the same assumptions "),
            ("Local error bounds", "Sufficiently small errors"),
            ("Residual estimate", "Residual estimate under the same assumptions"),
            (r"\frac{r(x)}{1 + q}", r"\text{small enough}"),
            ("be a metric space", "be a suitable metric space"),
            (r"\ProofLine{Then}", r"\ProofLine{Hence}"),
            (r"\ProofPart{b}", "It follows that " + r"\ProofPart{b}"),
            (r"\EntryRef{window}", r"\Basis{Jensen}{Klenke 2014}{Thm. 0}"),
            (r"\begin{document}", r"\renewcommand{\Premises}[1]{}\begin{document}"),
            (r"\Term{metric}", r"\Term{unknown}"),
            ("{7.1.1}{255}", "{7.1.2}{255}"),
            ("{7.1.1}{255}", "{7.1}{255}"),
            ("{7.1.1}{255}", "{7.1.1}{25}"),
            ("{7.1.1}{255}", "{7.1.1}{256}"),
            ("{255}{space}", "{255}{self}"),
            ("The choice of", "Any choice of"),
        ])

    def test_missing_declarations_domains_indices_and_cycles(self):
        self.reject([
            (r"\forall x \in X \colon r(x)", r"\forall x \colon r(x)"),
            (r"\forall x \in X \colon r(x)", "r(u)"),
            (r"\delta_{i} := d(", r"\delta_{i} := z_{i} + d("),
            ("p) = p}", "p) = p_{w}}"),
            ("T(p) = p", r"T(p) = \alpha"),
            ("r(x) := d(x, T(x))", "r(x) := r(x)"),
            (r"\ForLet{path}", r"\ForLet{space}"),
            (r"\Define{residual}", r"\Suppose{residual}"),
            ("T(p) = p", "T(p) := p"),
            (r"\ResultRef{variation}", r"\ResultRef{estimate}"),
            (r"\ResultRef{variation}", r"\ResultRef{iteration}"),
            (r"\PartRef{iteration}{a}", r"\PartRef{iteration}{b}"),
            (r"\ProofPart{b}", r"\ProofPart{a}"),
            (r"\end{assumption}", r"\end{theorem}"),
            (r"\begin{assumption}{Metric data}", r"\begin{lemma}{Test}{test}\begin{assumption}{Metric data}"),
        ])

    def test_manifest_not_derived_from_source(self):
        for field in ("groups", "entries", "clauses", "binding", "needs", "order"):
            with self.subTest(field=field):
                data = copy.deepcopy(DATA)
                if field == "groups":
                    data["groups"][1]["title"] = "Contractive map"
                elif field == "entries":
                    del data["entries"]["space"]
                elif field == "clauses":
                    data["clauses"][2]["premises"].append("window")
                elif field == "binding":
                    data["entries"]["factor"]["introduces"] = []
                elif field == "needs":
                    data["entries"]["self"]["needs"] = ["rate"]
                else:
                    data["clauses"].reverse()
                with self.assertRaises(ValueError):
                    audit_note(TEX, data)

    def test_guide_without_sources_and_single_file_export(self):
        guide_only = "\\tableofcontents\n" + template(SPEC) + "\n\\MainStatements\n"
        self.assertEqual(check_guide(guide_only, SPEC), check_guide(TEX, SPEC))
        exported = standalone(TEX, CLS)
        self.assertNotIn(r"\documentclass{theorynote}", exported)
        self.assertIn(r"\newcommand{\Premises}", exported)
        self.assertIn(r"\SharedPremises{space,map,fixed,path}", exported)
        self.assertEqual(check_guide(exported, SPEC), check_guide(TEX, SPEC))

    def test_export_preserves_the_mit_notice_as_comments(self):
        exported = standalone(TEX, CLS)
        self.assertEqual(exported.count("% MIT License\n"), 1)
        start = exported.index("% MIT License\n")
        stop = exported.index(r"\makeatletter", start)
        lines = exported[start:stop].splitlines()
        self.assertTrue(all(line == "%" or line.startswith("% ") for line in lines))
        restored = "\n".join(line[2:] for line in lines) + "\n"
        self.assertEqual(restored, (ROOT / "LICENSE").read_text(encoding="utf-8"))
        self.assertEqual(exported.split(r"\begin{document}", 1)[1],
                         TEX.split(r"\begin{document}", 1)[1])

    def test_export_requires_the_project_license(self):
        with patch.object(Path, "read_text", side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                standalone(TEX, CLS)
        for incorrect in ("", "MIT License\nCopyright (c) 2026", "Attribution 4.0 International"):
            with self.subTest(text=incorrect), patch.object(Path, "read_text", return_value=incorrect):
                with self.assertRaisesRegex(ValueError, "MIT notice"):
                    standalone(TEX, CLS)


if __name__ == "__main__":
    unittest.main()
