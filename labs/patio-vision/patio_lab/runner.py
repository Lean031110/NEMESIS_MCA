from pathlib import Path
import hashlib, json, platform, statistics, sys, time
try:
    import resource
except ImportError:
    resource=None
from .world import SceneState
from .renderer import Renderer, Camera
from .sensor import RGBLocalSensor, observation_json
from .baseline import Baseline0
from .evaluator import evaluate_predictions, evaluate_run, write_summary

class ExperimentRunner:
    def __init__(self, seed=7, out_dir="runs/patio", episode_id="episode-001", camera=None, scenario=None):
        self.seed,self.out=seed,Path(out_dir); self.out.mkdir(parents=True,exist_ok=True)
        self.sensor_dir=self.out/"sensor"; self.private_dir=self.out/"private"; self.sensor_dir.mkdir(exist_ok=True); self.private_dir.mkdir(exist_ok=True)
        self.scenario=dict(scenario or {"version":"patio-scenario/0.1","variant":0}); self.scene=SceneState.create(seed,episode_id,self.scenario); self.camera=camera or Camera(); self.renderer=Renderer(self.camera); self.sensor=RGBLocalSensor(self.camera,self.sensor_dir); self.baseline=Baseline0()
    def run(self, frames=3, actions=None, evaluate=True):
        observations=[]; events=[]; predictions=[]; frame_metrics=[]; frame_records=[]; render_times=[]; perception_times=[]; cpu_render_times=[]; cpu_perception_times=[]; evaluator_times=[]
        actions=actions or []
        for frame in range(frames):
            image=self.sensor_dir/f"frame-{frame:04d}.ppm"
            state_before=self.scene.truth_hash(); t=time.perf_counter(); c=time.process_time(); render_info=self.renderer.render(self.scene,image,instrument=True); render_times.append(time.perf_counter()-t); cpu_render_times.append(time.process_time()-c)
            obs=self.sensor.observe(self.scene,image,events=[]); observations.append(obs)
            sensor_bytes=self.sensor.read_pixels(obs)
            t=time.perf_counter(); c=time.process_time(); pred=self.baseline.predict(obs,sensor_bytes); perception_times.append(time.perf_counter()-t); cpu_perception_times.append(time.process_time()-c); predictions.append(pred)
            if evaluate:
                t=time.perf_counter(); frame_metrics.append(evaluate_predictions(self.scene,self.sensor,[obs],pred,render_info=render_info.get("instrumentation"))); evaluator_times.append(time.perf_counter()-t)
            action=actions[frame] if frame < len(actions) else {"type":"wait"}; event=self.scene.step(action); events.append(event)
            frame_records.append({"run_id":f"patio-{self.seed}-{self.scene.episode_id}","episode_id":self.scene.episode_id,"frame_index":frame,"tick":event["tick"]-1,"seed":self.seed,"state_hash_rendered":state_before,"state_hash_after_action":self.scene.truth_hash(),"image_sha256":hashlib.sha256(sensor_bytes).hexdigest(),"render_instrumentation":render_info.get("instrumentation")})
        observations_text="\n".join(observation_json(o) for o in observations)+"\n"; predictions_text="\n".join(json.dumps(p,sort_keys=True) for p in predictions)+"\n"; events_text="\n".join(json.dumps(e,sort_keys=True) for e in events)+"\n"
        (self.sensor_dir/"observations.jsonl").write_text(observations_text)
        (self.private_dir/"predictions.jsonl").write_text(predictions_text)
        (self.private_dir/"events.jsonl").write_text(events_text)
        (self.private_dir/"frame_records.jsonl").write_text("\n".join(json.dumps(r,sort_keys=True) for r in frame_records)+"\n")
        config_text=json.dumps({"scenario":self.scenario,"camera":{"width":self.camera.width,"height":self.camera.height,"radius":self.camera.radius,"fov":self.camera.fov}},sort_keys=True,separators=(",",":"))
        manifest={"run_id":f"patio-{self.seed}-{self.scene.episode_id}","contract":"patio-vision/0.2","world_version":"patio-lab-0","scenario":self.scenario,"seed":self.seed,"frames":frames,"camera":{"width":self.camera.width,"height":self.camera.height,"radius":self.camera.radius,"fov":self.camera.fov},"python":sys.version,"platform":platform.platform(),"truth_hash_final":self.scene.truth_hash(),"layout_hash":self.scene.layout_hash(),"appearance_hash":self.scene.appearance_hash(),"config_sha256":hashlib.sha256(config_text.encode()).hexdigest(),"observations_sha256":hashlib.sha256(observations_text.encode()).hexdigest(),"replay_sha256":hashlib.sha256(events_text.encode()).hexdigest()}
        (self.private_dir/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        rss_raw=getattr(resource.getrusage(resource.RUSAGE_SELF),"ru_maxrss",None) if resource is not None else None
        rss=(rss_raw*1024 if rss_raw is not None and sys.platform != "darwin" else (rss_raw if rss_raw is not None else None))
        summary=evaluate_run(self.scene,self.sensor,observations,predictions,sum(render_times),sum(perception_times),frame_metrics,sum(evaluator_times)) if evaluate else {}
        pipeline_seconds=sum(render_times)+sum(perception_times); summary.update({"latency_render_p50":statistics.median(render_times) if render_times else 0,"latency_render_p95":percentile(render_times,.95),"latency_perception_p50":statistics.median(perception_times) if perception_times else 0,"latency_perception_p95":percentile(perception_times,.95),"cpu_render_seconds":sum(cpu_render_times),"cpu_perception_seconds":sum(cpu_perception_times),"rss_max_bytes":rss,"rss_source":"resource.ru_maxrss; bytes on Linux, bytes on macOS","observation_bytes":sum(len(observation_json(o).encode()) for o in observations),"render_fps":frames/sum(render_times) if sum(render_times)>0 else 0,"pipeline_fps":frames/pipeline_seconds if pipeline_seconds>0 else 0})
        write_summary(self.private_dir,summary); return manifest,summary

def percentile(values,q):
    if not values:return 0.0
    vals=sorted(values); pos=(len(vals)-1)*q; lo=int(pos); hi=min(lo+1,len(vals)-1); return vals[lo]+(vals[hi]-vals[lo])*(pos-lo)
