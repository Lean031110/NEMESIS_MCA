#!/usr/bin/env python3
"""Tests for `check_documents.py`: the checker, and its declared scope.

Two different defects are tested.  The first is the check itself: a published
number that the engine no longer reproduces must be reported.  The second is the
*scope*: the checker claims a coverage, and that claim must be complete (every
document under `docs/` is verified or declared out of scope with a reason),
current (every declared section still exists) and machine-readable.

Run from `tools/statistical-audit`:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(TOOL, "..", ".."))
sys.path.insert(0, TOOL)

import check_documents as d  # noqa: E402

RESULTS = os.path.join(TOOL, "results", "omega2_results.json")


def repo_docs() -> set:
    """Every Markdown document under `docs/`, relative to the repository root."""
    out = set()
    for root, _dirs, files in os.walk(os.path.join(REPO, "docs")):
        for name in files:
            if name.endswith(".md"):
                rel = os.path.relpath(os.path.join(root, name), REPO)
                out.add(rel.replace(os.sep, "/"))
    return out


def out_of_scope_docs() -> set:
    out = set()
    for docs, _reason in d.OUT_OF_SCOPE:
        out.update(docs)
    return out


def covered_docs() -> set:
    return {row[0] for row in d.CHECKS}


class TestDeclaredScope(unittest.TestCase):
    """The declaration is the whole corpus, and it is not stale."""

    def test_every_document_is_verified_or_declared(self):
        undeclared = sorted(repo_docs() - covered_docs() - out_of_scope_docs())
        self.assertEqual(undeclared, [],
                         "a document under docs/ is in neither CHECKS nor "
                         "OUT_OF_SCOPE: its numbers cannot drift silently")

    def test_no_declaration_points_at_a_missing_document(self):
        missing = sorted((covered_docs() | out_of_scope_docs()) - repo_docs())
        self.assertEqual(missing, [])

    def test_a_document_is_not_both_verified_and_out_of_scope(self):
        self.assertEqual(sorted(covered_docs() & out_of_scope_docs()), [])

    def test_every_declared_section_still_exists(self):
        for doc, heading, _prefix, _specs in d.CHECKS:
            with open(os.path.join(REPO, doc), encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn(heading, text, f"{doc}: section {heading} disappeared")
            self.assertTrue(d.section_text(text, heading),
                            f"{doc}: section {heading} is empty")

    def test_every_out_of_scope_group_has_a_reason(self):
        for docs, reason in d.OUT_OF_SCOPE:
            self.assertTrue(docs)
            self.assertGreater(len(reason), 20, docs)

    def test_every_row_names_an_existing_line(self):
        for doc, heading, prefix, _specs in d.CHECKS:
            with open(os.path.join(REPO, doc), encoding="utf-8") as fh:
                text = fh.read()
            scope = d.section_text(text, heading)
            self.assertIsNotNone(d.find_line(scope, prefix),
                                 f"{doc} [{heading}]: line {prefix!r} not found")

    def test_coverage_is_derived_from_the_rows(self):
        cov = d.coverage_report()
        self.assertEqual(cov["row_count"], len(d.CHECKS))
        self.assertEqual(cov["value_count"], sum(len(specs) for *_r, specs in d.CHECKS))
        self.assertEqual(set(cov["covered_documents"]), covered_docs())
        for row in cov["rows"]:
            self.assertRegex(row["document"], r"\.md$")
            self.assertTrue(row["json_paths"])
            self.assertEqual(len(row["json_paths"]), len(row["tolerances"]))
        self.assertTrue(cov["rule"])
        self.assertTrue(cov["out_of_scope"])


class TestChecker(unittest.TestCase):
    """The checker against a real results file and a manipulated document."""

    def run_tool(self, *extra: str, doc_root: str | None = None) -> tuple:
        argv = [sys.executable, os.path.join(TOOL, "check_documents.py"),
                "--json", RESULTS]
        if doc_root:
            argv += ["--doc-root", doc_root]
        argv += list(extra)
        res = subprocess.run(argv, capture_output=True, text=True, check=False, cwd=TOOL)
        return res.returncode, res.stdout + res.stderr

    def test_recorded_documents_pass(self):
        code, out = self.run_tool()
        self.assertEqual(code, 0, out)

    def test_a_drifted_published_number_fails(self):
        doc = "docs/experiments/HYPOTHESIS_MATRIX.md"
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(REPO, "docs"), os.path.join(tmp, "docs"))
            path = os.path.join(tmp, doc)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            # The conjunction-power row at n = 34: change one published value by
            # a full 0.1, far outside its stated Monte Carlo tolerance.
            old = "| 34 | 0,7815"
            self.assertIn(old, text)
            text = text.replace(old, "| 34 | 0,8815", 1)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            code, out = self.run_tool(doc_root=tmp)
            self.assertEqual(code, 1, out)
            self.assertIn("FAIL", out)
            self.assertIn("HYPOTHESIS_MATRIX.md", out)

    def test_a_missing_section_fails(self):
        doc = "docs/experiments/HYPOTHESIS_MATRIX.md"
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(REPO, "docs"), os.path.join(tmp, "docs"))
            path = os.path.join(tmp, doc)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text.replace("### 5.9", "### Power (renamed)"))
            code, out = self.run_tool(doc_root=tmp)
            self.assertEqual(code, 1, out)
            self.assertIn("section", out)

    def test_coverage_out_writes_the_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "coverage.json")
            code, out = self.run_tool("--coverage-out", path, "--quiet")
            self.assertEqual(code, 0, out)
            with open(path, encoding="utf-8") as fh:
                cov = json.load(fh)
            self.assertEqual(cov["row_count"], len(d.CHECKS))
            self.assertIn("docs/experiments/HYPOTHESIS_MATRIX.md",
                          cov["covered_documents"])
            self.assertTrue(cov["out_of_scope"])
            declared = {doc for group in cov["out_of_scope"] for doc in group["documents"]}
            self.assertIn("docs/review/OMEGA3_REPRODUCIBILITY.md", declared)


if __name__ == "__main__":
    unittest.main()
