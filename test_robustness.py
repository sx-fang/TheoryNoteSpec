"""Equivalence checks and deliberate faults in the standard template."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_note import Audit, audit_note, diagnose_usage, math_symbols
from check_premises import check_rows
from test_check_note import TEX, DATA, ROOT, CLS

START = r"\Define{residual}{"
RESIDUAL = r"r(x) := d(x, T(x))"


def change_definition(prefix="", heads=(), definition=RESIDUAL):
    data = copy.deepcopy(DATA)
    data["entries"]["residual"]["introduces"].extend(heads)
    return TEX.replace(START, START + prefix).replace(RESIDUAL, definition), data


class Definitions(unittest.TestCase):
    def test_identical_dependency_after_inserting_constant(self):
        for prefix, heads in [("", []), ("u := 1, ", ["u"])]:
            for rhs in ["r(x)", "1 + r(x)", r"d(x,T(x)) + r(x)", r"\frac{r(x)}{2}"]:
                with self.subTest(prefix=prefix, rhs=rhs), self.assertRaisesRegex(ValueError, "recursive"):
                    audit_note(*change_definition(prefix, heads, "r(x) := " + rhs))

    def test_rhs_and_cycles(self):
        for prefix, names in [
                ("u:=v, ", ["u","v"]), ("u:=v, v:=u+1, ", ["u","v"]),
                ("u:=v, v:=1, ", ["u","v"]), ("u:=1, v:=v, ", ["u","v"]),
                ("u:=1, v:=v, ", ["u"]), ("u:=v, v:=w, w:=u, ", ["u","v","w"]),
                ("u+1:=1, ", ["u"]), (r"\sqrt:=0, ", []), ("d:=1, ", []),
                ("u:=1, v:=(w:=u), ", ["u","v","w"]), ("u:=1, v:=u, ", ["u"]),
                ("(u,v):=(1,u), ", ["u","v"]), ("u:=1, v:=u, ", ["u","v","v"]),
                ("u:=1, u:=2, ", ["u"]), ("u:=, ", ["u"]),
                (r"u:=\{v\}, ", ["u","v"]), (r"u:=\frac{v}{2}, ", ["u","v"]),
                ("u:=1, ", ["u","x"]), (r"\forall t\in V\colon f(t):=1, V:=X, ", ["f","V"])]:
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                audit_note(*change_definition(prefix, names))
        note = audit_note(*change_definition("u:=1, v:=u+1, ", ["v","u"]))
        self.assertEqual(note.clauses, audit_note(TEX, DATA).clauses)

    def test_local_dependency_in_a_quantified_body(self):
        audit_note(*change_definition(r"u:=1,\quad v:=\{v\in X\mid d(v,v)=0\}, ", ["u","v"]))
        with self.assertRaises(ValueError):
            audit_note(*change_definition(r"u:=1,\quad v:=\{x\in X\mid d(x,v)=0\}, ", ["u","v"]))

    def test_first_branch_and_progress(self):
        for rhs in ["u_0:=1, u_1:=u_0+1", r"u_0:=1, \forall j\in\{0,1\}\colon u_{j+1}:=u_j"]:
            audit_note(*change_definition(rhs+", ", ["u"]))
        for rhs in ["u_0:=u_1, u_1:=u_0", "u_0:=1, u_1:=u_1",
                    "u_1:=u_0", "u_0:=1, u_1:=u_2, u_2:=u_1"]:
            with self.subTest(rhs=rhs), self.assertRaises(ValueError):
                audit_note(*change_definition(rhs+", ", ["u"]))

    def test_compound_brace_variants(self):
        for power in ["0^0", "0^{0}", "0^{ 0 }", "0 ^ { {0} }"]:
            for trans in [r"v^{\top}w", r"v^{ \top }w", r"v ^ { {\top} } w"]:
                expr = (power + r" := 1, \quad\forall v,w\in\mathbb{R}^2\colon " +
                        trans + r" := \sum_{j=1}^2 v_j w_j")
                with self.subTest(expr=expr):
                    audit_note(*change_definition(expr + ", ", ["0^0",r"\top"]))

    def test_simultaneous_and_sequential_definitions(self):
        for opening in ["u:=1,v:=2,", "(u,v):=(1,2),", "{u}:=1,{v}:=2,"]:
            note = audit_note(*change_definition(opening+"w:=u+v,", ["u","v","w"]))
            self.assertEqual({note.symbols[k] for k in "uvw"}, {"residual"})
        for wrong in ["(u,v):=(v,1),", "u:=v,v:=1,", "u:=1,v:=w,w:=u,"]:
            with self.assertRaises(ValueError):
                audit_note(*change_definition(wrong, list("uvw" if "w" in wrong else "uv")))

    def test_proof_local_order_and_decorations(self):
        start = r"\ProofLine{Define}{j :="
        self.assertIn(start, TEX)
        for definition in [r"u:=1,\quad u':=u", r"u:=1,\quad \widehat{u}:=u",
                           "u:=1,v:=u", r"u_{0}:=1,u_1:=u_0"]:
            audit_note(TEX.replace(start, r"\ProofLine{Define}{"+definition+",j :="), DATA)
        for bad in ["u:=u", "u:=v,v:=u", "u:=1,v:=v", r"u_{0}:=u_0", r"u':=u'"]:
            source = TEX.replace(start, r"\ProofLine{Define}{"+bad+",j :=")
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError,"local"):
                audit_note(source, DATA)
            with self.assertRaises(ValueError):
                audit_note(source)

    def test_branches_and_bound_variables(self):
        for prefix in [r"u:=1, v:=\begin{cases}u,&u=1,\\v,&u>1\end{cases},",
                       r"u:=1, v:=\{v\in X\mid d(v,v)=0\}\cup\{v\},",
                       r"\forall s\in\{0\}\colon u(s):=v(s), v(s):=1,"]:
            with self.assertRaises(ValueError):
                audit_note(*change_definition(prefix, ["u","v"]))
        tex, data = change_definition(r"u_2:=1,\forall j\in\{0,1\}\colon u_j:=u_{j+1},", ["u"])
        note = audit_note(tex, data)
        self.assertIn(("residual","u"), note.recursions)
        self.assertIn("Review definition residual (u)", "\n".join(note.usage_lines()))

    def test_fixed_names_and_joint_headers(self):
        manifest = {"entries":{"pair":{"introduces":[r"\alpha_0",r"\alpha_1"],"needs":[]}}}
        note = Audit(ROOT, manifest)
        note.formula(r"\alpha_{0},\alpha_{1}\in\mathbb{R}", "pair", "Let")
        note.formula(r"\alpha_0=\alpha_{ 1 }", "test", "Then", {"pair"})
        self.assertEqual(set(note.readers), {r"\alpha_0",r"\alpha_1"})
        for expr in [r"\alpha_0,\alpha_i\in\mathbb{R}",r"\alpha_0,\alpha_0\in\mathbb{R}"]:
            with self.assertRaises(ValueError):
                Audit(ROOT,manifest).formula(expr,"pair","Let")

    def test_fixed_numeric_index_does_not_declare_a_family(self):
        for actual in [r"\theta_0", r"\theta_{0}", r"\theta_{ {0} }"]:
            data = {"entries":{"p":{"introduces":[r"\theta_{0}"],"needs":[]}}}
            a = Audit(ROOT,data)
            a.formula(actual + r"\in\mathbb{R}", "p", "Let")
            a.formula(r"\theta_0=1", "test", "Then", {"p"})
            for bad in [r"\theta", r"\theta_1", r"\theta_{01}", r"\theta_i"]:
                with self.subTest(name=bad), self.assertRaises(ValueError):
                    a.formula(bad + "=1", "test", "Then", {"p"})
            with self.assertRaises(ValueError):
                a.formula(r"\forall\theta\in\mathbb{R}\colon \theta_0=\theta", "test", "Then", set())

    def test_equivalent_template_variants(self):
        expected = audit_note(TEX, DATA)
        for a,b in [(r"\mathbb{N}_{0}", r"\mathbb{ N }_0"),
                    (r"\mathbb{N}_{0}", r"\mathbb{ {N} }_{ {0} }"),
                    (r"\delta_{i}", r"\delta_{ {i} }"),
                    ("r(x) :=", "r( x )   := "), ("d(x, T(x))", r"d(x,\,T(x))")]:
            self.assertIn(a,TEX)
            note = audit_note(TEX.replace(a,b), DATA)
            for field in ("readers", "conditions", "symbols", "clauses", "deps"):
                self.assertEqual(getattr(note,field),getattr(expected,field))
        for bad in [r"\text{wrong}",r"\mathbb{XY}",r"\unknown{X}"]:
            with self.assertRaises(ValueError):
                math_symbols(bad,True)


class Manifest(unittest.TestCase):
    def test_source_step_records_are_independent_of_aux(self):
        a = Audit(ROOT,None)
        first = r"\newlabel{step:alpha:1}{{1}{3}{Proofs}{a}{}}"
        second = r"\newlabel{step:beta:1}{{1}{4}{Proofs}{b}{}}"
        a.proof_steps = {"alpha":1, "beta":1}
        a.check_aux(first+second)
        for bad in [first, second+first, first+first, first+second.replace("{b}", "{a}"),
                    first+second.replace("beta:1","beta:2"), first+second.replace("{4}","{}")]:
            with self.assertRaisesRegex(ValueError,"Step"):
                a.check_aux(bad)
        a.step_labels = ["step:beta:1","step:alpha:1"]
        with self.assertRaisesRegex(ValueError,"inconsistent"):
            a.check_aux(first+second)
        for n in [True, -1, 2.0, "1"]:
            a.proof_steps = {"alpha":n}
            with self.assertRaisesRegex(ValueError,"invalid"):
                a.check_aux(first)

    def test_legacy_manifest_wrong_types(self):
        source = (r"\label{sd:x}\label{start}\textbf{If} "
                  r"\hyperref[sd:x]{A\ref*{sd:x}}, \textbf{then}\label{end}")
        good = dict(name="clause", start="start", end="end", premises=["x"])
        self.assertEqual(check_rows(source,[good]),{"clause":["x"]})
        for field, value in [("premises","x"),("unconditional",1),("rows",[]),
                             ("rows",["ab"]),("rows",[["start"]]),("name",None)]:
            with self.assertRaises(ValueError):
                check_rows(source,[{**good,field:value}])

    def test_bad_types_and_cross_references(self):
        for path, value in [
            (("entries","residual","introduces"),"r"), (("entries","residual","needs"),{}),
            (("entries","residual","introduces"),[{}]), (("entries","residual","needs"),["missing"]),
            (("entries","residual","needs"),["map"]), (("entries","residual","introducces"),["r"]),
            (("groups",0,"members"), ["space","space"]), (("groups",0,"entries"),"space"),
            (("clauses",0,"name"),None), (("clauses",0,"premises"),[[]]),
            (("clauses",0,"references"),["space","fictitious"]), (("clauses",0,"unconditional"),1),
            (("entries","residual"),None), (("unrecognized",), {})]:
            data = copy.deepcopy(DATA)
            here=data
            for key in path[:-1]:
                here=here[key]
            here[path[-1]]=value
            with self.subTest(path=path), self.assertRaises(ValueError) as caught:
                audit_note(TEX,data)
            self.assertIn(path[0],str(caught.exception))

    def test_duplicate_json_and_nonfinite_constants(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            (d/"theorynote.cls").write_text(CLS,encoding="utf8",newline="\n")
            (d/"note.tex").write_text(TEX,encoding="utf8")
            clean = json.dumps(DATA)
            for bad in ['{"groups":[],'+clean[1:],
                        clean.replace('"introduces":',r'"introduc\u0065s": [],"introduces":',1),
                        '{"groups":NaN,'+clean[1:]]:
                (d/"note.json").write_text(bad,encoding="utf8")
                for checker,flags in [("check_note.py",[]),("check_note.py",["--diagnose-usage"]),
                                      ("check_premises.py",[])]:
                    run = subprocess.run([sys.executable,"-B",ROOT/checker,"note.tex","note.json",*flags],
                                         capture_output=True,cwd=d,encoding="utf8")
                    self.assertNotEqual(run.returncode,0,checker)
                    self.assertNotIn("Traceback",run.stderr)
                    self.assertIn("note.json",run.stderr)

    def test_diagnostic_validates_inputs(self):
        for field,value in [("name",{}),("references",None),("premises","space"),("unconditional",0)]:
            data=copy.deepcopy(DATA)
            data["clauses"][0][field]=value
            with self.assertRaises(ValueError):
                diagnose_usage(TEX,data)

    def test_line_numbers_include_comments(self):
        t,m=change_definition("% explanation\nu:=v, v:=u, ",["u","v"])
        with self.assertRaises(ValueError) as exc:
            audit_note(t,m)
        self.assertIn("residual",str(exc.exception))
        self.assertIn("line "+str(t[:t.index(START)].count("\n")+1),str(exc.exception))
        with self.assertRaisesRegex(ValueError,"line "+str(TEX[:TEX.index(START)].count("\n")+1)):
            audit_note(TEX.replace(START,r"\Wrong{residual}{"),DATA)


if __name__=="__main__":
    unittest.main()
