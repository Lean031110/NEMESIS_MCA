"""CPU-first renderer with entity masks and independent line-of-sight rasterisation."""
from pathlib import Path
import math, time
import hashlib, json

PALETTE = {"floor": (180,160,120), "wall": (55,45,50), "red": (210,60,60),
           "blue": (60,90,210), "yellow": (220,190,55), "green": (55,155,75),
           "agent": (245,245,245), "void": (12,12,18)}

class Camera:
    def __init__(self, width=96, height=64, radius=6, fov=90, scale=4):
        self.width, self.height, self.radius, self.fov, self.scale = width, height, radius, fov, scale
    def visible_cell(self, scene, x, y):
        dx, dy = x-scene.agent_x, y-scene.agent_y
        distance = math.hypot(dx, dy)
        if distance > self.radius: return False
        if distance == 0: return True
        ox, oy = scene.ORIENTATIONS[scene.orientation]
        dot = (dx*ox + dy*oy) / distance
        return dot >= math.cos(math.radians(self.fov/2))
    def world_to_screen(self, scene, x, y):
        dx, dy = x-scene.agent_x, y-scene.agent_y
        if scene.orientation == "N": rx, ry = dx, -dy
        elif scene.orientation == "E": rx, ry = dy, dx
        elif scene.orientation == "S": rx, ry = -dx, dy
        else: rx, ry = -dy, -dx
        return int(self.width/2 + rx*self.scale), int(self.height/2 + ry*self.scale)
    def config_hash(self):
        value={"width":self.width,"height":self.height,"radius":self.radius,"fov":self.fov,"scale":self.scale}
        return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

