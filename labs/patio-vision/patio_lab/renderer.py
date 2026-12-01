"""Dependency-free local camera and PPM renderer."""
from pathlib import Path
import math

PALETTE = {"floor":(180,160,120),"wall":(55,45,50),"red":(210,60,60),"blue":(60,90,210),"yellow":(220,190,55),"green":(55,155,75),"agent":(245,245,245),"void":(12,12,18)}

class Camera:
    def __init__(self, width=96, height=64, radius=6, fov=90, scale=4):
        self.width,self.height,self.radius,self.fov,self.scale=width,height,radius,fov,scale
    def visible_cell(self, scene, x, y):
        dx,dy=x-scene.agent_x,y-scene.agent_y
        distance=math.hypot(dx,dy)
        if distance > self.radius: return False
        if distance == 0: return True
        ox,oy=scene.ORIENTATIONS[scene.orientation]
        dot=(dx*ox+dy*oy)/distance
        return dot >= math.cos(math.radians(self.fov/2))
    def world_to_screen(self, scene, x, y):
        dx,dy=x-scene.agent_x,y-scene.agent_y
        if scene.orientation == "N": rx,ry=dx,-dy
        elif scene.orientation == "E": rx,ry=dy,dx
        elif scene.orientation == "S": rx,ry=-dx,dy
        else: rx,ry=-dy,-dx
        return (int(self.width/2 + rx*self.scale), int(self.height/2 + ry*self.scale))

class Renderer:
    def __init__(self, camera=None): self.camera=camera or Camera()
    def _base(self, scene, x, y): return PALETTE["wall"] if scene.is_wall(x,y) else PALETTE["floor"]
    def _shape_pixels(self, obj, px, py, scale):
        out=[]
        for y in range(obj.height*scale):
            for x in range(obj.width*scale):
                u=(x+0.5)/(obj.width*scale); v=(y+0.5)/(obj.height*scale)
                keep = ((u-.5)**2+(v-.5)**2 <= .25 if obj.shape=="circle" else
                        (0.15<u<0.85 and v>0.15 if obj.shape=="key" else
                         (u>0.2 and u<0.8 and v<0.75 if obj.shape=="irregular" else True)))
                if obj.shape=="trapezoid" and not (0.18+0.22*v<u<0.82-0.22*v): keep=False
                if obj.shape=="irregular" and ((x//scale+y//scale)%3==0): keep=False
                if keep: out.append((px+x,py+y))
        return out
    def render(self, scene, path):
        path=Path(path); w,h=self.camera.width,self.camera.height
        pixels=[[PALETTE["void"] for _ in range(w)] for _ in range(h)]
        for y in range(scene.HEIGHT):
            for x in range(scene.WIDTH):
                if self.camera.visible_cell(scene,x,y):
                    sx,sy=self.camera.world_to_screen(scene,x,y)
                    for yy in range(sy,sy+self.camera.scale):
                        for xx in range(sx,sx+self.camera.scale):
                            if 0<=xx<w and 0<=yy<h: pixels[yy][xx]=self._base(scene,x,y)
        for obj in scene.objects:
            for cellx in range(int(obj.x), int(obj.x+obj.width)):
                for celly in range(int(obj.y), int(obj.y+obj.height)):
                    if self.camera.visible_cell(scene,cellx,celly):
                        sx,sy=self.camera.world_to_screen(scene,cellx,celly)
                        for xx,yy in self._shape_pixels(obj,sx,sy,self.camera.scale):
                            if 0<=xx<w and 0<=yy<h: pixels[yy][xx]=PALETTE[obj.color]
        ax,ay=self.camera.world_to_screen(scene,scene.agent_x,scene.agent_y)
        for yy in range(ay,ay+self.camera.scale):
            for xx in range(ax,ax+self.camera.scale):
                if 0<=xx<w and 0<=yy<h: pixels[yy][xx]=PALETTE["agent"]
        with path.open("wb") as f:
            f.write(f"P6\n{w} {h}\n255\n".encode()); f.write(bytes(c for row in pixels for rgb in row for c in rgb))
        return {"width":w,"height":h,"format":"ppm-p6","camera_radius":self.camera.radius,"fov":self.camera.fov}
