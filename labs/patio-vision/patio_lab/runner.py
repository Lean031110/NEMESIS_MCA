from pathlib import Path
import json, platform, resource, statistics, sys, time
from .world import SceneState
from .renderer import Renderer, Camera
from .sensor import RGBLocalSensor, observation_json
from .baseline import Baseline0
from .evaluator import evaluate_predictions, evaluate_run, write_summary

class ExperimentRunner:
    def __init__(self, seed=7, out_dir="runs/patio", episode_id="episode-001", camera=None):
        self.seed,self.out=seed,Path(out_dir); self.out.mkdir(parents=True,exist_ok=True)
        self.scene=SceneState.create(seed,episode_id); self.camera=camera or Camera(); self.renderer=Renderer(self.camera); self.sensor=RGBLocalSensor(self.camera,self.out); self.baseline=Baseline0()
    def run(self, frames=3, actions=None, evaluate=True):
        observations=[]; events=[]; predictions=[]; frame_metrics=[]; render_times=[]; perception_times=[]; cpu_render_times=[]; cpu_perception_times=[]; evaluator_times=[]
        actions=actions or []
        for frame in range(frames):
            image=self.out/f"frame-{frame:04d}.ppm"
            t=time.perf_counter(); c=time.process_time(); self.renderer.render(self.scene,image); render_times.append(time.perf_counter()-t); cpu_render_times.append(time.process_time()-c)
            obs=self.sensor.observe(self.scene,image,events=[]); observations.append(obs)
            t=time.perf_counter(); c=time.process_time(); pred=self.baseline.predict(obs,image); perception_times.append(time.perf_counter()-t); cpu_perception_times.append(time.process_time()-c); predictions.append(pred)
            if evaluate:
                t=time.perf_counter(); frame_metrics.append(evaluate_predictions(self.scene,self.sensor,[obs],pred)); evaluator_times.append(time.perf_counter()-t)
            action=actions[frame] if frame < len(actions) else {"type":"wait"}; events.append(self.scene.step(action))
        manifest={"run_id":f"patio-{self.seed}-{self.scene.episode_id}","contract":"patio-vision/0.2","world_version":"patio-lab-0","seed":self.seed,"frames":frames,"camera":{"width":self.camera.width,"height":self.camera.height,"radius":self.camera.radius,"fov":self.camera.fov},"python":sys.version,"platform":platform.platform(),"truth_hash_final":self.scene.truth_hash()}
        (self.out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        (self.out/"observations.jsonl").write_text("\n".join(observation_json(o) for o in observations)+"\n")
        (self.out/"predictions.jsonl").write_text("\n".join(json.dumps(p,sort_keys=True) for p in predictions)+"\n")
        (self.out/"events.jsonl").write_text("\n".join(json.dumps(e,sort_keys=True) for e in events)+"\n")
        rss=getattr(resource.getrusage(resource.RUSAGE_SELF),"ru_maxrss",0)*1024
        summary=evaluate_run(self.scene,self.sensor,observations,predictions,sum(render_times),sum(perception_times),frame_metrics,sum(evaluator_times)) if evaluate else {}
        summary.update({"latency_render_p50":statistics.median(render_times) if render_times else 0,"latency_render_p95":percentile(render_times,.95),"latency_perception_p50":statistics.median(perception_times) if perception_times else 0,"latency_perception_p95":percentile(perception_times,.95),"cpu_render_seconds":sum(cpu_render_times),"cpu_perception_seconds":sum(cpu_perception_times),"rss_max_bytes":rss,"observation_bytes":sum(len(observation_json(o).encode()) for o in observations),"fps":frames/sum(render_times) if sum(render_times)>0 else 0})
        write_summary(self.out,summary); return manifest,summary

def percentile(values,q):
    if not values:return 0.0
    vals=sorted(values); pos=(len(vals)-1)*q; lo=int(pos); hi=min(lo+1,len(vals)-1); return vals[lo]+(vals[hi]-vals[lo])*(pos-lo)
