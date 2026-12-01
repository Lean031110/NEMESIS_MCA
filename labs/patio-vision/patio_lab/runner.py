from pathlib import Path
import hashlib, json, platform, sys
from .world import SceneState
from .renderer import Renderer
from .sensor import RGBLocalSensor, observation_json
from .evaluator import evaluate_run, write_summary

class ExperimentRunner:
    def __init__(self, seed, out_dir):
        self.seed, self.out = seed, Path(out_dir); self.out.mkdir(parents=True, exist_ok=True)
        self.scene = SceneState.create(seed); self.renderer = Renderer(); self.sensor = RGBLocalSensor()
    def run(self, frames=3):
        observations, events = [], []
        for frame in range(frames):
            image = self.out / f"frame-{frame:04d}.ppm"
            self.renderer.render(self.scene, image)
            obs = self.sensor.observe(self.scene, image, {"width": self.scene.WIDTH*4, "height": self.scene.HEIGHT*4}, image_label=image.name)
            observations.append(obs.to_dict())
            action = {"type": "wait"}
            event = self.scene.step(action); events.append(event)
        manifest = {"run_id": f"patio-{self.seed}", "contract": "patio-vision/0.1", "world_version": "patio-lab-0", "seed": self.seed,
                    "frames": frames, "python": sys.version, "platform": platform.platform(), "truth_hash_final": self.scene.truth_hash()}
        (self.out/"manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n")
        (self.out/"observations.jsonl").write_text("\n".join(observation_json(type('O', (), {'to_dict': lambda self, x=x: x})()) for x in observations)+"\n")
        (self.out/"events.jsonl").write_text("\n".join(json.dumps(e, sort_keys=True) for e in events)+"\n")
        summary = evaluate_run(self.scene, observations, events); write_summary(self.out, summary); return manifest, summary
