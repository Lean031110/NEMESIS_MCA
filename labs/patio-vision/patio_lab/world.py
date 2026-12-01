"""Hidden deterministic Patio-Lab world with versioned scenario generation."""
from dataclasses import dataclass, asdict, field
import hashlib, json, random

@dataclass(frozen=True)
class ObjectState:
    object_id: str; kind: str; x: float; y: float; color: str; width: int; height: int; movable: bool; opaque: bool; alpha: int = 255
    @property
    def shape(self): return {"ball":"circle", "box":"rectangle", "cup":"trapezoid", "key":"key", "plant":"irregular"}[self.kind]

@dataclass
class SceneState:
    seed: int; episode_id: str; tick: int; agent_x: int; agent_y: int; orientation: str; objects: list
    scenario: dict = field(default_factory=dict)
    WIDTH, HEIGHT, ROOM_W, OPENING_Y = 24, 12, 12, 5
    ORIENTATIONS = {"N":(0,-1), "E":(1,0), "S":(0,1), "W":(-1,0)}
    COLORS = ["red", "blue", "yellow", "green"]
    COMPOSITIONS = {0:"dispersed", 1:"grouped", 2:"congested", 3:"overlap", 4:"occluders", 5:"mixed"}

    @classmethod
    def create(cls, seed=7, episode_id="episode-001", scenario=None):
        rng=random.Random(seed); cfg={"version":"patio-scenario/0.2","variant":0,"composition":5,"size_variant":0,"position_variant":0,"color_variant":0,"agent_variant":0,"occluder_variant":0,"difficulty":0}
        cfg.update(dict(scenario or {}));
        if cfg.get("version") not in ("patio-scenario/0.1","patio-scenario/0.2"): raise ValueError("unsupported scenario version")
        variant=int(cfg.get("variant",0))%4; composition=cls._composition_index(cfg.get("composition",5)); size=int(cfg.get("size_variant",0))%3; position=int(cfg.get("position_variant",0))%4; color_variant=int(cfg.get("color_variant",0))%4; agent_variant=int(cfg.get("agent_variant",variant))%4; occluder_variant=int(cfg.get("occluder_variant",0))%2; difficulty=max(0,min(2,int(cfg.get("difficulty",0))))
        if composition==3 and "allowed_overlaps" not in cfg: cfg["allowed_overlaps"]=[["ball_0","box_1"]]
        colors=random.Random(seed+10007*color_variant)
        def color(): return cls.COLORS[colors.randrange(len(cls.COLORS))]
        specs=cls._composition_specs(composition)
        dx,dy=((0,0),(1,0),(0,1),(-1,0))[position]
        objects=[]
        for i,(kind,x,y,w,h,movable,opaque,alpha) in enumerate(specs):
            if kind=="ball": w=h=max(1,w+size%2)
            if kind=="key": w=max(1 if composition == 2 else 2,w+(size%2 if composition != 2 else 0))
            if kind=="box" and size==2 and composition != 4: w+=1
            if kind=="plant" and size==2: w+=1
            if composition != 3:
                candidate_x,candidate_y=x+dx,y+dy
                candidate_cells=[(xx,yy) for xx in range(candidate_x,candidate_x+w) for yy in range(candidate_y,candidate_y+h)]
                if all(0<=xx<cls.WIDTH and 0<=yy<cls.HEIGHT and xx not in (0,cls.WIDTH-1) and yy not in (0,cls.HEIGHT-1) and not (xx==cls.ROOM_W and yy not in (cls.OPENING_Y,cls.OPENING_Y+1)) for xx,yy in candidate_cells):
                    x,y=candidate_x,candidate_y
            if occluder_variant and kind in ("box","plant"): opaque=True
            objects.append(ObjectState(f"{kind}_{i}",kind,x,y,color(),w,h,movable,opaque,alpha))
        def add_free(object_id,kind,width,height,color_value):
            for y in range(1, cls.HEIGHT-height):
                for x in range(1, cls.WIDTH-width):
                    candidate=ObjectState(object_id,kind,x,y,color_value,width,height,True,False)
                    if any(x0 in (0,cls.WIDTH-1) or y0 in (0,cls.HEIGHT-1) or (x0==cls.ROOM_W and y0 not in (cls.OPENING_Y,cls.OPENING_Y+1)) for x0 in range(x,x+width) for y0 in range(y,y+height)):
                        continue
                    if not any(cls._overlap(candidate,old) for old in objects):
                        objects.append(candidate); return
            raise ValueError("no free cell for difficulty distractor")
        if difficulty>=1: add_free("distractor_ball","ball",1,1,"yellow")
        if difficulty>=2: add_free("distractor_key","key",2,1,"green")
        starts=[(3,3),(4,8),(19,8),(18,3)]
        ax,ay=starts[agent_variant]; scene=cls(seed,episode_id,0,ax,ay,("E","N","W","S")[variant],objects,cfg); scene.validate_layout(); return scene

    @classmethod
    def _composition_index(cls, value):
        if isinstance(value,str):
            names={v:k for k,v in cls.COMPOSITIONS.items()};
            if value not in names: raise ValueError("unknown composition")
            return names[value]
        return int(value)%6

    @classmethod
    def _composition_specs(cls, composition):
        # kind, x, y, width, height, movable, opaque, alpha
        layouts={
            0:[("ball",4,2,1,1,True,False,255),("box",14,2,2,2,True,True,255),("cup",18,8,2,2,False,False,150),("key",19,3,3,1,True,False,255),("plant",8,8,3,3,False,True,255),("ball",16,9,1,1,True,False,255)],
            1:[("ball",4,2,1,1,True,False,255),("box",6,2,2,2,True,True,255),("cup",9,2,2,2,False,False,150),("key",4,6,2,1,True,False,255),("plant",7,6,3,3,False,True,255),("ball",10,9,1,1,True,False,255)],
            2:[("ball",2,2,1,1,True,False,255),("box",4,2,2,2,True,True,255),("cup",7,2,2,2,False,False,150),("key",10,2,1,1,True,False,255),("plant",3,6,3,3,False,True,255),("ball",8,7,1,1,True,False,255)],
            3:[("ball",5,3,2,2,True,False,255),("box",5,3,2,2,True,True,255),("cup",8,3,2,2,False,False,150),("key",5,7,3,1,True,False,255),("plant",8,7,3,3,False,True,255)],
            4:[("box",4,3,1,1,True,True,255),("ball",5,3,1,1,True,False,255),("plant",7,3,3,3,False,True,255),("cup",16,7,2,2,False,False,150),("key",19,8,3,1,True,False,255)],
            5:[("ball",5,3,2,2,True,False,255),("box",14,5,2,2,True,True,255),("cup",18,7,2,2,False,False,150),("key",19,3,3,1,True,False,255),("plant",8,8,3,3,False,True,255),("ball",15,8,1,1,True,False,255)]}
        return layouts[composition]

    def validate_layout(self):
        if not self.in_bounds(self.agent_x,self.agent_y) or self.is_wall(self.agent_x,self.agent_y): raise ValueError("agent outside walkable layout")
        allowed=set(tuple(sorted(pair)) for pair in self.scenario.get("allowed_overlaps", []))
        for obj in self.objects:
            if obj.width<=0 or obj.height<=0 or obj.x<0 or obj.y<0 or obj.x+obj.width>self.WIDTH or obj.y+obj.height>self.HEIGHT: raise ValueError("object outside world")
            for x in range(int(obj.x),int(obj.x+obj.width)):
                for y in range(int(obj.y),int(obj.y+obj.height)):
                    if self.is_wall(x,y): raise ValueError("object overlaps wall")
        collisions=[]
        for i,a in enumerate(self.objects):
            for b in self.objects[i+1:]:
                if self._overlap(a,b): collisions.append((a.object_id,b.object_id))
        unexpected=[pair for pair in collisions if tuple(sorted(pair)) not in allowed]
        if unexpected: raise ValueError(f"accidental object collision: {unexpected}")
        return True

    @staticmethod
    def _overlap(a,b): return a.x < b.x+b.width and b.x < a.x+a.width and a.y < b.y+b.height and b.y < a.y+a.height
    def collisions(self): return [(a.object_id,b.object_id) for i,a in enumerate(self.objects) for b in self.objects[i+1:] if self._overlap(a,b)]
    def _digest(self, value): return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    def _object_geometry_records(self):
        return sorted((o.kind,o.shape,o.x,o.y,o.width,o.height) for o in self.objects)
    def object_geometry_hash(self): return self._digest(self._object_geometry_records())
    def world_geometry_hash(self): return self._digest({"dimensions":[self.WIDTH,self.HEIGHT],"room_width":self.ROOM_W,"opening_y":self.OPENING_Y,"objects":self._object_geometry_records()})
    def agent_pose_hash(self): return self._digest({"agent":[self.agent_x,self.agent_y],"orientation":self.orientation})
    def scenario_config_hash(self): return self._digest(self.scenario)
    def layer_order(self):
        return [o.object_id for o in sorted(self.objects,key=lambda o:(-((o.x-self.agent_x)**2+(o.y-self.agent_y)**2),o.object_id))]
    def object_layer_order_hash(self): return self._digest(self.layer_order())
    def layout_hash(self): return self.object_geometry_hash()
    def appearance_hash(self):
        data=sorted((o.kind,o.x,o.y,o.width,o.height,o.color,o.alpha,o.opaque) for o in self.objects)
        return self._digest(data)
    def clone_public(self): return {"tick":self.tick,"orientation":self.orientation}
    def in_bounds(self,x,y): return 0<=x<self.WIDTH and 0<=y<self.HEIGHT
    def is_wall(self,x,y): return (not self.in_bounds(x,y) or x in (0,self.WIDTH-1) or y in (0,self.HEIGHT-1) or (x==self.ROOM_W and y not in (self.OPENING_Y,self.OPENING_Y+1)))
    def object_at(self,x,y,exclude=None):
        for obj in reversed(self.objects):
            if obj is exclude or (exclude is not None and obj.object_id==exclude.object_id): continue
            if obj.x<=x<obj.x+obj.width and obj.y<=y<obj.y+obj.height: return obj
        return None
    def _walkable(self,x,y): return self.in_bounds(x,y) and not self.is_wall(x,y) and not any(o.opaque and o.x<=x<o.x+o.width and o.y<=y<o.y+o.height for o in self.objects)
    def step(self,action):
        kind=action.get("type","wait"); accepted,reason=True,"ok"
        if kind=="move":
            dx,dy=int(action.get("dx",0)),int(action.get("dy",0))
            if abs(dx)+abs(dy)!=1: accepted,reason=False,"move_must_be_cardinal"
            else:
                nx,ny=self.agent_x+dx,self.agent_y+dy; accepted=self._walkable(nx,ny)
                if accepted: self.agent_x,self.agent_y=nx,ny
                else: reason="blocked"
        elif kind=="look":
            orientation=action.get("orientation"); accepted=orientation in self.ORIENTATIONS
            if accepted: self.orientation=orientation
            else: reason="invalid_orientation"
        elif kind!="wait": accepted,reason=False,"unsupported_action"
        self.tick+=1; return {"tick":self.tick,"action":action,"accepted":accepted,"reason":reason}
    def truth(self): return {"seed":self.seed,"episode_id":self.episode_id,"tick":self.tick,"agent":[self.agent_x,self.agent_y],"orientation":self.orientation,"scenario":self.scenario,"objects":[asdict(o) for o in self.objects]}
    def truth_hash(self): return hashlib.sha256(json.dumps(self.truth(),sort_keys=True,separators=(",",":")).encode()).hexdigest()
