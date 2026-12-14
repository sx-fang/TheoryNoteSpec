"""Regression tests for v1. Each test mutates a private in-memory string."""
from pathlib import Path
import copy
import json
import re
import unittest
from unittest.mock import patch

from check_note import audit_note, standalone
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
        self.assertEqual(note.labels["rate"], ("A2(b)", "Contractive map"))
        self.assertEqual(note.labels["residual"], ("D3", ""))
        self.assertEqual(check_proofs(TEX)["proofs"], 3)
        rows = check_rows(TEX, DATA)
        self.assertEqual(rows["iteration:b"], ["space", "self", "rate", "fixed", "path", "vanishing"])
        self.assertIn("iteration:a", note.deps["iteration:b"])
        self.assertNotIn("window", rows["iteration:b"])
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

    def formula_example(self):
        axioms = re.findall(r"```tex\n(.*?)\n```", GUIDE, re.S)[0]
        front = TEX.split(r"\section*{Sources of definitions}", 1)[0]
        body = TEX[TEX.index(r"\MainStatements"):]
        line = next(s for s in body.splitlines() if r"\Suppose{space}" in s)
        return front + body.replace(line, "  " + axioms, 1)

    def test_explicit_axioms_without_a_bibliography(self):
        note = audit_note(self.formula_example(), DATA)
        self.assertFalse(note.sources)
        self.assertFalse(note.book_keys)
        self.assertEqual(note.clauses, audit_note(TEX, DATA).clauses)

    def test_proof_source_without_named_definitions(self):
        book = re.findall(r"```tex\n(.*?)\n```", GUIDE, re.S)[1]
        basis = r"\Basis{Berry--Esseen}{Shevtsova 2011}{Cor. 1}"
        self.assertIn(basis, GUIDE)
        # Only the syntax and the source key are under test here.
        tex = self.formula_example().replace(r"\MainStatements", book + "\n" + r"\MainStatements")
        tex = tex.replace(r"\ProofLine[", r"\ProofLine[" + basis + ", ", 1)
        self.assertEqual(audit_note(tex, DATA).uses["Berry--Esseen"], 1)
        for bad in [tex.replace("Cor. 1", "Thm. 15.51"), tex.replace(book, ""),
                    tex.replace("page=3", "page=4")]:
            with self.assertRaises(ValueError):
                audit_note(bad, DATA)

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
                self.assertEqual(audit_note(tex, DATA).uses, {name: 1})
                legacy = (r"\section{Proofs}\begin{proof}\textbf{Then} \textit{" + name +
                          "} [" + source + ", " + loc.replace(". ", ".~") +
                          r"] \(1 = 1\).\end{proof}\end{document}")
                self.assertEqual(check_proofs(legacy)["standard_results"], {name: 1})
                with self.assertRaises(ValueError):
                    audit_note(tex.replace(basis, basis.replace(name, name + r"\emph{x}")), DATA)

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
            (SECOND, r"\Premises{space,map,fixed,path,errors}"),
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
        alternate = tex.replace(r"\ldots\},\\", r"\ldots\},\ClauseBreak")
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
            ("is a metric space", "is a suitable metric space"),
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
            (r"\Suppose{path}", r"\Suppose{space}"),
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
                    data["entries"]["rate"]["introduces"] = []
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
