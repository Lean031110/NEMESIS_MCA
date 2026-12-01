"""Deterministic hidden world for Patio-Lab 0."""
from dataclasses import dataclass, asdict
import hashlib
import json
import random

@dataclass(frozen=True)
class ObjectState:
    object_id: str
    kind: str
    x: int
    y: int
    color: str
    size: int
    movable: bool
    opaque: bool

@dataclass
class SceneState:
    seed: int
    tick: int
    agent_x: int
    agent_y: int
    orientation: str
    objects: list

    WIDTH = 24
    HEIGHT = 12
    ROOM_W = 12
    OPENING_Y = 5

    @classmethod
    def create(cls, seed: int = 7):
        rng = random.Random(seed)
        colors = ["red", "blue", "yellow", "green"]
        objects = [
            ObjectState("ball_a", "ball", 5, 3, colors[rng.randrange(4)], 1, True, True),
            ObjectState("box_a", "box", 14, 5, colors[rng.randrange(4)], 2, True, True),
            ObjectState("cup_a", "cup", 18, 8, colors[rng.randrange(4)], 1, False, True),
            ObjectState("key_a", "key", 20, 3, colors[rng.randrange(4)], 1, True, False),
            ObjectState("plant_a", "plant", 8, 9, colors[rng.randrange(4)], 2, False, True),
        ]
        return cls(seed, 0, 3, 3, "E", objects)

    def clone_public(self):
        """Only safe scalar state for replay; object truth stays evaluator-only."""
        return {"tick": self.tick, "agent": [self.agent_x, self.agent_y], "orientation": self.orientation}

    def _walkable(self, x, y):
        if not (0 <= x < self.WIDTH and 0 <= y < self.HEIGHT):
            return False
        if x in (0, self.WIDTH - 1) or y in (0, self.HEIGHT - 1):
            return False
        if x == self.ROOM_W and y not in (self.OPENING_Y, self.OPENING_Y + 1):
            return False
        return not any(o.opaque and o.x == x and o.y == y and o.size > 1 for o in self.objects)

    def step(self, action):
        kind = action.get("type", "wait")
        accepted = True
        reason = "ok"
        if kind == "move":
            dx, dy = action.get("dx", 0), action.get("dy", 0)
            nx, ny = self.agent_x + int(dx), self.agent_y + int(dy)
            accepted = self._walkable(nx, ny)
            if accepted:
                self.agent_x, self.agent_y = nx, ny
            else:
                reason = "blocked"
        elif kind == "look":
            orientation = action.get("orientation", self.orientation)
            accepted = orientation in {"N", "E", "S", "W"}
            if accepted:
                self.orientation = orientation
            else:
                reason = "invalid_orientation"
        elif kind != "wait":
            accepted, reason = False, "unsupported_action"
        self.tick += 1
        return {"tick": self.tick, "action": action, "accepted": accepted, "reason": reason}

    def truth(self):
        return {"seed": self.seed, "tick": self.tick, "agent": [self.agent_x, self.agent_y],
                "orientation": self.orientation, "objects": [asdict(o) for o in self.objects]}

    def truth_hash(self):
        payload = json.dumps(self.truth(), sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(payload).hexdigest()
