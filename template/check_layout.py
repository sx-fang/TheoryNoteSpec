"""Opt-in PDF regression for the class. Requires pdfLaTeX and pdfplumber."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest

import pdfplumber
from pdfminer.pdftypes import resolve1

# Exercise the class directly, independently of the example and its manifest.
SOURCE = r"""\documentclass{theorynote}
\def\StatementsOnly{1}
\begin{document}
\pagestyle{empty}
\MainStatements
\Define{pair}{\FormulaRows{x := 1,\\ y := 2}}
\Define{second}{
  \FormulaRows{u := 3,\\ v := 4,\ClauseBreak w := 5}}
\begin{assumption}{Bounds}{bounds}
  \Suppose{first}{\FormulaRows{x < 6,\\ y < 7,\\ u < 8}}
  \Suppose{last}{\FormulaRows{v < 9,\\ w - w = 0}}
\end{assumption}
\begin{proposition}{Identities}{identity}
  \Then{\FormulaRows{1 = 1,\\ 2 = 2}}
\end{proposition}
\begin{lemma}{Bounds}{bound}
  \Premises{bounds}
  \Conclusion{\FormulaRows{x < 6,\\ v < 9}}
\end{lemma}
\ProofLine{Suppose}{\FormulaRows{a = 1,\\ b = 2}}
\ProofLine{Define}{\FormulaRows{c := 3,\\
  d := \begin{cases}0,&c<0,\\ 1,&c>0\end{cases}}}
\ProofDisplay{\FormulaRows{a < 2,\\ b < 3}}
\ProofAligned{&c=3,\\ &d=\begin{cases}0,&c<0,\\ 1,&c>0\end{cases}}
\clearpage
\Define{families}{\FormulaParts{\forall t\in X\colon}{
  \FormulaPart{a}{f(t):=1}
  \FormulaPart{b}{g(t):=2,\\h(t):=3,\\k(t):=4}
  \FormulaPart{c}{r(t):=5,\\s(t):=6}}}
\EntryRef{families:b}
\begin{assumption}{Fixed point}{fixed}
  \Let{data}{\FormulaRows{p\in X,\\T\colon X\to X}}
  \Suppose{point}{T(p)=p}
\end{assumption}
\end{document}
"""


def proof_targets(pdf, aux):
    """Check printed headings against the standard class's aux and PDF coordinates."""
    names = dict(re.findall(r"\\newlabel\{res:([^{}]+)\}\{\{([^{}]+)\}", aux))
    targets = re.findall(
        r"\\newlabel\{((?:pr|step|proofpart):[^{}]+)\}\{\{[^{}]*\}\{(\d+)\}\{[^{}]*\}\{([^{}]+)\}", aux)
    keys = [key for key, _, _ in targets]
    if (not names or len(set(keys)) != len(keys) or
            len({dest for _, _, dest in targets}) != len(keys) or
            [k[3:] for k in keys if k.startswith("pr:")] != list(names) or
            keys != re.findall(r"\\newlabel\{((?:pr|step|proofpart):[^{}]+)\}", aux)):
        raise ValueError("missing, malformed, stale or duplicate proof targets")
    # Page geometry cannot establish the semantic owner of a step. Check
    # numbering within each label prefix here. check_note checks source order.
    counters = {}
    parts = re.findall(r"\\newlabel\{stmt:([^{}]+)\}", aux)
    if [k.split(":", 1)[1] for k in keys if k.startswith("proofpart:")] != parts:
        raise ValueError("statement and proof parts do not match")
    for key, number, dest in targets:
        kind, suffix = key.split(":", 1)
        if kind == "pr":
            expected = names[suffix].replace(" ", "") + "."
        else:
            owner, index = suffix.rsplit(":", 1)
            if kind == "step":
                counters[owner] = counters.get(owner, 0) + 1
                if str(counters[owner]) != index:
                    raise ValueError(f"{key}: unexpected Step number")
            expected = "Step" + index if kind == "step" else f"({index})"
        if not 1 <= int(number) <= len(pdf.pages):
            raise ValueError(f"{key}: invalid aux page {number}")
        page = pdf.pages[int(number)-1]
        target = resolve1(pdf.doc.get_dest(dest.encode()))
        view = resolve1(target["D"]) if isinstance(target, dict) else target
        if view[0].objid != page.page_obj.pageid:
            raise ValueError(f"{key}: destination outside aux page {number}")
        x, y = view[2:4]
        # A named destination sits just above its first glyph. Match the
        # complete heading on that baseline, never a later occurrence.
        first = next((c for c in page.chars if abs(c["x0"]-x) < 1 and 0 <= y-c["y1"] < 10), None)
        if not first:
            raise ValueError(f"{key}: no visible heading at destination on page {number}")
        line = sorted((c for c in page.chars if x-1 < c["x0"] < x+115
                       and abs(c["matrix"][5]-first["matrix"][5]) < .5), key=lambda c: c["x0"])
        text = "".join(c["text"].strip() for c in line)
        if not re.match(re.escape(expected) + (r"(?!\d)" if kind == "step" else ""), text):
            raise ValueError(f"{key}: expected {expected} on page {number}, found {text[:24]}")
    return len(keys)


