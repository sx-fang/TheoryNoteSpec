"""Regression tests for v1. Each test mutates a private in-memory string."""
from pathlib import Path
import copy
import json
import re
import unittest
from unittest.mock import patch

from check_note import audit_note, declaration_heads, formula_body, formula_parts, math_symbols, standalone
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
SECOND = r"\Premises{space,map,fixed,path,vanishing}"


class TemplateChecks(unittest.TestCase):
    def reject(self, pairs):
        for old, new in pairs:
            with self.subTest(old=old, new=new):
                self.assertIn(old, TEX)
                with self.assertRaises(ValueError):
                    audit_note(TEX.replace(old, new, 1), DATA)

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

    def test_declarations_and_hypotheses_share_a_numbers(self):
        note = audit_note(TEX, DATA)
        self.assertEqual(note.labels["point"], ("A4(a)", "Fixed point"))
        self.assertEqual(note.labels["invariance"], ("A4(b)", "Fixed point"))
        self.assertEqual(note.labels["path"], ("A6", ""))
        self.assertEqual(note.labels["vanishing"], ("A9", ""))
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
            (r"\Let{path}", r"\Suppose{path}"),
            (r"\Suppose{invariance}", r"\Let{invariance}"),
            (r"\Let{point}{p \in X}", r"\Let{point}{T(p) \in X}"),
            (r"\Let{point}{p \in X}", r"\Let{point}{p \in X,\quad T(p) = p}"),
            (r"\Let{factor}{q \in [0, 1)}", r"\Let{factor}{q \in [0, 1),\quad q > 0}"),
            (r"\Let{self}{T \colon X \to X}", r"\Let{self}{T \colon X}"),
            (r"\ProofLine{Let}", r"\Let{parameter}"),
            (r"\EntryRef{vanishing}", r"\EntryRef{interval}"),
        ])

    def test_declaration_subjects_and_types(self):
        for expr, expected in [
            (r"f\colon X\to Y", {"f"}),
            (r"d\in N,\quad U\subseteq R^{d}", {"d", "U"}),
            (r"A\colon M\times I\times X\to 2^{U}", {"A"}),
            (r"U\colon M\to 2^{V}", {"U"}),
            (r"(x_i)_{i\in I}\in X^I", {"x"}),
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
                     r"p\in X,\quad T(p)=p", r"x\in X \land P(x)", r"x\in "]:
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                declaration_heads(expr, "example")

    def test_let_names_a_family_and_binds_only_its_index(self):
        original = r"(x_{i})_{i \in \mathbb{N}_{0}} \in X^{\mathbb{N}_{0}}"
        self.assertIn(original, TEX)
        self.assertEqual(math_symbols(original, True), {"x", r"\mathbb{N}", "X"})
        self.assertEqual(math_symbols(r"(x_i)_{i\in I}\in X^I,\quad P(i)", True),
                         {"x", "I", "X", "P", "i"})
        self.assertEqual(math_symbols(r"(x_i)_{i\in I(i)}\in X^I", True), {"x", "i", "I", "X"})
        mapped = TEX.replace(original, r"x\colon\mathbb{N}_{0}\to X")
        self.assertEqual(audit_note(mapped, DATA).conditions, audit_note(TEX, DATA).conditions)
        families = (r"\FormulaParts{}{\FormulaPart{a}{" + original +
                    r"}\FormulaPart{b}{z\colon\mathbb{N}_{0}\to X}}")
        data = copy.deepcopy(DATA)
        data["entries"]["path"]["introduces"].append("z")
        note = audit_note(TEX.replace(original, families), data)
        self.assertEqual(note.symbols["z"], "path")
        for bad in [families.replace(r"z\colon", r"z_{i}\colon"),
                    families.replace("{}", r"{\forall i\in\mathbb{N}_{0}\colon}"),
                    families.replace("{}", r"{\exists i\in\mathbb{N}_{0}\colon}")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit_note(TEX.replace(original, bad), data)
        self.reject([
            (original, r"\forall i \in \mathbb{N}_{0} \colon x_{i} \in X"),
            (original, r"\FormulaRows{\forall i\in\mathbb{N}_{0}\colon\\x_i\in X}"),
            (original, original.replace("i \\in", "j \\in")),
            (original, original.replace(r"X^{\mathbb{N}_{0}}", "Y^{i}")),
            (r"\ProofLine{Let}{\eta", r"\ProofLine{Let}{\forall i\in X\colon\eta"),
            (r"\Let{space}", r"\Introduce{space}"),
            (r"\ProofLine{Let}", r"\ProofLine{Introduce}"),
        ])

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
        tex = tex.replace(r"\ProofLine[", r"\ProofLine[" + basis + ", ", 1)
        self.assertEqual(audit_note(tex, self.axiom_manifest()).uses["Berry--Esseen"], 1)
        for bad in [tex.replace("Cor. 1", "Thm. 15.51"), tex.replace(book, ""),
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
                tex = tex.replace(r"\ProofLine[", r"\ProofLine[" + basis + ", ", 1)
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

    def test_fixed_guide_heading(self):
        heading = "## Fixed reading guide\n"
        self.assertEqual(SPEC.count(heading), 1)
        for changed in (SPEC.replace(heading, ""), SPEC + "\n" + heading):
            with self.assertRaises(ValueError):
                template(changed)

    def test_no_implicit_if_or_inheritance(self):
        self.reject([
            (r"\ResultPart{b}", ""),
            (r"\ResultPart{a}", r"\Premises{space,map,fixed,path}\ResultPart{a}"),
            (SECOND, SECOND + SECOND),
            (SECOND, ""),
            (SECOND, r"\Premises{vanishing}"),
            (SECOND, r"\Premises{space,self,rate,fixed,path,vanishing}"),
            (SECOND, r"\Premises{space,map,fixed,path,window}"),
            (SECOND, r"\Premises{space,map,fixed,path,window,vanishing}"),
            (SECOND, r"\Premises{space,map,fixed,path,defect,vanishing}"),
            (SECOND, r"\Premises{space,fixed,map,path,vanishing}"),
            (SECOND, r"\Premises{space,map,fixed,path,\eqref{finite}}"),
            (r"\EntryRef{vanishing}", r"\EntryRef{window}"),
            (r"c_{0} = 1", r"c_{0} = \varepsilon"),
            (r"\PartRef{iteration}{a}", r"\StepRef{2}"),
            (r"\Conclusion[limit]", r"\Then"),
            (r"\Conclusion[limit]{", r"\Conclusion[limit]{\varepsilon + "),
        ])

    def test_multiline_entries_keep_their_dependencies(self):
        old = r"\lim_{i \to \infty} d(x_{i}, p) = 0"
        rows = r"\FormulaRows{\lim_{i \to \infty} d(x_{i}, p)\\= 0}"
        tex = TEX.replace(old, rows).replace(
            r"{Then}{r(p) = 0}", r"{Then}{\FormulaRows{r(p)\\= 0}}")
        self.assertIn(rows, tex)
        self.assertIn(r"{Then}{\FormulaRows", tex)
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
            (r"{Then}{r(p) = 0}", r"{Then}{\begin{aligned}r(p)\\=0\end{aligned}}"),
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
            (r"\Let{path}", r"\Let{space}"),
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
