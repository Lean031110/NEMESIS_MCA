"""Observation boundary: only local raster metadata leaves the world."""
from dataclasses import dataclass, asdict
import hashlib, json

@dataclass(frozen=True)
class Observation:
    contract: str
    tick: int
    seed: int
    camera: dict
    image_path: str
    image_sha256: str
    provenance: dict

    def to_dict(self): return asdict(self)

class RGBLocalSensor:
    contract = "patio-vision/0.1"
    def __init__(self, radius=6): self.radius = radius
    def observe(self, scene, image_path, camera, image_label=None):
        with open(image_path, "rb") as image_file:
            data = image_file.read()
        image_hash = hashlib.sha256(data).hexdigest()
        safe_camera = {"width": camera["width"], "height": camera["height"], "orientation": scene.orientation}
        return Observation(self.contract, scene.tick, scene.seed, safe_camera, image_label or str(image_path), image_hash,
                           {"sensor": "rgb-local", "renderer": "pixel-v0"})

def observation_json(obs):
    return json.dumps(obs.to_dict(), sort_keys=True, separators=(",", ":"))
