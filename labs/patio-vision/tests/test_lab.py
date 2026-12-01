import json, tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1]))
from patio_lab.world import SceneState
from patio_lab.runner import ExperimentRunner

class PatioLabTests(unittest.TestCase):
    def test_same_seed_same_truth_and_actions(self):
        a, b = SceneState.create(11), SceneState.create(11)
        actions = [{"type":"move","dx":1,"dy":0},{"type":"look","orientation":"S"},{"type":"wait"}]
        for action in actions:
            self.assertEqual(a.step(action), b.step(action))
        self.assertEqual(a.truth_hash(), b.truth_hash())
    def test_observation_has_no_object_ids(self):
        with tempfile.TemporaryDirectory() as d:
            ExperimentRunner(7, d).run(1)
            rows = [json.loads(x) for x in Path(d, "observations.jsonl").read_text().splitlines()]
            text = json.dumps(rows)
            for forbidden in ("ball_a", "box_a", "ground_truth_visible_objects"):
                self.assertNotIn(forbidden, text)
    def test_repeated_run_same_bytes(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            ExperimentRunner(7, a).run(2); ExperimentRunner(7, b).run(2)
            for name in ("manifest.json", "observations.jsonl", "events.jsonl", "frame-0000.ppm", "frame-0001.ppm"):
                self.assertEqual(Path(a,name).read_bytes(), Path(b,name).read_bytes(), name)

if __name__ == "__main__": unittest.main()
