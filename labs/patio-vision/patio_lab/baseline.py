"""Small explainable CPU baseline operating only on validated sensor bytes."""
from dataclasses import dataclass, asdict
import hashlib, math
from .sensor import validate_observation

@dataclass(frozen=True)
class Region:
    bbox: tuple; centroid: tuple; area_px: int; shape: dict; status: str; confidence: float; pixels: tuple = ()
    def to_dict(self): return asdict(self)

def read_ppm(data):
    if not isinstance(data,(bytes,bytearray)): raise TypeError("PPM input must be bytes")
    parts=bytes(data).split(b"\n",3)
    if len(parts)!=4 or parts[0]!=b"P6": raise ValueError("invalid PPM")
    try: w,h=map(int,parts[1].split()); maxv=int(parts[2])
    except Exception as exc: raise ValueError("invalid PPM header") from exc
    raw=parts[3]
    if w<=0 or h<=0 or maxv!=255 or len(raw)!=w*h*3: raise ValueError("invalid PPM payload")
    return w,h,raw

def connected_components(w,h,raw):
    bg={(180,160,120),(55,45,50),(12,12,18),(245,245,245)}; seen=set(); regions=[]
    def rgb(i): return tuple(raw[i:i+3])
    for y in range(h):
        for x in range(w):
            p=(x,y); i=(y*w+x)*3
            if p in seen or rgb(i) in bg: continue
            stack=[p]; seen.add(p); pixels=[]
            while stack:
                cx,cy=stack.pop(); pixels.append((cx,cy))
                for nx,ny in ((cx-1,cy),(cx+1,cy),(cx,cy-1),(cx,cy+1)):
                    if 0<=nx<w and 0<=ny<h and (nx,ny) not in seen:
                        ni=(ny*w+nx)*3
                        if rgb(ni) not in bg: seen.add((nx,ny)); stack.append((nx,ny))
            if len(pixels)<4: continue
            xs=[q[0] for q in pixels]; ys=[q[1] for q in pixels]; minx,maxx,miny,maxy=min(xs),max(xs),min(ys),max(ys)
            bw,bh=maxx-minx+1,maxy-miny+1; area=len(pixels); compact=4*math.pi*area/(max(1,2*(bw+bh))**2)
            conf=min(0.99,max(0.05,0.45+0.45*min(1,area/(bw*bh))))
            regions.append(Region((minx,miny,bw,bh),(sum(xs)/area,sum(ys)/area),area,{"aspect_ratio":bw/bh,"compactness":compact},"candidate",conf,tuple(pixels)))
    return regions

def connected_components_by_color(w,h,raw):
    """Candidate segmentation: exact-color connected components, still byte-only."""
    bg={(180,160,120),(55,45,50),(12,12,18),(245,245,245)}; seen=set(); regions=[]
    def rgb(i): return tuple(raw[i:i+3])
    for y in range(h):
        for x in range(w):
            p=(x,y); i=(y*w+x)*3; color=rgb(i)
            if p in seen or color in bg: continue
            stack=[p]; seen.add(p); pixels=[]
            while stack:
                cx,cy=stack.pop(); pixels.append((cx,cy))
                for nx,ny in ((cx-1,cy),(cx+1,cy),(cx,cy-1),(cx,cy+1)):
                    if 0<=nx<w and 0<=ny<h and (nx,ny) not in seen:
                        ni=(ny*w+nx)*3
                        if rgb(ni)==color: seen.add((nx,ny)); stack.append((nx,ny))
            if len(pixels)<4: continue
            xs=[q[0] for q in pixels]; ys=[q[1] for q in pixels]; minx,maxx,miny,maxy=min(xs),max(xs),min(ys),max(ys)
            bw,bh=maxx-minx+1,maxy-miny+1; area=len(pixels); compact=4*math.pi*area/(max(1,2*(bw+bh))**2)
            conf=min(0.99,max(0.05,0.45+0.45*min(1,area/(bw*bh))))
            regions.append(Region((minx,miny,bw,bh),(sum(xs)/area,sum(ys)/area),area,{"aspect_ratio":bw/bh,"compactness":compact},"candidate-color",conf,tuple(pixels)))
    return regions

class Baseline0:
    name="baseline-classical-0.2"
    def predict(self, observation, image_bytes):
        payload=observation.to_dict() if hasattr(observation,"to_dict") else observation
        validate_observation(payload)
        if not isinstance(image_bytes,(bytes,bytearray)): raise TypeError("baseline requires sensor bytes")
        digest=hashlib.sha256(bytes(image_bytes)).hexdigest()
        if digest != payload["image_sha256"]: raise ValueError("image hash mismatch")
        w,h,raw=read_ppm(bytes(image_bytes)); regions=connected_components(w,h,raw)
        return {"observation_ref":payload["image_ref"],"algorithm":self.name,"regions":[r.to_dict() for r in regions],"abstentions":[] if regions else ["unknown: no sufficiently large non-background region"],"image_sha256":digest}
    def motion(self, previous, current):
        a=previous["regions"]; b=current["regions"]; pairs=[]
        for r in a:
            if not b: break
            best=min(b,key=lambda q:(q["centroid"][0]-r["centroid"][0])**2+(q["centroid"][1]-r["centroid"][1])**2)
            pairs.append({"from":r["centroid"],"to":best["centroid"]})
        return {"matches":pairs,"status":"candidate-motion" if pairs else "unknown"}

class Baseline0Candidate(Baseline0):
    name="baseline-classical-0.2-color-components"
    def predict(self, observation, image_bytes):
        payload=observation.to_dict() if hasattr(observation,"to_dict") else observation
        validate_observation(payload)
        if not isinstance(image_bytes,(bytes,bytearray)): raise TypeError("baseline requires sensor bytes")
        digest=hashlib.sha256(bytes(image_bytes)).hexdigest()
        if digest != payload["image_sha256"]: raise ValueError("image hash mismatch")
        w,h,raw=read_ppm(bytes(image_bytes)); regions=connected_components_by_color(w,h,raw)
        return {"observation_ref":payload["image_ref"],"algorithm":self.name,"regions":[r.to_dict() for r in regions],"abstentions":[] if regions else ["unknown: no sufficiently large color region"],"image_sha256":digest}
