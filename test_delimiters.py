"""Delimiter equivalence, visible-size mistakes and integral binding."""
import unittest

from check_delimiters import findings
from check_note import audit_note, formula_body, math_symbols
from test_check_note import DATA, TEX


class Delimiters(unittest.TestCase):
    def test_matched_sizes_preserve_dependencies(self):
        original = audit_note(TEX, DATA)
        for l, r in [("left", "right"), ("big", "big"), ("Bigl", "Bigr"),
                     ("biggl", "biggr"), ("Biggl", "Biggr")]:
            with self.subTest(l=l):
                tex = TEX.replace("d(x, T(x))", rf"d\{l}(x, T(x)\{r})")
                self.assertNotEqual(tex, TEX)
                note = audit_note(tex, DATA)
                self.assertEqual(note.clauses, original.clauses)
                self.assertEqual(note.deps, original.deps)
                self.assertEqual(note.readers, original.readers)

    def test_unequal_pairs(self):
        for l, r in [("(", ")"), ("[", "]"), ("[", ")"), (r"\{", r"\}"),
                     (r"\lbrace", r"\rbrace"), (r"\langle", r"\rangle"),
                     (r"\lfloor", r"\rfloor"), (r"\lceil", r"\rceil"),
                     (r"\lvert", r"\rvert"), (r"\lVert", r"\rVert"), ("|", "|"),
                     (r"\|", r"\|")]:
            for end in [r"\bigr", r"\Bigr"]:
                expr = rf"\bigl {l} x,y {end} {r}"
                with self.subTest(expr=expr):
                    if end == r"\bigr":
                        formula_body(expr, "match")
                    else:
                        with self.assertRaisesRegex(ValueError, "unequal delimiter sizes"):
                            formula_body(expr, "mismatch")
        for expr in [r"(x\bigr)", r"\bigl[x]", r"\Bigl(\bigl(x\bigr)\biggr)"]:
            with self.assertRaisesRegex(ValueError, "unequal delimiter sizes"):
                formula_body(expr, "mismatch")

    def test_injected_size_faults_reach_release_checker(self):
        for old, new in [("T(p) = p", r"T\bigl(p\Bigr) = p"),
                         (r"\bigl(1 + n(1 - q)\bigr)", r"\Bigl(1 + n(1 - q)\bigr)")]:
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, "unequal delimiter sizes"):
                audit_note(TEX.replace(old, new), DATA)

    def test_automatic_and_fixed_across_rows(self):
        formula_body(r"\FormulaRows{\Bigl(x +\\ y\Bigr)}", "fixed")
        formula_body(r"\left(\begin{bmatrix}x&y\\u&v\end{bmatrix}\right)", "matrix")
        for body in [r"\FormulaRows{\left(x +\\ y\right)}",
                     r"\FormulaRows{\left(x +\ClauseBreak y\right)}",
                     r"\begin{pmatrix}\left(x&y\right)\end{pmatrix}"]:
            with self.assertRaisesRegex(ValueError, "cannot cross"):
                formula_body(body, "rows")
        with self.assertRaisesRegex(ValueError, "cannot cross"):
            formula_body(r"\left(x&y\right)", "aligned", aligned=True)

    def test_visual_review_hints(self):
        for expr in [r"(\frac{a}{b})", r"\lVert\sum_i x_i\rVert", r"|\int_A f|",
                     r"[\lim_{n\to\infty} x_n]", r"(\bigcup_{i\in I} A_i)",
                     r"\Biggl(x\Biggr)", r"[\Bigl(x+y\Bigr)]"]:
            marks = list(findings(expr))
            self.assertTrue(marks, expr)
            self.assertFalse(any(item.error for item in marks), expr)
        for expr in [r"\left(\frac{a}{b}\right)", r"\Bigl(x+y\Bigr)", r"\left.f\right|_A",
                     r"\left\{x\middle|P(x)\right\}", r"\bigl[0,1\bigr)",
                     r"\Big\{x\Big|\,\int_A |x|^2\Big\}", r"\mid \vert x \vert",
                     r"{f|_A}{\int f}{g|_B}", r"\bigl(x\bigr) % \Bigl(x\bigr)"]:
            self.assertFalse(list(findings(expr)), expr)

    def test_separately_scaled_rows_need_visual_review(self):
        for br in (r"\\", r"\ClauseBreak "):
            expr = (r"\left\{x\in X\middle| P(x)\right. " + br +
                    r"\land \left. \sum_i f_i(x) = 1\right\}")
            hints = list(findings(expr))
            self.assertEqual(len(hints), 1)
            self.assertFalse(hints[0].error)
            self.assertIn("independently sized", hints[0].message)
            formula_body(r"\FormulaRows{" + expr + "}", "split")
        self.assertFalse(list(findings(r"\left.f\right|_A \\ y = z")))

    def test_substack_has_its_own_rows(self):
        limit = r"\lim_{\substack{r\to 0\\ y + r e^{(i)}\in G}}"
        outer = r"\left[\left\{a\in G\middle|" + limit + r" f(r)=a\right\}\right]"
        formula_body(outer, "local rows")
        formula_body(r"\FormulaRows{" + outer + r"\\ y=0}", "two rows")
        for broken in [outer.replace("f(r)", r"\\ f(r)"),
                       outer.replace(r"r\to 0", r"\left(r\to 0").replace(r"\in G", r"\in G\right)")]:
            with self.assertRaisesRegex(ValueError, "cannot cross"):
                formula_body(broken, "crossed", aligned=True)
        with self.assertRaisesRegex(ValueError, "at least two rows"):
            formula_body(r"\FormulaRows{" + outer + "}", "only a subscript break")

    def test_sizing_does_not_bypass_math_rules(self):
        for expr in [r"\left[P \land Q \lor R\right]", r"\bigl[P\land Q\lor R\bigr]"]:
            with self.assertRaisesRegex(ValueError, "mixed connectives"):
                formula_body(expr, "mix")
        formula = r"\Bigl[\forall x\in X\colon P(x)\Bigr]\land Q(x)"
        self.assertEqual(math_symbols(formula_body(formula, "local"), True), {"X", "P", "Q", "x"})
        old = r"\ProofSince{\lim_{n \to \infty} \bigl(1 + n(1 - q)\bigr)^{-1} = 0}"
        bad = TEX.replace(old, r"\ProofSince{\lim_{n \to \infty} q^{n} = 0}")
        with self.assertRaisesRegex(ValueError, "own reason"):
            audit_note(bad, DATA)


