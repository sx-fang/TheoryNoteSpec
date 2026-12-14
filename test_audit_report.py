"""Check the report contract with the published example and planted defects."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from audit_report import check_audit
from check_note import audit_note
from test_check_note import DATA, TEX


TEMPLATE = Path(__file__).resolve().parent / "template"
REPORT = (TEMPLATE / "audit_report.example.md").read_text(encoding="utf-8")
GUIDE = (TEMPLATE / "README.md").read_text(encoding="utf-8")
FINDING = re.search(r"^```md\n(### F1 .*?)\n```$", GUIDE, re.M | re.S)[1]
REPAIRED = REPORT.removesuffix("None.\n") + FINDING + "\n"


class ReportChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.deps = audit_note(TEX, DATA).deps

    def test_clean_and_repaired_reports(self):
        self.assertEqual(check_audit(REPORT, self.deps), 0)
        self.assertEqual(check_audit(REPAIRED, self.deps), 1)
        for kind in ("reconstruction error", "ill-defined expression", "proof gap"):
            with self.subTest(kind=kind):
                finding = REPAIRED.replace("invalid inference", kind)
                self.assertEqual(check_audit(finding, self.deps), 1)

    def test_unresolved_issues_block_acceptance(self):
        for state in ("open", "blocked", "refuted"):
            with self.subTest(state=state), self.assertRaisesRegex(ValueError, "estimate"):
                check_audit(REPORT.replace("[checked]", f"[{state}]", 1), self.deps)
        for kind, state in (("proof gap", "open"), ("invalid inference", "open"),
                            ("false claim", "refuted"), ("false claim", "resolved"),
                            ("proof gap", "refuted")):
            text = REPAIRED.replace("invalid inference", kind).replace("[resolved]", f"[{state}]")
            with self.subTest(kind=kind, state=state), self.assertRaisesRegex(ValueError, "F1"):
                check_audit(text, self.deps)

    def test_affected_clauses_include_transitive_users(self):
        text = REPAIRED.replace("**Affected** iteration:b", "**Affected** iteration:a")
        with self.assertRaisesRegex(ValueError, "iteration:b"):
            check_audit(text, self.deps)
        text = text.replace("**Affected** iteration:a", "**Affected** iteration:a, iteration:b")
        self.assertEqual(check_audit(text, self.deps), 1)
        chain = dict(self.deps, estimate={"iteration:b"})
        with self.assertRaisesRegex(ValueError, "estimate"):
            check_audit(text, chain)

    def test_malformed_records(self):
        for text in (
            REPORT.replace("**Lean**", "**Source**"),
            REPORT.replace("### variation [checked]", ""),
            REPORT.replace("### variation", "### estimate"),
            REPORT.replace("None.", ""),
            REPAIRED.replace("**Evidence**", "**Location**"),
            REPAIRED.replace("invalid inference", "unknown"),
            REPAIRED.replace("**Affected** iteration:b", "**Affected** invalid"),
            REPAIRED.replace("**Affected** iteration:b", "**Affected** iteration:b, iteration:b"),
            REPAIRED + "\n" + FINDING,
        ):
            with self.assertRaises(ValueError):
                check_audit(text, self.deps)

    def test_source_only_problem_cannot_be_hidden(self):
        text = REPAIRED.replace("**Affected** iteration:b", "**Affected** none")
        with self.assertRaisesRegex(ValueError, "F1"):
            check_audit(text.replace("[resolved]", "[open]"), self.deps)

    def test_cli_checks_the_report_before_export(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "audit_report.md"
            export = Path(directory) / "note.tex"
            example = TEMPLATE / "theory_note_template"
            command = [sys.executable, "-B", str(TEMPLATE.parent / "check_note.py"),
                       str(example.with_suffix(".tex")), str(example.with_suffix(".json")),
                       "--audit", str(report), "--export", str(export)]
            report.write_text(REPAIRED.replace("[resolved]", "[open]"), encoding="utf-8")
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"F1 [open]", result.stderr)
            self.assertFalse(export.exists())
            report.write_text(REPAIRED, encoding="utf-8")
            result = subprocess.run(command, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(export.exists())


if __name__ == "__main__":
    unittest.main()
