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
    def create(cls, seed=7, episode_id="episode-001"):
        rng = random.Random(seed)
        def color(): return cls.COLORS[rng.randrange(len(cls.COLORS))]
        # Deliberate shared colours: colour is not a category label.
        objects = [
            ObjectState("ball_a", "ball", 5+rng.randrange(2), 3, color(), 1+rng.randrange(2), 1+rng.randrange(2), True, False),
            ObjectState("box_a", "box", 14, 4+rng.randrange(2), color(), 2, 2, True, True),
            ObjectState("cup_a", "cup", 18, 8, color(), 2, 2, False, False, 190),
            ObjectState("key_a", "key", 20, 3, color(), 3, 1, True, False),
            ObjectState("plant_a", "plant", 8, 8+rng.randrange(2), color(), 3, 3, False, True),
            ObjectState("ball_b", "ball", 16, 8, color(), 1, 1, True, False),
        ]
        return cls(seed, episode_id, 0, 3, 3, "E", objects)

    def clone_public(self):
        """Safe public timing/contract data; no seed, coordinates, IDs or truth."""
        return {"tick": self.tick, "orientation": self.orientation}

    def in_bounds(self, x, y): return 0 <= x < self.WIDTH and 0 <= y < self.HEIGHT

    def is_wall(self, x, y):
        return (not self.in_bounds(x,y) or x in (0,self.WIDTH-1) or y in (0,self.HEIGHT-1)
                or (x == self.ROOM_W and y not in (self.OPENING_Y, self.OPENING_Y+1)))

    def object_at(self, x, y):
        for obj in reversed(self.objects):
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