class IntegrationVariable(unittest.TestCase):
    def test_measure_and_sample(self):
        expr = r"\int_\Omega X(\omega)\,\mathbb{P}_\theta(\mathrm{d}\omega)"
        self.assertEqual(math_symbols(expr, True), {r"\Omega", "X", r"\mathbb{P}", r"\theta"})
        kernel = r"v\bigl(X_{i h,h}(x,y)\bigr)"
        for extra in ["", r"y^\top"]:
            body = kernel + extra
            family = r"\int(" + body + r")_{y\in\mathbb{R}^m}\,\mathrm{d}\gamma_m"
            measure = r"\int_{\mathbb{R}^m}" + body + r"\,\gamma_m(\mathrm{d}y)"
            self.assertEqual(math_symbols(measure, True), math_symbols(family, True))
            self.assertEqual(math_symbols(measure, True), set("vXihxm") | {r"\gamma"})

    def test_limits_measure_and_siblings_do_not_bind(self):
        expr = r"\int_A f(y)\,\mu(\mathrm{d}y)"
        for bad in [expr + "+y", "y+" + expr, expr.replace("_A", "_{A(y)}"),
                    expr.replace(r"\mu", r"\mu_y"), expr.replace("{d}y", "{d}t"),
                    expr.replace(r"\int_A", ""), expr.replace(r"\mu", r"+\mu"),
                    expr.replace(r"\mu", r"=\mu"), expr.replace(r"\mu", r",\mu"),
                    expr.replace(r"\mu", r"\land\mu"), r"(\int_A f(y))\mu(\mathrm{d}y)"]:
            self.assertIn("y", math_symbols(bad, True), bad)
        self.assertEqual(math_symbols(expr, True), {"A", "f", r"\mu"})

    def test_nested_integrals(self):
        expr = r"\int_0^h (\int_X f(s,y)\nu(\mathrm{d}y))\,\mathrm{L}(\mathrm{d}s)"
        self.assertEqual(math_symbols(expr, True), {"h", "X", "f", r"\nu"})
        outside = expr.replace("))", ")+g(y))")
        self.assertIn("y", math_symbols(outside, True))

    def test_joint_measure(self):
        expr = (r"\int_{V^M} \Bigl\lVert f(v) - l\Bigr\rVert^2"
                r"\,\Lambda_{i,x}^{\otimes M}(\mathrm{d}v,\mathrm{d}l)")
        self.assertEqual(math_symbols(formula_body(expr, "joint"), True),
                         {"V", "M", "f", "i", "x", r"\Lambda"})
        for var in ("v", "l"):
            for other in (expr + "+" + var, expr.replace("V", "V(" + var + ")", 1),
                          expr.replace("i,x", "i," + var), expr.replace("otimes M", "otimes " + var)):
                self.assertIn(var, math_symbols(formula_body(other, "scope"), True))
        with self.assertRaisesRegex(ValueError, "duplicate integration variable"):
            math_symbols(expr.replace("{d}l", "{d}v"), True)
        bad = expr.replace(r",\mathrm{d}l", ",l")
        self.assertIn("l", math_symbols(bad, True))
