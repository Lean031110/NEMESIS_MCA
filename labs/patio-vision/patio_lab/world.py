"""Hidden deterministic Patio-Lab world. Ground truth never crosses the sensor boundary."""
from dataclasses import dataclass, asdict
import hashlib, json, random

@dataclass(frozen=True)
class ObjectState:
    object_id: str
    kind: str
    x: float
    y: float
    color: str
    width: int
    height: int
    movable: bool
    opaque: bool
    alpha: int = 255

    @property
    def shape(self):
        return {"ball":"circle", "box":"rectangle", "cup":"trapezoid", "key":"key", "plant":"irregular"}[self.kind]

@dataclass
class SceneState:
    seed: int
    episode_id: str
    tick: int
    agent_x: int
    agent_y: int
    orientation: str
    objects: list

    WIDTH, HEIGHT, ROOM_W, OPENING_Y = 24, 12, 12, 5
    ORIENTATIONS = {"N": (0,-1), "E": (1,0), "S": (0,1), "W": (-1,0)}
    COLORS = ["red", "blue", "yellow", "green"]

    @classmethod
    def create(cls, seed=7, episode_id="episode-001", scenario=None):
        rng = random.Random(seed)
        scenario = dict(scenario or {})
        variant = int(scenario.get("variant", 0)) % 4
        def color(): return cls.COLORS[rng.randrange(len(cls.COLORS))]
        # Deliberate shared colours: colour is not a category label.
        starts=[(3,3),(4,8),(19,8),(18,3)]
        ax,ay=starts[variant]
        objects = [
            ObjectState("ball_a", "ball", 5+variant%3, 3+variant%2, color(), 1+rng.randrange(2), 1+rng.randrange(2), True, False),
            ObjectState("box_a", "box", 14-variant%2, 4+variant%3, color(), 2+(variant%2), 2, True, True),
            ObjectState("cup_a", "cup", 18-variant%3, 8-variant%2, color(), 2, 2, False, False, 150+variant*30),
            ObjectState("key_a", "key", 20-variant, 3+variant%3, color(), 3, 1, True, False),
            ObjectState("plant_a", "plant", 8+min(variant,1), 8-variant%2, color(), 3, 3, False, True),
            ObjectState("ball_b", "ball", 16-variant, 8, color(), 1, 1, True, False),
        ]
        scene=cls(seed, episode_id, 0, ax, ay, ("E","N","W","S")[variant], objects)
        scene.validate_layout(); return scene

    def validate_layout(self):
        if not self.in_bounds(self.agent_x,self.agent_y) or self.is_wall(self.agent_x,self.agent_y): raise ValueError("agent outside walkable layout")
        for obj in self.objects:
            if obj.width<=0 or obj.height<=0 or obj.x<0 or obj.y<0 or obj.x+obj.width>self.WIDTH or obj.y+obj.height>self.HEIGHT: raise ValueError("object outside world")
            for x in range(int(obj.x),int(obj.x+obj.width)):
                for y in range(int(obj.y),int(obj.y+obj.height)):
                    if self.is_wall(x,y): raise ValueError("object overlaps wall")
        return True

    def clone_public(self):
        """Safe public timing/contract data; no seed, coordinates, IDs or truth."""
        return {"tick": self.tick, "orientation": self.orientation}

    def in_bounds(self, x, y): return 0 <= x < self.WIDTH and 0 <= y < self.HEIGHT

    def is_wall(self, x, y):
        return (not self.in_bounds(x,y) or x in (0,self.WIDTH-1) or y in (0,self.HEIGHT-1)
                or (x == self.ROOM_W and y not in (self.OPENING_Y, self.OPENING_Y+1)))

    def object_at(self, x, y, exclude=None):
        for obj in reversed(self.objects):
            if obj is exclude or (exclude is not None and obj.object_id == exclude.object_id): continue
            if obj.x <= x < obj.x+obj.width and obj.y <= y < obj.y+obj.height:
                return obj
        return None

    def _walkable(self, x, y):
        return self.in_bounds(x,y) and not self.is_wall(x,y) and not any(
            o.opaque and o.x <= x < o.x+o.width and o.y <= y < o.y+o.height for o in self.objects)

    def step(self, action):
        kind = action.get("type", "wait"); accepted, reason = True, "ok"
        if kind == "move":
            dx, dy = int(action.get("dx",0)), int(action.get("dy",0))
            if abs(dx)+abs(dy) != 1: accepted, reason = False, "move_must_be_cardinal"
            else:
                nx, ny = self.agent_x+dx, self.agent_y+dy
                accepted = self._walkable(nx,ny)
                if accepted: self.agent_x, self.agent_y = nx, ny
                else: reason = "blocked"
        elif kind == "look":
            orientation = action.get("orientation")
            accepted = orientation in self.ORIENTATIONS
            if accepted: self.orientation = orientation
            else: reason = "invalid_orientation"
        elif kind == "wait": pass
        else: accepted, reason = False, "unsupported_action"
        self.tick += 1
        return {"tick": self.tick, "action": action, "accepted": accepted, "reason": reason}

    def truth(self):
        return {"seed": self.seed, "episode_id": self.episode_id, "tick": self.tick,
                "agent": [self.agent_x,self.agent_y], "orientation": self.orientation,
                "objects": [asdict(o) for o in self.objects]}

    def truth_hash(self):
        return hashlib.sha256(json.dumps(self.truth(),sort_keys=True,separators=(",",":")).encode()).hexdigest()
