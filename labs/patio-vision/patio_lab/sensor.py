"""Versioned sensory boundary: validated RGB bytes and non-privileged metadata only."""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib, json, math, re

@dataclass(frozen=True)
class Observation:
    contract: str; world_id: str; episode_id: str; tick: int; camera: dict
    image_ref: str; image_sha256: str; events: list; provenance: dict
    def to_dict(self): return asdict(self)

class RGBLocalSensor:
    contract="patio-vision/0.2"
    def __init__(self, camera, out_dir): self.camera,self.out_dir=camera,Path(out_dir).resolve(); self.out_dir.mkdir(parents=True,exist_ok=True)
    @staticmethod
    def _line_cells(x0,y0,x1,y1):
        cells=[]; dx=abs(x1-x0); dy=abs(y1-y0); sx=1 if x0<x1 else -1; sy=1 if y0<y1 else -1; err=dx-dy
        while True:
            cells.append((x0,y0))
            if x0==x1 and y0==y1: break
            e2=2*err
            if e2>-dy: err-=dy; x0+=sx
            if e2<dx: err+=dx; y0+=sy
        return cells
    def visible_cells(self, scene, obj):
        result=[]
        for yy in range(int(obj.y),int(obj.y+obj.height)):
            for xx in range(int(obj.x),int(obj.x+obj.width)):
                if not self.camera.visible_cell(scene,xx,yy): continue
                blocked=False
                for cx,cy in self._line_cells(scene.agent_x,scene.agent_y,xx,yy)[1:-1]:
                    if scene.is_wall(cx,cy): blocked=True; break
                    blocker=scene.object_at(cx,cy,exclude=obj)
                    if blocker is not None and blocker.opaque: blocked=True; break
                if not blocked: result.append((xx,yy))
        return result
    def visibility(self, scene, obj):
        visible=len(self.visible_cells(scene,obj)); total=max(1,obj.width*obj.height)
        in_view=any(self.camera.visible_cell(scene,x,y) for x in range(int(obj.x),int(obj.x+obj.width)) for y in range(int(obj.y),int(obj.y+obj.height)))
        if not in_view: return "out-of-range"
        if visible==0: return "occluded"
        return "visible" if visible>=total else "partially-occluded"
    def observe(self, scene, image_path, events=None):
        image_path=Path(image_path).resolve()
        if image_path.parent != self.out_dir: raise ValueError("image outside sensor directory")
        data=image_path.read_bytes(); ref=image_path.name
        obs=Observation(self.contract,"patio-lab-0",scene.episode_id,scene.tick,
            {"width":self.camera.width,"height":self.camera.height,"orientation":scene.orientation,"radius":self.camera.radius,"fov":self.camera.fov},
            ref,hashlib.sha256(data).hexdigest(),events or [],{"sensor":"rgb-local","renderer":"pixel-v1","encoding":"ppm-p6-rgb"})
        validate_observation(obs.to_dict()); return obs
    def read_pixels(self, observation, validate_hash=True):
        payload=observation.to_dict() if hasattr(observation,"to_dict") else observation
        validate_observation(payload)
        ref=payload["image_ref"]
        candidate=Path(ref)
        if candidate.is_absolute() or ".." in candidate.parts or candidate.name != ref or ref in ("", "."):
            raise ValueError("unsafe image reference")
        path=(self.out_dir/candidate).resolve()
        if path.parent != self.out_dir: raise ValueError("image outside sensor directory")
        data=path.read_bytes()
        if validate_hash and hashlib.sha256(data).hexdigest() != payload["image_sha256"]: raise ValueError("image hash mismatch")
        return data

def validate_observation(payload):
    required={"contract","world_id","episode_id","tick","camera","image_ref","image_sha256","events","provenance"}
    if set(payload)!=required: raise ValueError("observation schema fields mismatch")
    if payload["contract"]!="patio-vision/0.2": raise ValueError("unsupported contract")
    if not isinstance(payload["tick"],int) or payload["tick"]<0: raise ValueError("invalid tick")
    encoded=json.dumps(payload,sort_keys=True)
    for forbidden in ("seed","truth_hash","object_id","objects","bbox_global","ground_truth","class","label","global_x","global_y"):
        if forbidden in encoded: raise ValueError("privileged field")
    if not isinstance(payload["image_sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",payload["image_sha256"]): raise ValueError("invalid image hash")
    if not isinstance(payload["image_ref"],str) or Path(payload["image_ref"]).is_absolute() or ".." in Path(payload["image_ref"]).parts or Path(payload["image_ref"]).name!=payload["image_ref"]: raise ValueError("invalid image reference")
    camera=payload["camera"]
    if not isinstance(camera,dict) or not isinstance(payload["events"],list) or not isinstance(payload["provenance"],dict): raise ValueError("invalid observation types")
    for key in ("width","height","radius","fov"):
        if key not in camera: raise ValueError("incomplete camera metadata")
    if camera["width"]<=0 or camera["height"]<=0 or camera["radius"]<=0 or not (0<camera["fov"]<=360): raise ValueError("invalid camera metadata")
    if camera.get("orientation") not in ("N","S","E","W"): raise ValueError("invalid orientation")
    return True

def observation_json(obs): return json.dumps(obs.to_dict(),sort_keys=True,separators=(",",":"))
