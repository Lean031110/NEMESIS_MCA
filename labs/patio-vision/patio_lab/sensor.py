"""Versioned sensory boundary: pixels and non-privileged metadata only."""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib, json, math

@dataclass(frozen=True)
class Observation:
    contract: str
    world_id: str
    episode_id: str
    tick: int
    camera: dict
    image_ref: str
    image_sha256: str
    events: list
    provenance: dict
    def to_dict(self): return asdict(self)

class RGBLocalSensor:
    contract="patio-vision/0.2"
    def __init__(self, camera, out_dir): self.camera,self.out_dir=camera,Path(out_dir)
    def _line_cells(self,x0,y0,x1,y1):
        cells=[]; dx=abs(x1-x0); dy=abs(y1-y0); sx=1 if x0<x1 else -1; sy=1 if y0<y1 else -1; err=dx-dy
        while True:
            cells.append((x0,y0))
            if x0==x1 and y0==y1: break
            e2=2*err
            if e2>-dy: err-=dy; x0+=sx
            if e2<dx: err+=dx; y0+=sy
        return cells
    def visibility(self, scene, obj):
        states=[]; total=max(1,obj.width*obj.height)
        for yy in range(int(obj.y),int(obj.y+obj.height)):
            for xx in range(int(obj.x),int(obj.x+obj.width)):
                if not self.camera.visible_cell(scene,xx,yy): continue
                blocked=False
                for cx,cy in self._line_cells(scene.agent_x,scene.agent_y,xx,yy)[1:-1]:
                    if scene.is_wall(cx,cy) or (scene.object_at(cx,cy) and scene.object_at(cx,cy).opaque): blocked=True; break
                if not blocked: states.append((xx,yy))
        visible=len(states)
        if visible==0:
            return "out-of-range" if not any(self.camera.visible_cell(scene,x,y) for x in range(int(obj.x),int(obj.x+obj.width)) for y in range(int(obj.y),int(obj.y+obj.height))) else "occluded"
        return "visible" if visible>=total else "partially-occluded"
    def observe(self, scene, image_path, events=None):
        image_path=Path(image_path); data=image_path.read_bytes(); ref=image_path.name
        # No seed, global coordinates, IDs, labels, truth hash or evaluator fields.
        obs=Observation(self.contract,"patio-lab-0",scene.episode_id,scene.tick,
            {"width":self.camera.width,"height":self.camera.height,"orientation":scene.orientation,"radius":self.camera.radius,"fov":self.camera.fov},
            ref,hashlib.sha256(data).hexdigest(),events or [],{"sensor":"rgb-local","renderer":"pixel-v1","encoding":"rgb-p6"})
        validate_observation(obs.to_dict()); return obs
    def read_pixels(self, observation): return (self.out_dir / observation.image_ref).read_bytes()

def validate_observation(payload):
    required={"contract","world_id","episode_id","tick","camera","image_ref","image_sha256","events","provenance"}
    if set(payload)!=required: raise ValueError("observation schema fields mismatch")
    if payload["contract"]!="patio-vision/0.2": raise ValueError("unsupported contract")
    if not isinstance(payload["tick"],int) or "seed" in payload or "truth_hash" in json.dumps(payload): raise ValueError("privileged field")
    for forbidden in ("object_id","objects","bbox_global","ground_truth","class","label"):
        if forbidden in json.dumps(payload): raise ValueError("forbidden field")
    if len(payload["image_sha256"])!=64: raise ValueError("invalid image hash")
    return True

def observation_json(obs): return json.dumps(obs.to_dict(),sort_keys=True,separators=(",",":"))