class Renderer:
    def __init__(self, camera=None): self.camera = camera or Camera()

    @staticmethod
    def _line_cells(x0, y0, x1, y1):
        cells=[]; dx=abs(x1-x0); dy=abs(y1-y0); sx=1 if x0<x1 else -1; sy=1 if y0<y1 else -1; err=dx-dy
        while True:
            cells.append((x0,y0))
            if x0 == x1 and y0 == y1: break
            e2=2*err
            if e2 > -dy: err -= dy; x0 += sx
            if e2 < dx: err += dx; y0 += sy
        return cells

    def _cell_visible(self, scene, obj, x, y):
        if not self.camera.visible_cell(scene, x, y): return False
        for cx, cy in self._line_cells(scene.agent_x, scene.agent_y, x, y)[1:-1]:
            if scene.is_wall(cx, cy): return False
            blocker = scene.object_at(cx, cy, exclude=obj)
            if blocker is not None and blocker.opaque: return False
        return True

    def _background_cell_visible(self, scene, x, y):
        if not self.camera.visible_cell(scene,x,y): return False
        for cx,cy in self._line_cells(scene.agent_x,scene.agent_y,x,y)[1:-1]:
            if scene.is_wall(cx,cy): return False
            blocker=scene.object_at(cx,cy)
            if blocker is not None and blocker.opaque: return False
        return True

    def _shape_mask(self, obj):
        """Return one coherent entity mask in local raster coordinates."""
        w, h, s = obj.width*self.camera.scale, obj.height*self.camera.scale, self.camera.scale
        mask=[]
        for py in range(h):
            for px in range(w):
                u=(px+0.5)/max(1,w); v=(py+0.5)/max(1,h)
                if obj.shape == "circle":
                    keep=((u-.5)/(0.5))**2 + ((v-.5)/(0.5))**2 <= 1
                elif obj.shape == "trapezoid":
                    inset=0.18+0.20*v; keep=inset <= u <= 1-inset and v >= 0.08
                elif obj.shape == "key":
                    head=((u-.28)/.22)**2+((v-.30)/.25)**2 <= 1
                    shaft=.38 <= u <= .62 and .25 <= v <= .88
                    teeth=.52 <= v <= .94 and ((.52 <= u <= .70) or (.80 <= u <= .96))
                    keep=head or shaft or teeth
                elif obj.shape == "irregular":
                    keep=(0.12 < u < 0.88 and v > 0.10 and
                          not (u < .30 and v < .35) and not (u > .72 and v > .78))
                else:
                    keep=True
                if keep: mask.append((px, py))
        return mask

    def _blend(self, dst, src, alpha):
        if alpha >= 255: return src
        if alpha <= 0: return dst
        return tuple(round((src[i]*alpha + dst[i]*(255-alpha))/255) for i in range(3))

    def _base(self, scene, x, y): return PALETTE["wall"] if scene.is_wall(x,y) else PALETTE["floor"]

    def render(self, scene, path, instrument=False):
        started=time.perf_counter_ns(); path=Path(path); w,h=self.camera.width,self.camera.height
        pixels=[[PALETTE["void"] for _ in range(w)] for _ in range(h)]
        for y in range(scene.HEIGHT):
            for x in range(scene.WIDTH):
                if not self._background_cell_visible(scene,x,y): continue
                sx,sy=self.camera.world_to_screen(scene,x,y)
                for yy in range(sy,sy+self.camera.scale):
                    for xx in range(sx,sx+self.camera.scale):
                        if 0 <= xx < w and 0 <= yy < h: pixels[yy][xx]=self._base(scene,x,y)
        ordered=sorted(scene.objects, key=lambda o: (-((o.x-scene.agent_x)**2+(o.y-scene.agent_y)**2),o.object_id))
        records=[]
        pixel_layers=[[[] for _ in range(w)] for _ in range(h)] if instrument else None
        for obj in ordered:
            origin=self.camera.world_to_screen(scene,obj.x,obj.y)
            mask=set(self._shape_mask(obj))
            visible_cells={(x,y) for y in range(int(obj.y),int(obj.y+obj.height)) for x in range(int(obj.x),int(obj.x+obj.width)) if self._cell_visible(scene,obj,x,y)}
            original=[]; clipped=[]; fov_or_range=[]; wall_blocked=[]; opaque_blocked=[]; visible=[]
            for px,py in mask:
                cell=(int(obj.x)+px//self.camera.scale, int(obj.y)+py//self.camera.scale)
                xx,yy=origin[0]+px,origin[1]+py
                point=[xx,yy]; original.append(point)
                if not (0 <= xx < w and 0 <= yy < h): clipped.append(point); continue
                if not self.camera.visible_cell(scene,*cell): fov_or_range.append(point); continue
                path_cells=self._line_cells(scene.agent_x,scene.agent_y,*cell)[1:-1]
                if any(scene.is_wall(cx,cy) for cx,cy in path_cells): wall_blocked.append(point); continue
                if any((blocker:=scene.object_at(cx,cy,exclude=obj)) is not None and blocker.opaque for cx,cy in path_cells): opaque_blocked.append(point); continue
                if cell not in visible_cells: continue
                visible.append(point); pixels[yy][xx]=self._blend(pixels[yy][xx],PALETTE[obj.color],obj.alpha)
                if pixel_layers is not None: pixel_layers[yy][xx].append((obj.object_id,obj.alpha/255.0))
            if instrument:
                records.append({"object_id":obj.object_id,"category":obj.kind,"draw_order":len(records),"silhouette_pixels":original,"raster_pixels":[p for p in original if 0 <= p[0] < w and 0 <= p[1] < h],"clipped_pixels":clipped,"fov_or_range_pixels":fov_or_range,"wall_blocked_pixels":wall_blocked,"opaque_blocked_pixels":opaque_blocked,"geometrically_visible_pixels":visible,"visible_pixels":visible,"written_pixels":visible,"alpha":obj.alpha,"opaque":obj.opaque})
        ax,ay=self.camera.world_to_screen(scene,scene.agent_x,scene.agent_y)
        for yy in range(ay,ay+self.camera.scale):
            for xx in range(ax,ax+self.camera.scale):
                if 0 <= xx < w and 0 <= yy < h:
                    pixels[yy][xx]=PALETTE["agent"]
                    if pixel_layers is not None: pixel_layers[yy][xx].append(("__agent__",1.0))
        if instrument:
            for record in records:
                oid=record["object_id"]; weights={}; pixels_by_id={}
                for y in range(h):
                    for x in range(w):
                        layers=pixel_layers[y][x]
                        for index,(layer_id,alpha) in enumerate(layers):
                            if layer_id != oid: continue
                            later=1.0
                            for _,later_alpha in layers[index+1:]: later *= (1.0-later_alpha)
                            weight=alpha*later
                            if weight > 0:
                                weights[f"{x},{y}"]=weight; pixels_by_id.setdefault(round(weight,12),[]).append([x,y])
                record["final_contribution_pixels"]=[list(map(int,key.split(","))) for key in weights]
                record["contribution_weights"]={key:value for key,value in weights.items()}
                record["contribution_weight_sum"]=sum(weights.values())
        raster_finished=time.perf_counter_ns()
        with path.open("wb") as f:
            f.write(f"P6\n{w} {h}\n255\n".encode())
            f.write(bytes(c for row in pixels for rgb in row for c in rgb))
        write_finished=time.perf_counter_ns()
        result={"width":w,"height":h,"format":"ppm-p6-rgb","camera_radius":self.camera.radius,"fov":self.camera.fov,"render_raster_seconds":(raster_finished-started)/1e9,"render_write_seconds":(write_finished-raster_finished)/1e9}
        if instrument: result["instrumentation"]={"objects":records,"draw_order":[o.object_id for o in ordered]}
        return result
