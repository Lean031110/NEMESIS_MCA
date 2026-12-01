"""Evaluator is deliberately separate from the agent observation path."""
import json, time
from pathlib import Path

def evaluate_run(scene, observations, events):
    start = time.perf_counter()
    visible = 0
    for obj in scene.objects:
        if abs(obj.x-scene.agent_x) <= 6 and abs(obj.y-scene.agent_y) <= 6: visible += 1
    return {"ground_truth_visible_objects": visible, "frames": len(observations),
            "events": len(events), "evaluator_seconds": time.perf_counter()-start,
            "limitations": ["Baseline 0 no hace detección semántica; esta métrica sólo comprueba trazabilidad."]}

def write_summary(out_dir, summary):
    Path(out_dir, "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n")
