#!/usr/bin/env python3
"""Tests for `verify_manifest.py`, on manipulated copies of the recorded run.

Every case starts from the real `results/omega2_results.json` and
`results/omega2_manifest.json`, copies them, applies one manipulation and
re-synchronises the hashes when the point of the case is a *deeper* check than
the file hash.  A manifest that fails only because the file changed does not
prove that a missing block or a missing cell is detected.

Run from `tools/statistical-audit`:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.dirname(HERE)
sys.path.insert(0, TOOL)

import verify_manifest as v  # noqa: E402

DATA_PATH = os.path.join(TOOL, "results", "omega2_results.json")
MANIFEST_PATH = os.path.join(TOOL, "results", "omega2_manifest.json")


def file_sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def body_sha(data: dict) -> str:
    body = {k: (dict(val) if isinstance(val, dict) else val) for k, val in data.items()}
    body["_meta"].pop("results_body_sha256", None)
    return hashlib.sha256(json.dumps(body, indent=1, sort_keys=True).encode("utf-8")).hexdigest()


def sync(data: dict, man: dict, tmp: str, blocks: bool = True,
         cells: bool = False) -> None:
    """Recompute the file hash, and optionally the block and cell inventories.

    `blocks=False` keeps the recorded block hashes while the file is re-hashed:
    that is the "stale manifest" case.  `cells=False` leaves the recorded cell
    inventory alone so that a manipulated inventory survives to be tested.
    Keys that the manifest does not have are never recreated.
    """
    data["_meta"]["results_body_sha256"] = body_sha(data)
    man["results_body_sha256_recorded_in_meta"] = data["_meta"]["results_body_sha256"]
    if blocks and "blocks" in man:
        man["blocks"] = {k: {"sha256": v.sha256_obj(data[k])} for k in v.BLOCKS if k in data}
    if cells and "cells" in man:
        man["cells"] = [{"path": path, "k": cell["k"], "n": cell["n"], "p": cell["p"],
                         "status": cell.get("status"),
                         "wilson": cell.get("wilson"),
                         "wilson_informative": cell.get("wilson_informative")}
                        for path, cell in v.walk_cells({k: data[k] for k in v.BLOCKS if k in data})]
        man["cell_count"] = len(man["cells"])
    data_file = os.path.join(tmp, "data.json")
    with open(data_file, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
    man["results_file_sha256"] = file_sha(data_file)


class Base(unittest.TestCase):
    def setUp(self):
        with open(DATA_PATH, encoding="utf-8") as fh:
            self.data = json.load(fh)
        with open(MANIFEST_PATH, encoding="utf-8") as fh:
            self.man = json.load(fh)

    def run_tool(self, sync_hashes: bool = True, blocks: bool = True,
                 cells: bool = False) -> tuple:
        with tempfile.TemporaryDirectory() as tmp:
            if sync_hashes:
                sync(self.data, self.man, tmp, blocks=blocks, cells=cells)
            data_file = os.path.join(tmp, "data.json")
            man_file = os.path.join(tmp, "manifest.json")
            with open(data_file, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, indent=1, sort_keys=True)
            with open(man_file, "w", encoding="utf-8") as fh:
                json.dump(self.man, fh, indent=1, sort_keys=True)
            result = subprocess.run(
                [sys.executable, os.path.join(TOOL, "verify_manifest.py"),
                 "--json", data_file, "--manifest", man_file],
                capture_output=True, text=True, check=False, cwd=TOOL)
            return result.returncode, result.stdout + result.stderr


class TestBaseline(Base):
    def test_recorded_run_passes(self):
        code, out = self.run_tool()
        self.assertEqual(code, 0, out)
        for name in ("engine hash", "results hash", "body hash", "block inventory",
                     "block hashes", "cell inventory", "cell validity",
                     "minimum searches", "finite values"):
            self.assertIn(f"ok    {name}", out)

    def test_all_checks_are_reported(self):
        _code, out = self.run_tool()
        self.assertEqual(out.count("ok  ") + out.count("FAIL"), 9, out)


class TestBlocks(Base):
    def test_missing_block_in_results_fails(self):
        del self.data["conj_A"]
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  block inventory", out)
        self.assertIn("conj_A", out)

    def test_block_removed_from_manifest_fails(self):
        del self.man["blocks"]["estimand"]
        code, out = self.run_tool(blocks=False)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  block inventory", out)
        self.assertIn("missing_from_manifest=['estimand']", out)

    def test_invented_block_in_manifest_fails(self):
        self.man["blocks"]["not_a_block"] = {"sha256": "0" * 64}
        code, out = self.run_tool(blocks=False)
        self.assertEqual(code, 1)
        self.assertIn("listed_but_not_hashed=['not_a_block']", out)

    def test_changed_block_content_fails(self):
        self.data["conj_A"]["41"]["0.5"]["k"] += 1
        code, out = self.run_tool(blocks=False)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  block hashes", out)

    def test_extra_data_block_without_classification_fails(self):
        # A block that exists in the results but appears in neither BLOCKS nor
        # EXCLUDED_BLOCKS is unclassified coverage: the whole point of the
        # 31-block inventory is that no block can hide behind the global hash.
        self.data["not_quoted_anywhere"] = {"x": [1, 2, 3]}
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("block_in_neither_list=['not_quoted_anywhere']", out)

    def test_an_exclusion_declared_only_in_the_manifest_is_refused(self):
        # An exclusion must be declared in code, with its reason (EXCLUDED_BLOCKS),
        # and reproduced in the manifest. A manifest that excludes a block the
        # verifier does not exclude is a silent coverage hole.
        self.data["not_quoted_anywhere"] = {"x": [1, 2, 3]}
        self.man["block_coverage"]["excluded"] = {"not_quoted_anywhere": "test"}
        code, out = self.run_tool(blocks=False)
        self.assertEqual(code, 1)
        self.assertIn("declared_excluded_differs=['not_quoted_anywhere']", out)

    def test_stale_manifest_engine_hash_fails(self):
        self.man["engine_sha256"] = "0" * 64
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  engine hash", out)

    def test_edited_results_without_resync_fails(self):
        self.data["conj_A"]["41"]["0.5"]["k"] += 1
        code, out = self.run_tool(sync_hashes=False)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  results hash", out)


class TestCells(Base):
    def test_missing_cell_in_manifest_fails(self):
        self.man["cells"].pop(0)
        code, out = self.run_tool(sync_hashes=True)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell inventory", out)
        self.assertIn("missing=", out)

    def test_additional_cell_in_manifest_fails(self):
        self.man["cells"].append({"path": "/ghost/cell", "k": 1, "n": 2,
                                  "p": 0.5, "status": "estimated",
                                  "wilson": [0.1, 0.9], "wilson_informative": True})
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("extra=['/ghost/cell']", out)

    def test_changed_cell_count_fails(self):
        self.man["cell_count"] = 817
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell inventory", out)

    def test_cell_denominator_changed_fails(self):
        self.man["cells"][0]["n"] += 1
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell inventory", out)

    def test_count_above_denominator_fails(self):
        cell = v.walk_cells({"conj_A": self.data["conj_A"]})[0][1]
        cell["k"] = cell["n"] + 1
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell validity", out)

    def test_interval_that_excludes_the_estimate_fails(self):
        cell = v.walk_cells({"conj_A": self.data["conj_A"]})[0][1]
        cell["wilson"] = [0.0, 0.0]
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell validity", out)

    def test_a_cell_without_observations_is_declared(self):
        cell = v.walk_cells({"conj_A": self.data["conj_A"]})[0][1]
        cell.update({"k": 0, "n": 0, "p": None,
                     "status": "undefined_no_observations",
                     "wilson": [0.0, 1.0], "wilson_informative": False})
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 0, out)
        self.assertIn("declared undefined_no_observations", out)


class TestNoObservations(Base):
    """The n = 0 branch: one representation, and nothing else passes it."""

    def no_obs_cell(self) -> dict:
        """A recorded cell with no observation in its denominator."""
        cells = v.walk_cells({k: self.data[k] for k in v.BLOCKS if k in self.data})
        for _path, cell in cells:
            if cell["n"] == 0:
                return cell
        self.fail("the recorded run has no cell with an empty denominator")

    def test_the_recorded_run_keeps_its_empty_denominators(self):
        paths = [p for p, c in v.walk_cells({k: self.data[k] for k in v.BLOCKS
                                             if k in self.data}) if c["n"] == 0]
        # The two cells the OMEGA-3 audit found: the reserve branch is never
        # taken at sd0 = 1 and 2, so its conditional cell has no denominator.
        # `branch_crp` itself has a denominator (k = 0 out of reps) and stays an
        # estimated zero: the two are different objects and are not confused.
        self.assertEqual(paths, ["/robustness_sd0/1.0/e_comp_in_crp",
                                 "/robustness_sd0/2.0/e_comp_in_crp"])
        branch = self.data["robustness_sd0"]["1.0"]["branch_crp"]
        self.assertEqual((branch["k"], branch["n"]), (0, 20000))
        self.assertEqual(branch["status"], "estimated")
        for path, cell in v.walk_cells({"b": self.data["branch_prob"]}):
            self.assertNotEqual(cell["status"], "undefined_no_observations", path)

    def test_a_zero_rate_in_an_empty_denominator_fails(self):
        self.no_obs_cell()["p"] = 0.0
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell validity", out)
        self.assertIn("must publish p=null", out)

    def test_an_invented_rate_in_an_empty_denominator_fails(self):
        self.no_obs_cell()["p"] = 0.75
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("must publish p=null", out)

    def test_a_missing_status_fails(self):
        del self.no_obs_cell()["status"]
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell validity", out)

    def test_a_status_of_estimated_fails(self):
        self.no_obs_cell()["status"] = "estimated"
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("expected 'undefined_no_observations'", out)

    def test_a_missing_informative_flag_fails(self):
        del self.no_obs_cell()["wilson_informative"]
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("wilson_informative=None", out)

    def test_an_informative_flag_on_an_empty_denominator_fails(self):
        self.no_obs_cell()["wilson_informative"] = True
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell validity", out)

    def test_an_invented_interval_fails(self):
        self.no_obs_cell()["wilson"] = [0.0, 0.5]
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("non-informative [0.0, 1.0]", out)

    def test_an_event_in_an_empty_denominator_fails(self):
        self.no_obs_cell()["k"] = 1
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("n=0 with k=1", out)

    def test_a_given_denominator_with_a_null_estimate_fails(self):
        cell = self.no_obs_cell()
        cell["n"] = 5
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell validity", out)

    def test_an_estimated_cell_marked_as_unestimable_fails(self):
        cell = v.walk_cells({"conj_A": self.data["conj_A"]})[0][1]
        cell["status"] = "undefined_no_observations"
        cell["p"] = None
        cell["wilson_informative"] = False
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("expected 'estimated'", out)

    def test_an_estimate_that_is_not_k_over_n_fails(self):
        cell = v.walk_cells({"conj_A": self.data["conj_A"]})[0][1]
        cell["p"] = (cell["k"] + 1) / cell["n"]
        code, out = self.run_tool(cells=True)
        self.assertEqual(code, 1)
        self.assertIn("is not k/n", out)

    def test_the_manifest_status_must_match_the_results(self):
        entry = next(e for e in self.man["cells"] if e["n"] == 0)
        entry["status"] = "estimated"
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  cell inventory", out)

    def test_non_finite_value_fails(self):
        self.data["conj_A"]["41"]["0.5"]["p"] = float("nan")
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  finite values", out)


class TestMinimumSearches(Base):
    def _first(self) -> str:
        return sorted(self.man["minimum_searches"])[0]

    def test_empty_params_fail(self):
        self.man["minimum_searches"][self._first()]["params"] = {}
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  minimum searches", out)
        self.assertIn("params lack", out)

    def test_step_other_than_one_fails(self):
        self.man["minimum_searches"][self._first()]["step"] = 2
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("step=2", out)

    def test_trace_with_a_gap_fails(self):
        entry = self.man["minimum_searches"][self._first()]
        entry["trace_n"] = entry["trace_n"][:-1] + [entry["trace_n"][-1] + 2]
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("trace skips integers", out)

    def test_point_outside_the_trace_fails(self):
        entry = self.man["minimum_searches"][self._first()]
        entry["point"] = min(int(x) for x in entry["trace_n"]) - 5
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("is not in the trace", out)

    def test_wilson_size_below_the_point_fails(self):
        entry = self.man["minimum_searches"][self._first()]
        entry["wilson_lower"] = int(entry["point"]) - 1
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("Wilson size", out)

    def test_missing_search_fails(self):
        self.man["minimum_searches"].pop(self._first())
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("search set differs", out)

    def test_removed_data_search_fails(self):
        self.data["minn"].pop(sorted(self.data["minn"])[0])
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("search set differs", out)

    def test_incomplete_manifest_is_rejected(self):
        for key in ("cells", "blocks", "minimum_searches", "cell_count"):
            self.man.pop(key, None)
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("FAIL  block inventory", out)
        self.assertIn("FAIL  cell inventory", out)
        self.assertIn("FAIL  minimum searches", out)


if __name__ == "__main__":
    unittest.main()
