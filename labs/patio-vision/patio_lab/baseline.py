"""Small explainable CPU baseline: colour regions, connected components and geometry."""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib, math

@dataclass(frozen=True)
class Region:
    bbox: tuple; centroid: tuple; area_px: int; shape: dict; status: str; confidence: float
    def to_dict(self): return asdict(self)

def read_ppm(path):
    data=Path(path).read_bytes(); parts=data.split(b"\n",3)
    if len(parts)!=4 or parts[0]!=b"P6": raise ValueError("invalid PPM")
    w,h=map(int,parts[1].split()); maxv=int(parts[2]); raw=parts[3]
    if maxv!=255 or len(raw)!=w*h*3: raise ValueError("invalid PPM payload")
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
            conf=min(0.99, max(0.05, 0.45+0.45*min(1,area/(bw*bh))))
            regions.append(Region((minx,miny,bw,bh),(sum(xs)/area,sum(ys)/area),area,{"aspect_ratio":bw/bh,"compactness":compact},"candidate",conf))
    return regions

class Baseline0:
    name="baseline-classical-0.1"
    def predict(self, observation, image_bytes_or_path):
        path=Path(image_bytes_or_path); w,h,raw=read_ppm(path)
        regions=connected_components(w,h,raw)
        return {"observation_ref":observation.image_ref,"algorithm":self.name,"regions":[r.to_dict() for r in regions],"abstentions":[] if regions else ["unknown: no sufficiently large non-background region"],"image_sha256":hashlib.sha256(raw).hexdigest()}
    def motion(self, previous, current):
        a=previous["regions"]; b=current["regions"]; pairs=[]
        for r in a:
            if not b: break
            best=min(b,key=lambda q:(q["centroid"][0]-r["centroid"][0])**2+(q["centroid"][1]-r["centroid"][1])**2)
            pairs.append({"from":r["centroid"],"to":best["centroid"]})
        return {"matches":pairs,"status":"candidate-motion" if pairs else "unknown"}
