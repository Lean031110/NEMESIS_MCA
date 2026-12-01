"""Minimal dependency-free pixel renderer."""
from pathlib import Path

PALETTE = {"floor": (180, 160, 120), "wall": (55, 45, 50), "red": (210, 60, 60), "blue": (60, 90, 210), "yellow": (220, 190, 55), "green": (55, 155, 75), "agent": (245, 245, 245), "occluder": (35, 35, 35)}

class Renderer:
    def __init__(self, scale=4): self.scale = scale
    def _cell(self, scene, x, y):
        if x <= 0 or y <= 0 or x >= scene.WIDTH-1 or y >= scene.HEIGHT-1 or (x == scene.ROOM_W and y not in (scene.OPENING_Y, scene.OPENING_Y+1)):
            return PALETTE["wall"]
        return PALETTE["floor"]
    def render(self, scene, path):
        path = Path(path); w, h = scene.WIDTH*self.scale, scene.HEIGHT*self.scale
        pixels = [[self._cell(scene, x//self.scale, y//self.scale) for x in range(w)] for y in range(h)]
        for obj in scene.objects:
            color = PALETTE[obj.color]
            for yy in range(max(0,obj.y*self.scale), min(h,(obj.y+obj.size)*self.scale)):
                for xx in range(max(0,obj.x*self.scale), min(w,(obj.x+obj.size)*self.scale)):
                    pixels[yy][xx] = color
        ax, ay = scene.agent_x*self.scale, scene.agent_y*self.scale
        for yy in range(ay, min(h, ay+self.scale)):
            for xx in range(ax, min(w, ax+self.scale)):
                pixels[yy][xx] = PALETTE["agent"]
        with path.open("wb") as f:
            f.write(f"P6\n{w} {h}\n255\n".encode())
            for row in pixels: f.write(bytes(c for rgb in row for c in rgb))
        return {"width": w, "height": h, "format": "ppm-p6"}