class Layout(unittest.TestCase):
    def check_landing(self, pdf, label, source_page, dest, visible_page):
        # A PDF anchor and its aux record can agree on the wrong side of a break.
        target = resolve1(pdf.doc.get_dest(dest.encode()))
        view = resolve1(target["D"]) if isinstance(target, dict) else target
        self.assertEqual(int(source_page), visible_page, label)
        self.assertEqual(view[0].objid, pdf.pages[visible_page - 1].page_obj.pageid, label)

    def test_entry_destinations_across_pages(self):
        keys = range(1, 51)
        members = "abcdefghijklmnopqrstuvwx"
        source = "\n".join([
            r"\documentclass{theorynote}\geometry{paperheight=120mm}",
            r"\begin{document}\pagestyle{empty}\MainStatements",
            *(rf"\Define{{item{i}}}{{x_{{{i}}} := {i}}}" for i in keys),
            r"\clearpage\begin{assumption}{Bounds}{all-bounds}",
            *(rf"\Suppose{{bound{k}}}{{x_{{{i}}} > 0}}" for i, k in enumerate(members, 1)),
            r"\end{assumption}",
            ", ".join(rf"\EntryRef{{item{i}}}" for i in keys),
            r"\par " + ", ".join(rf"\EntryRef{{bound{k}}}" for k in members),
            r"\end{document}",
        ])
        with tempfile.TemporaryDirectory() as folder:
            path, aux = self.compile_fixture(folder, source)
            labels = re.findall(
                r"\\newlabel\{tn:(?:item\d+|bound[a-z])\}\{\{([^{}]+)\}\{(\d+)\}\{[^{}]*\}\{([^{}]+)\}", aux)
            self.assertEqual(len(labels), len(keys) + len(members))
            with pdfplumber.open(path) as pdf:
                printed = {}
                links = []
                for page in pdf.pages:
                    for number in re.findall(r"^(D\d+|A\d+\([a-z]\))\s*(?:Define|Suppose)\b",
                                             page.extract_text(), re.M):
                        self.assertNotIn(number, printed)
                        printed[number] = page.page_number
                    for link in page.annots:
                        target = link["data"]["A"]["D"]
                        links.append(target.decode() if isinstance(target, bytes) else target)
                self.assertEqual(links, [dest for _, _, dest in labels])
                for prefix in ("A", "D"):
                    self.assertGreater(len({p for k, p in printed.items() if k.startswith(prefix)}), 1)
                for number, page, dest in labels:
                    with self.subTest(number=number):
                        self.check_landing(pdf, number, page, dest, printed[number])

    def compile_fixture(self, folder, source, *, reject=None):
        build = Path(folder)
        shutil.copyfile(Path(__file__).with_name("theorynote.cls"), build / "theorynote.cls")
        (build / "rows.tex").write_text(source, encoding="utf-8")
        for _ in range(3):
            run = subprocess.run(
                ["pdflatex", "-no-shell-escape", "-halt-on-error", "-interaction=nonstopmode",
                 "rows.tex"], cwd=build, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if reject is not None:
                self.assertNotEqual(run.returncode, 0)
                self.assertIn(b"Class theorynote Error: " + reject, run.stdout)
                return
            self.assertEqual(run.returncode, 0, run.stdout[-1200:])
        log = (build / "rows.log").read_text(encoding="utf-8", errors="replace")
        self.assertIsNone(re.search(r"Warning:|Overfull|Underfull|Missing character", log))
        aux = (build / "rows.aux").read_text(encoding="utf-8")
        return build / "rows.pdf", aux

    def baselines(self, chars):
        # Group by the text baseline, not the bounding box of a glyph.
        lines = {}
        for char in chars:
            if char["text"].strip():
                key = (char["page_number"], -round(char["matrix"][5], 1))
                lines.setdefault(key, []).append(char)
        rows = []
        for _, line in sorted(lines.items()):
            line.sort(key=lambda c: c["x0"])
            text = unicodedata.normalize("NFKC", "".join(c["text"] for c in line))
            rows.append((text.replace("−", "-"), line))
            if text.endswith("."):
                self.assertGreater(len(line), 1, "isolated period")
                self.assertAlmostEqual(line[-2]["x1"], line[-1]["x0"], delta=1)
        return rows

    def test_delimiter_sizes(self):
        # Compare actual extension glyphs and their vertical positions.
        # The font size field alone is identical for several delimiter sizes.
        source = r"""\documentclass{theorynote}
\begin{document}\pagestyle{empty}
\ProofDisplay{\bigl(x\bigr) \quad \left(\frac{a}{b}\right) \quad \Bigl(\frac{a}{b}\Bigr)}
\end{document}"""
        with tempfile.TemporaryDirectory() as folder:
            path, _ = self.compile_fixture(folder, source)
            with pdfplumber.open(path) as pdf:
                marks = [c for c in pdf.pages[0].chars if "MathExtension" in c["fontname"]]
                self.assertEqual(len(marks), 6)
                for left, right in zip(marks[::2], marks[1::2]):
                    self.assertAlmostEqual(left["top"], right["top"], delta=0.1)
                glyphs = [c["text"] for c in marks]
                self.assertEqual(glyphs[2:4], glyphs[4:])
                self.assertNotEqual(glyphs[:2], glyphs[2:4])
                self.assertLess(marks[2]["top"], marks[0]["top"])

    def test_visible_proof_and_step_numbers(self):
        source = r"""\documentclass{theorynote}
\geometry{paperwidth=106mm,paperheight=110mm}
\begin{document}\pagestyle{empty}
\MainStatements
\begin{lemma}{Identity}{identity}\Then{1=1}\end{lemma}
\Proofs\MainProofs
\begin{noteproof}{identity}
\Step\ProofSince{1=1}{1=1}
\clearpage\noindent\rule{0pt}{\dimexpr\textheight-7pt\relax}X\par
\Step\ProofBy{\StepRef{1}}{1=1}
\raggedright
"""
        # Leave just enough space for "Step" alone. Exercise two-digit numbers
        # both in the heading and in the incoming link.
        for i in range(3, 13):
            source += r"\noindent\makebox[\dimexpr\linewidth-28pt]{X\hfill}\allowbreak"
            source += rf"\Step\ProofBy{{\StepRef{{{i-1}}}}}{{1=1}}" + "\n"
        source += r"""\noindent\makebox[\dimexpr\linewidth-28pt]{X\hfill}\allowbreak\StepRef{12}
\end{noteproof}\end{document}"""
        with tempfile.TemporaryDirectory() as folder:
            path, aux = self.compile_fixture(folder, source)
            labels = re.findall(
                r"\\newlabel\{((?:pr|step):identity(?::\d+)?)\}\{\{[^{}]*\}\{(\d+)\}\{[^{}]*\}\{([^{}]+)\}", aux)
            self.assertEqual(len(labels), 13)
            with pdfplumber.open(path) as pdf:
                self.assertEqual(proof_targets(pdf, aux), 13)
                with self.assertRaises(ValueError):
                    proof_targets(pdf, aux.replace(labels[1][2] + "}", labels[2][2] + "}", 1))
                # The proof title and its first step are on the same line.
                # A page-only test would miss their exchanged destinations.
                a, b = (row[2] + "}" for row in labels[:2])
                swapped = aux.replace(a, "TEMP}").replace(b, a).replace("TEMP}", b)
                with self.assertRaisesRegex(ValueError, "expected Lemma1"):
                    proof_targets(pdf, swapped)
                with self.assertRaises(ValueError):
                    proof_targets(pdf, aux.replace("Lemma 1", "Lemma 9"))
                rows = [row for p in pdf.pages[1:] for row in self.baselines(p.chars)]
                self.assertEqual(sum(text.count("Step") for text, _ in rows), 24)
                printed_numbers = [int(n) for text, _ in rows for n in re.findall(r"Step(\d+)", text)]
                self.assertEqual(sorted(printed_numbers), sorted(list(range(1, 13)) * 2))
                printed = {}
                for text, chars in rows:
                    for m in re.finditer(r"Lemma1\.|Step(\d+)(?=By|Since)", text):
                        name = "step:identity:" + m[1] if m[1] else "pr:identity"
                        self.assertNotIn(name, printed)
                        printed[name] = chars[m.start()]
                self.assertLess(printed["step:identity:1"]["page_number"],
                                printed["step:identity:2"]["page_number"])
                for label, page, dest in labels:
                    char = printed[label]
                    self.check_landing(pdf, label, page, dest, char["page_number"])
                    view = resolve1(pdf.doc.get_dest(dest.encode()))
                    view = resolve1(view["D"]) if isinstance(view, dict) else view
                    self.assertAlmostEqual(view[2], char["x0"], delta=1, msg=label)
                    self.assertTrue(0 <= view[3] - char["y1"] < 10, label)
                links = [a["data"]["A"]["D"] for p in pdf.pages[1:] for a in p.annots]
                self.assertEqual([d.decode() if isinstance(d, bytes) else d for d in links[1:]],
                                 [dest for _, _, dest in labels[1:]])

    def test_full_source_locators(self):
        source = r"""\documentclass{theorynote}
\begin{document}\pagestyle{empty}
\begin{sources}
\Source{conditional}{conditional expectation}{\(\mathbb{E}[X \mid \mathcal{G}],\ \mathbb{E}[X \mid Y]\)}{Klenke 2014}{8.11(i)--(ii) and Definition 8.13}{173}{first}
\Source{kernel}{Markov kernel}{\(K(B \mid x),\ K(\mathrm{d}y \mid x)\)}{Klenke 2014}{8.25, (i) and the probability case of (ii)}{180}{second}
\Source{product}{product \(\sigma\)-algebra}{\(\mathcal{E} \otimes \mathcal{A},\ \mathcal{F}^{\otimes M}\)}{Klenke 2014}{14.4}{274}{first}
\end{sources}
\MainStatements\Define{first}{x:=1}\Define{second}{y:=2}
\end{document}"""
        with tempfile.TemporaryDirectory() as folder:
            path, aux = self.compile_fixture(folder, source)
            with pdfplumber.open(path) as pdf:
                page = pdf.pages[0]
                words = page.extract_words()
                left = next(w["x0"] for w in words if w["text"] == "Definition")
                right = next(w["x0"] for w in words if w["text"] == "Page")
                column = [w for w in words if left - 1 < w["x0"] < right - 2]
                text = "".join(w["text"] for w in column)
                self.assertIn("8.11(i)–(ii)andDefinition8.13", text)
                self.assertIn("8.25,(i)andtheprobabilitycaseof(ii)", text)
                self.assertTrue({"173", "180", "274"} <= {w["text"] for w in words})
                targets = dict(re.findall(
                    r"\\newlabel\{tn:(\w+)\}\{\{[^{}]*\}\{\d+\}\{[^{}]*\}\{([^{}]+)\}", aux))
                links = [a["data"]["A"]["D"] for a in page.annots]
                self.assertEqual([d.decode() if isinstance(d, bytes) else d for d in links],
                                 [targets[k] for k in ("first", "second", "first")])

    def test_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path, aux = self.compile_fixture(folder, SOURCE)
            target = re.search(r"\\newlabel\{tn:families:b\}\{\{D4\(b\)\}\{2\}\{\}\{([^{}]+)\}", aux)
            self.assertIsNotNone(target)
            with pdfplumber.open(path) as pdf:
                self.assertEqual(len(pdf.pages), 2)
                destinations = [a["data"].get("A", {}).get("D") for a in pdf.pages[1].annots]
                self.assertTrue(any(d in (target[1], target[1].encode()) for d in destinations))
                rows = self.baselines(c for page in pdf.pages for c in page.chars)

        # Every lead, including its number, must share the first mathematical
        # baseline. Continuations start under the first symbol in that entry.
        labels = [text for text, _ in rows]
        for lead, formula, *rest in [
            ("D1Define", "x:=1,", "y:=2."),
            ("D2Define", "u:=3,", "v:=4,", "w:=5."),
            ("A3(a)Suppose", "x<6,", "y<7,", "u<8."),
            ("A3(b)Suppose", "v<9,", "w-w=0."),
            ("Then", "1=1,", "2=2."),
            ("", "x<6,", "v<9."),
            ("Suppose", "a=1,", "b=2."),
            ("", "a<2,", "b<3."),
            ("A5(a)Let", "p∈X,", "T:X→X."),
        ]:
            first = lead + formula
            with self.subTest(first=first):
                self.assertIn(first, labels)
                i = labels.index(first)
                self.assertEqual(labels[i+1:i+1+len(rest)], rest)
                x = rows[i][1][-len(formula)]["x0"]
                for _, line in rows[i+1:i+1+len(rest)]:
                    self.assertAlmostEqual(x, line[0]["x0"], delta=0.5)
        self.assertIn("Definec:=3,", labels)
        self.assertEqual(labels.count("1,c>0."), 2, "both final branches need a period")
        self.assertIn("A5(b)SupposeT(p)=p.", labels)
        self.assertEqual(sum(text.count(".") for text in labels), 13, "one period per formula")

        # Compare adjacent baselines in PDF points, irrespective of page position.
        def gap(upper, lower):
            return (rows[labels.index(upper)][1][0]["matrix"][5]
                    - rows[labels.index(lower)][1][0]["matrix"][5])

        normal = gap("D2Defineu:=3,", "v:=4,")
        self.assertGreaterEqual(normal, 18)
        self.assertGreaterEqual(gap("v:=4,", "w:=5."), normal + 3)
        self.assertAlmostEqual(gap("a<2,", "b<3."), normal, delta=0.5)

        # A single prefix at the parent margin, a marker column, then a common
        # body column. The unlabelled rows in (b) and (c) belong to that body.
        i = next(j for j, line in enumerate(labels) if line.startswith("D4Define"))
        parts = ["(a)f(t):=1,", "(b)g(t):=2,", "h(t):=3,", "k(t):=4,",
                 "(c)r(t):=5,", "s(t):=6."]
        self.assertEqual(labels[i+1:i+7], parts)
        self.assertIn("D4(b)", labels)
        marker = rows[i+1][1][0]["x0"]
        body = rows[i+1][1][3]["x0"]
        self.assertGreater(body - marker, 12)
        self.assertAlmostEqual(rows[i][1][-5]["x0"], marker, delta=0.5)
        for text, line in rows[i+1:i+7]:
            if text.startswith("("):
                self.assertAlmostEqual(line[0]["x0"], marker, delta=0.5)
                line = line[3:]
            self.assertAlmostEqual(line[0]["x0"], body, delta=0.5)
        self.assertGreater(gap(parts[3], parts[4]), gap(parts[2], parts[3]) + 2)

    def test_for_let(self):
        source = r"""\documentclass{theorynote}
\begin{document}
\pagestyle{empty}
\MainStatements
\begin{assumption}{Pairs}{pair}
  \ForLet{pair}{(i,j)\in J}{x_{i,j}\in X}
\end{assumption}
\begin{assumption}{Maps}{maps}
  \ForLet{grid}{i\in I,\ j\in J_i}{\FormulaRows{f_{i,j}\colon X\to Y,\\g_{i,j}\colon Y\to Z}}
  \Suppose{property}{Z=Y}
\end{assumption}
\ProofForLet[\EntryRef{pair}, \EntryRef{grid}]{k\in K}{u_k\in U}
\noindent\begin{minipage}{19em}
\begin{assumption}{Families}{wide}
  \ForLet{wide}{(i,j,m)\in I\times J\times M}{
    \FormulaRows{v_{i,j,m}\colon X\times Y\to Z,\\w_{i,j,m}\colon X\to Y}}
\end{assumption}
\ProofForLet{(i,j,k)\in I\times J\times K}{u_{i,j,k}\colon X\times Y\times W\to Z}
\end{minipage}
\end{document}
"""
        with tempfile.TemporaryDirectory() as folder:
            path, aux = self.compile_fixture(folder, source)
            self.assertIn(r"\newlabel{tn:pair}{{A1}{1}{Pairs}", aux)
            self.assertIn(r"\newlabel{tn:grid}{{A2(a)}{1}{Maps}", aux)
            targets = dict(re.findall(
                r"\\newlabel\{tn:([^{}]+)\}\{\{[^{}]*\}\{1\}\{[^{}]*\}\{([^{}]+)\}", aux))
            with pdfplumber.open(path) as pdf:
                self.assertEqual(len(pdf.pages), 1)
                page = pdf.pages[0]
                destinations = [a["data"]["A"]["D"] for a in page.annots]
                self.assertEqual([d.decode() if isinstance(d, bytes) else d for d in destinations],
                                 [targets["pair"], targets["grid"]])
                rows = self.baselines(page.chars)

        self.assertEqual(sum(text.count(".") for text, _ in rows), 6)
        lines = dict(rows)
        self.assertIn("A1Assumption(Pairs)", lines)
        self.assertIn("For(i,j)∈J,letx∈X.", lines)
        self.assertIn("A3Assumption(Families)", lines)
        self.assertIn("A2(b)SupposeZ=Y.", lines)
        self.assertIn("Fork∈K,letu∈U.A1,A2(a)", lines)
        # The comma is the break point. A wrapped "let" starts under
        # the first index, and subsequent objects share a common column.
        for first, symbol, continuation in [
            ("A2(a)Fori∈I,j∈J,letf:X→Y,", "f", "g:Y→Z."),
            ("For(i,j,m)∈I×J×M,", "(", "letv:X×Y→Z,"),
            ("letv:X×Y→Z,", "v", "w:X→Y."),
            ("For(i,j,k)∈I×J×K,", "(", "letu:X×Y×W→Z."),
        ]:
            with self.subTest(first=first):
                x = lines[first][first.index(symbol)]["x0"]
                self.assertAlmostEqual(x, lines[continuation][0]["x0"], delta=0.6)

    def test_named_premises_in_both_statement_sections(self):
        source = Path(__file__).with_name("theory_note_template.tex").read_text(encoding="utf-8")
        # A single title change must reach both whole-group and member references.
        title = "Uniform contraction on the metric space for the given family of self maps"
        source = source.replace("Contractive map", title)
        # Exercise a following proof on the same page without changing the class.
        source = source.replace(r"\Proofs", r"\let\savedclearpage\clearpage\let\clearpage\relax"
                                r"\Proofs\let\clearpage\savedclearpage")
        with tempfile.TemporaryDirectory() as folder:
            path, aux = self.compile_fixture(folder, source)
            with pdfplumber.open(path) as pdf:
                text = " ".join(" ".join(p.extract_text().split()) for p in pdf.pages)
                self.assertIn("Let (X,d) be a metric space.", text)
                self.assertIn(f"(∗) Premises A1 (Metric data), A2 ({title}), A4 (Fixed point), "
                              "A6 (Iterate sequence).", text)
                self.assertIn("(a) If (∗), A8 (Local error bounds), then", text)
                self.assertIn("(b) If (∗), A9 (Vanishing errors), then", text)
                self.assertIn(f"If A1 (Metric data), A2(a) ({title}), then", text)
                self.assertIn("Lemma 3. By A1, A2(a), D3,", text)

                # Both the title and number in the supplementary premise list
                # must link to the cited member, even when the title wraps.
                labels = {key: (int(page), target) for key, page, target in re.findall(
                    r"\\newlabel\{([^{}]+)\}\{\{[^{}]*\}\{(\d+)\}\{[^{}]*\}\{([^{}]+)\}", aux)}
                # Each singleton uses its group number exactly once. The whole
                # named link must land on the corresponding assumption box.
                for key, number, name in [("path", "A6", "Iterate sequence"),
                                          ("vanishing", "A9", "Vanishing errors")]:
                    self.assertIn(f"{number} Assumption ({name})", text)
                    self.assertNotIn(number + "(a)", text)
                    target = labels["tn:" + key][1]
                    words = []
                    for page in pdf.pages[:labels["zone:proofs"][0] - 1]:
                        for link in page.annots:
                            if link["data"].get("A", {}).get("D") in (target, target.encode()):
                                words.append(page.crop((link["x0"], link["top"],
                                                        link["x1"], link["bottom"])).extract_text())
                    self.assertIn(f"{number} ({name})", " ".join(" ".join(words).split()))
                page = pdf.pages[labels["res:variation"][0] - 1]
                self.assertEqual(page.page_number, labels["zone:proofs"][0])
                words = page.extract_words()
                first = max(i for i, w in enumerate(words) if w["text"] == "If")
                last = next(i for i in range(first + 1, len(words)) if words[i]["text"] == "then")
                self.assertTrue(any(w["text"] == "By" for w in words[last+1:]))
                keys = ("tn:space", "tn:self")
                expected = [labels[k][1] for k in keys]
                found = []
                for annotation in page.annots:
                    mid = (annotation["top"] + annotation["bottom"]) / 2
                    if not words[first]["top"] <= mid <= words[last]["bottom"]:
                        continue
                    target = annotation["data"].get("A", {}).get("D")
                    if isinstance(target, bytes):
                        target = target.decode()
                    if not found or target != found[-1]:
                        found.append(target)
                self.assertEqual(found, expected)

    def test_box_headings_have_their_own_line(self):
        source = r"""\documentclass{theorynote}
\geometry{paperheight=120mm}
\def\StatementsOnly{1}
\begin{document}\pagestyle{empty}\MainStatements
\begin{assumption}{Data}{x}\Let{x}{x \in X}\end{assumption}
\begin{assumption}{Window control}{runs}
\Suppose{runs}{\FormulaRows{a>0\\\lor [b>0\\\LogicIndent\land c>0]}}
\end{assumption}
\begin{assumption}{Bounds}{limits}
\Let{a}{a\in X}\Suppose{b}{a=x}
\end{assumption}
""" + "\n".join(
            rf"\begin{{{env}}}{{Bound}}{{r{i}}}\Then{{x={i+1}}}\end{{{env}}}"
            for i, env in enumerate(["theorem", "lemma", "corollary", "proposition", "counterexample"])
        ) + r"\end{document}"
        with tempfile.TemporaryDirectory() as folder:
            file, _ = self.compile_fixture(folder, source)
            with pdfplumber.open(file) as pdf:
                pages = [dict(self.baselines(page.chars)) for page in pdf.pages]
                self.assertGreater(len(pages), 1)
                expected = [("A1Assumption(Data)", "Letx∈X."),
                            ("A2Assumption(Windowcontrol)", "Supposea>0"),
                            ("A3Assumption(Bounds)", "A3(a)Leta∈X.")]
                kinds = ("Theorem", "Lemma", "Corollary", "Proposition", "Counterexample")
                for i, kind in enumerate(kinds, 1):
                    expected.append((f"{kind}{i}(Bound)", f"Thenx={i}."))
                for heading, body in expected:
                    with self.subTest(heading=heading):
                        owners = [page for page in pages if heading in page]
                        self.assertEqual(len(owners), 1)
                        page = owners[0]
                        self.assertIn(body, page)
                        self.assertLess(page[heading][0]["top"], page[body][0]["top"])

    def test_oversize_box_titles(self):
        start = r"\documentclass{theorynote}\begin{document}\MainStatements"
        for kind in ("assumption", "theorem"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder:
                title = "Wide " * 22
                source = start + rf"\begin{{{kind}}}{{{title}}}{{a}}"
                source += r"\Let{a}{x\in X}" if kind == "assumption" else r"\Then{x=x}"
                self.compile_fixture(folder, source + rf"\end{{{kind}}}\end{{document}}",
                                     reject=b"Box title too wide")

    def test_invalid_assumption_groups(self):
        start = r"\documentclass{theorynote}\begin{document}\MainStatements"
        group = r"\begin{assumption}{Data}{data}"
        end = r"\end{assumption}"
        one = r"\ForLet{data}{i\in I}{x_i\in X}"
        first = r"\Let{point}{x\in\mathbb{R}}"
        last = r"\Suppose{positive}{x>0}"
        for body, error in [
            (first, b"Ungrouped premise"),
            (one, b"Ungrouped premise"),
            (group + one + end + r"\SupplementaryResults" + last, b"Ungrouped premise"),
            (group.replace("{Data}", "{  }") + one + end, b"Missing assumption title"),
            (group + end, b"Empty or mislabelled"),
            (group + first + end, b"Empty or mislabelled"),
            (group + one + last + end, b"Extra member"),
            (group + first + one + end, b"Group key used"),
        ]:
            with self.subTest(body=body), tempfile.TemporaryDirectory() as folder:
                self.compile_fixture(folder, start + body + r"\end{document}", reject=error)

    def test_derivative_class_and_point_links(self):
        source = r"""\documentclass{theorynote}
\begin{document}
\pagestyle{empty}
\begin{sources}
  \Source{one}{continuously differentiable}{\(C^1\)}{Lebl 2026 II}{8.4.5}{48}{first}
  \Source{diff}{differentiable}{\(D f(x)\)}{Lebl 2026 II}{8.3.1}{35}{point}
  \Source{finite}{\(k\)-times continuously differentiable}{\(C^k\)}{GQ 2026}{39.20}{1484}{higher}
  \Source{all}{smooth}{\(C^\infty\)}{GQ 2026}{39.20}{1484}{every}
\end{sources}
\clearpage
\MainStatements
\begin{assumption}{Slices}{slices}
  \Suppose{first}{f\ \Term{one}{is continuously differentiable}}
  \Suppose{point}{\forall w \in A \colon g\ \Term{diff}{is differentiable at}\ w}
  \Suppose{higher}{((x,y)\mapsto h(t,x,y)) \in \CClass{finite}{k}{U}{Y}}
  \Suppose{every}{p \in \CClass{all}{\infty}{U}{Y}}
  \Suppose{named}{q\ \Term{finite}{is \(k\)-times continuously differentiable}}
\end{assumption}
\end{document}
"""
        with tempfile.TemporaryDirectory() as folder:
            file, aux = self.compile_fixture(folder, source)
            dest = dict(re.findall(
                r"\\newlabel\{((?:tn|src):[^{}]+)\}\{\{[^{}]*\}\{\d+\}\{[^{}]*\}\{([^{}]+)\}", aux))
            with pdfplumber.open(file) as pdf:
                self.assertEqual(len(pdf.pages), 2)
                for page, prefix, keys in [(0, "tn:", ["first", "point", "higher", "every"]),
                                           (1, "src:", ["one", "diff", "finite", "all", "finite"])]:
                    links = [a["data"]["A"]["D"] for a in pdf.pages[page].annots]
                    actual = [k.decode() if isinstance(k, bytes) else k for k in links]
                    self.assertEqual(actual, [dest[prefix + k] for k in keys])
                    for target in actual:
                        self.check_landing(pdf, prefix, 2 - page, target, 2 - page)

    def test_nested_logic_rows(self):
        source = r"""\documentclass{theorynote}
\begin{document}
\pagestyle{empty}\MainStatements
\begin{assumption}{Signs}{data}
  \Let{maps}{f,g\colon\mathbb{R}\to\mathbb{R}}
  \Suppose{signs}{\FormulaRows{\forall x\in\mathbb{R}\colon\\
    \LogicIndent [f(x)>0\Longrightarrow g(x)>0]\\
    \LogicIndent \land [f(x)<0\Longrightarrow\\
    \LogicIndent\LogicIndent g(x)<0]}}
\end{assumption}
\begin{lemma}{Products}{product}
  \Premises{data}\Conclusion[product-bound]{\forall x\in\mathbb{R}\colon f(x)g(x)\ge0}
\end{lemma}
\Proofs\MainProofs
\begin{noteproof}{product}
  \ProofByDisplay{\EntryRef{signs}}{\FormulaRows{\forall x\in\mathbb{R}\colon\\
    \LogicIndent [f(x)=0]\\
    \LogicIndent \lor [f(x)g(x)>0]}}
  \ProofLine{Then}{\EqRef{product-bound}}
\end{noteproof}\end{document}
"""
        with tempfile.TemporaryDirectory() as folder:
            file, _ = self.compile_fixture(folder, source)
            with pdfplumber.open(file) as pdf:
                self.assertEqual(len(pdf.pages), 2)
                for page, sign in zip(pdf.pages, ("∧", "∨")):
                    rows = self.baselines(page.chars)
                    origin = next(c["x0"] for _, row in rows for c in row if c["text"] == "∀")
                    left, = [row[0]["x0"] for line, row in rows if line.startswith("[f")]
                    peer, = [row[0]["x0"] for line, row in rows if line.startswith(sign)]
                    self.assertAlmostEqual(left, peer, delta=0.6)
                    self.assertGreater(left - origin, 6)
                    if sign == "∧":
                        child, = [row[0]["x0"] for line, row in rows if line.startswith("g(x)")]
                        self.assertAlmostEqual(child - left, left - origin, delta=0.6)

    def test_proof_reasons(self):
        source = r"""\documentclass{theorynote}
\geometry{paperheight=120mm}
\begin{document}
\pagestyle{empty}
\MainStatements
\begin{assumption}{Positive number}{value}
  \Let{point}{x\in\mathbb{R}}
  \Suppose{positive}{x>0}
\end{assumption}
\begin{lemma}{Bounds}{bounds}
  \Premises{value}\Conclusion{x+1>1}
\end{lemma}
\Proofs\MainProofs
\begin{noteproof}{bounds}
  \Step\ProofBy{\EntryRef{positive}}{x>0}
  \ProofSince{x>0}{-x<0}
  \ProofByDisplay{\EntryRef{point}, \EntryRef{positive}}{
    \FormulaRows{x+2>2\\\land x+3>3}}
  \ProofSinceDisplay{-x<0}{-x-1<-1}
  \ProofLine[\EntryRef{positive}]{Then}{x+4>4}
  \ProofDisplay[\EntryRef{positive}]{x+5>5}
  \ProofAligned[\EntryRef{positive}]{&x+6>6\\&\land x+7>7}
  \ProofLine{Then}{x+8>8}
  \Step
"""
        # Force several page turns inside a proof. A reason and the claim
        # it supports must always be on the same page.
        for i in range(10, 22):
            source += rf"\ProofSinceDisplay{{{i}>0}}{{{i}+1>1}}"
            source += rf"\ProofByDisplay{{\StepRef{{1}}}}{{x+{i}>{i}}}"
        source += r"\ProofLine{Then}{x+1>1}\end{noteproof}\end{document}"
        with tempfile.TemporaryDirectory() as folder:
            path, aux = self.compile_fixture(folder, source)
            targets = dict(re.findall(
                r"\\newlabel\{([^{}]+)\}\{\{[^{}]*\}\{\d+\}\{[^{}]*\}\{([^{}]+)\}", aux))
            with pdfplumber.open(path) as pdf:
                pages = ["".join(p.extract_text().split()).replace("−", "-") for p in pdf.pages[1:]]
                self.assertGreater(len(pages), 2)
                links = [a["data"]["A"]["D"] for p in pdf.pages[1:] for a in p.annots]
                links = [d.decode() if isinstance(d, bytes) else d for d in links]
                self.assertEqual(links, [targets["res:bounds"], targets["tn:positive"],
                                        targets["tn:point"]] + [targets["tn:positive"]] * 4
                                 + [targets["step:bounds:1"]] * 12)
                lines = [t for t, _ in self.baselines(pdf.pages[1].chars)]
                self.assertIn("Lemma1.Step1ByA1(b),x>0.", lines)
                self.assertIn("Sincex>0,-x<0.", lines)
        text = "\n".join(pages)
        for claim in ("ByA1(a),A1(b),x+2>2∧x+3>3.", "Since-x<0,-x-1<-1.",
                      "ByA1(b),x+4>4.", "ByA1(b),x+5>5.", "ByA1(b),x+6>6∧x+7>7.",
                      "Thenx+8>8."):
            self.assertIn(claim, text)
        for i in range(10, 22):
            self.assertIn(f"Since{i}>0,{i}+1>1.", text)
            self.assertIn(f"ByStep1,x+{i}>{i}.", text)

    def test_invalid_proof_reasons(self):
        start = r"\documentclass{theorynote}\begin{document}\MainStatements"
        proof = r"\Proofs\MainProofs\begin{noteproof}{example}"
        for body, error in [
            (r"\ProofSince{x>0}{x+1>1}", b"Inference outside a proof"),
            (r"\ProofByDisplay{\EntryRef{data}}{x>0}", b"Inference outside a proof"),
            (proof + r"\ProofBy{ }{x>0}", b"Empty reason"),
            (proof + r"\ProofSinceDisplay{}{x>0}", b"Empty reason"),
            (proof + r"\ProofSince{x>0}{ }", b"Empty conclusion"),
            (proof + r"\ProofByDisplay{\EntryRef{data}}{}", b"Empty conclusion"),
            (proof + r"\ProofLine{By}{x>0}", b"Missing separate reason"),
            (proof + r"\ProofLine{Since}{x>0}", b"Missing separate reason"),
        ]:
            with self.subTest(body=body), tempfile.TemporaryDirectory() as folder:
                self.compile_fixture(folder, start + body + r"\end{document}", reject=error)

    def test_local_premise_links(self):
        # The first result continues on another page. A second result and a
        # supplementary lemma each reuse the same glyph with their own target.
        source = r"""\documentclass{theorynote}
\geometry{paperheight=120mm}
\begin{document}
\MainStatements
\begin{assumption}{Data}{data}
  \Let{point}{x\in\mathbb{R}}
  \Suppose{positive}{x>0}
\end{assumption}
"""
        proofs = r"\Proofs\MainProofs"
        cases = [("first", "abcdefgh"), ("second", "ab"), ("extra", "ab")]
        for key, letters in cases:
            kind = "lemma" if key == "extra" else "theorem"
            if key == "extra":
                source += r"\SupplementaryResults"
                proofs += r"\SupplementaryProofs"
            source += rf"\begin{{{kind}}}{{Powers}}{{{key}}}\SharedPremises{{point}}"
            proofs += rf"\begin{{noteproof}}{{{key}}}"
            for n, letter in enumerate(letters):
                refs = "*" if n == 0 else "*,positive"
                claim = r"x^2\ge 0" if n == 0 else rf"x^{n}>0"
                source += rf"\ResultPart{{{letter}}}\Premises{{{refs}}}\Conclusion{{{claim}}}"
                proofs += rf"\ProofPart{{{letter}}}\ProofLine{{Then}}{{{claim}}}"
            source += rf"\end{{{kind}}}"
            proofs += r"\end{noteproof}"
        source += proofs + r"\end{document}"
        for brief in (False, True):
            with self.subTest(brief=brief), tempfile.TemporaryDirectory() as folder:
                prefix = r"\def\StatementsOnly{1}" if brief else ""
                path, aux = self.compile_fixture(folder, prefix + source)
                labels = {key: (int(page), target) for key, page, target in re.findall(
                    r"\\newlabel\{([^{}]+)\}\{\{\(\*\)\}\{(\d+)\}\{Premises\}\{([^{}]+)\}", aux)}
                included = cases[:2] if brief else cases
                self.assertEqual(set(labels), {"shared:" + k for k, _ in included})
                self.assertEqual(len({target for _, target in labels.values()}), len(included))
                expected = [labels["shared:" + k][1] for k, letters in included for _ in letters]
                parts = [(k, a) for k, letters in included for a in letters]
                zones = ("stmt",) if brief else ("stmt", "proofpart")
                order = [(zone, k, a) for zone in zones for k, a in parts]
                targets = {key: (page, dest) for key, page, dest in re.findall(
                    r"\\newlabel\{((?:stmt|proofpart):[^{}]+)\}\{\{[^{}]*\}\{(\d+)\}\{[^{}]*\}\{([^{}]+)\}", aux)}
                self.assertEqual(set(targets), {":".join(part) for part in order})
                with pdfplumber.open(path) as pdf:
                    stars, headings, pages = [], [], []
                    seen = 0
                    for page in pdf.pages:
                        for word in page.extract_words():
                            if word["text"] == "Premises":
                                headings.append(page.page_number)
                            part = re.fullmatch(r"\(([a-z])\)", word["text"])
                            if not part and word["text"] != "(∗),":
                                continue
                            x = (word["x0"] + word["x1"]) / 2
                            y = (word["top"] + word["bottom"]) / 2
                            links = [a["data"]["A"]["D"] for a in page.annots
                                     if a["x0"] <= x <= a["x1"] and a["top"] <= y <= a["bottom"]]
                            links = [d.decode() if isinstance(d, bytes) else d for d in links]
                            if part:
                                zone, key, letter = order[seen]
                                seen += 1
                                self.assertEqual(part[1], letter)
                                label = f"{zone}:{key}:{letter}"
                                self.check_landing(pdf, label, *targets[label], page.page_number)
                                other = "proofpart" if zone == "stmt" else "stmt"
                                want = [] if brief else [targets[f"{other}:{key}:{letter}"][1]]
                                self.assertEqual(links, want, label)
                                continue
                            self.assertEqual(len(links), 1)
                            stars.extend(links)
                            pages.append(page.page_number)
                    self.assertEqual(seen, len(order))
                    text = " ".join(" ".join(p.extract_text().split()) for p in pdf.pages)
                    self.assertEqual(text.count("(∗) Premises A1(a) (Data)."), len(included))
                    self.assertEqual(text.count("(a) If (∗), then"), len(included))
                    self.assertEqual(text.count("(b) If (∗), A1(b) (Data), then"), len(included))
                self.assertEqual(stars, expected)
                self.assertEqual(headings, [labels["shared:" + k][0] for k, _ in included])
                self.assertGreater(pages[len(cases[0][1]) - 1], headings[0])

    def test_invalid_shared_premises(self):
        header = r"\SharedPremises{value}"
        first = r"\ResultPart{a}\Premises{*}\Conclusion{x=x}"
        second = r"\ResultPart{b}\Premises{*}\Conclusion{x=x}"
        start = (r"\documentclass{theorynote}\def\StatementsOnly{1}\begin{document}"
                 r"\MainStatements\begin{assumption}{Data}{value}\Let{value}{x\in\mathbb{R}}"
                 r"\end{assumption}\begin{lemma}{Identity}{test}")
        for body, error in [
            (first + second, b"Misplaced *"),
            (r"\SharedPremises{}" + first + second, b"Empty premise"),
            (header + header + first + second, b"Expected one shared list"),
            (r"\ResultPart{a}" + header, b"Late shared premises"),
            (header + first, b"Shared premises need two"),
            (header + first + second.replace("*", "value"), b"Missing leading *"),
            (header + first + second.replace("*", "*,*"), b"Misplaced *"),
            (header + first + r"\ResultPart{b}\Then{x=x}", b"Shared premises require an If"),
            (header + first + second + r"\end{lemma}\begin{lemma}{Next}{next}" + first, b"Misplaced *"),
        ]:
            with self.subTest(body=body), tempfile.TemporaryDirectory() as folder:
                self.compile_fixture(folder, start + body + r"\end{lemma}\end{document}", reject=error)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--proof-targets"]:
        if len(sys.argv) != 3:
            raise SystemExit("usage: check_layout.py --proof-targets NOTE.pdf (with adjacent NOTE.aux)")
        path = Path(sys.argv[2])
        with pdfplumber.open(path) as pdf:
            count = proof_targets(pdf, path.with_suffix(".aux").read_text(encoding="utf-8"))
        print(f"Checked {count} visible proof targets. PDF layout only.")
    else:
        unittest.main()
