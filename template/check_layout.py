"""Opt-in PDF regression for the class. Requires pdfLaTeX and pdfplumber."""

from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata
import unittest

import pdfplumber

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
  \Introduce{data}{\FormulaRows{p\in X,\\T\colon X\to X}}
  \Suppose{point}{T(p)=p}
\end{assumption}
\end{document}
"""


class Layout(unittest.TestCase):
    def test_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            build = Path(folder)
            shutil.copyfile(Path(__file__).with_name("theorynote.cls"), build / "theorynote.cls")
            (build / "rows.tex").write_text(SOURCE, encoding="utf-8")
            for _ in range(3):
                run = subprocess.run(
                    ["pdflatex", "-no-shell-escape", "-halt-on-error", "-interaction=nonstopmode",
                     "rows.tex"], cwd=build, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertEqual(run.returncode, 0, run.stdout[-1200:])
            log = (build / "rows.log").read_text(encoding="utf-8", errors="replace")
            self.assertIsNone(re.search(r"Warning:|Overfull|Underfull|Missing character", log))
            aux = (build / "rows.aux").read_text(encoding="utf-8")
            target = re.search(r"\\newlabel\{tn:families:b\}\{\{D4\(b\)\}\{2\}\{\}\{([^{}]+)\}", aux)
            self.assertIsNotNone(target)
            with pdfplumber.open(build / "rows.pdf") as pdf:
                self.assertEqual(len(pdf.pages), 2)
                destinations = [a["data"].get("A", {}).get("D") for a in pdf.pages[1].annots]
                self.assertTrue(any(d in (target[1], target[1].encode()) for d in destinations))
                chars = [c for page in pdf.pages for c in page.chars]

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
            ("A5(a)Introduce", "p∈X,", "T:X→X."),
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


if __name__ == "__main__":
    unittest.main()
