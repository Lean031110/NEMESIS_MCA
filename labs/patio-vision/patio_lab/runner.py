from pathlib import Path
import hashlib, json, platform, statistics, sys, time, tracemalloc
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
    def __init__(self, seed=7, out_dir="runs/patio", episode_id="episode-001", camera=None, scenario=None, instrumentation=True, trace_memory=False):
        self.seed,self.out=seed,Path(out_dir); self.out.mkdir(parents=True,exist_ok=True)
        self.sensor_dir=self.out/"sensor"; self.private_dir=self.out/"private"; self.sensor_dir.mkdir(exist_ok=True); self.private_dir.mkdir(exist_ok=True)
        self.scenario=dict(scenario or {"version":"patio-scenario/0.1","variant":0}); self.instrumentation=instrumentation; self.trace_memory=trace_memory; self.scene=SceneState.create(seed,episode_id,self.scenario); self.camera=camera or Camera(); self.renderer=Renderer(self.camera); self.sensor=RGBLocalSensor(self.camera,self.sensor_dir); self.baseline=Baseline0()
    def run(self, frames=3, actions=None, evaluate=True):
        observations=[]; events=[]; predictions=[]; frame_metrics=[]; frame_records=[]; render_times=[]; perception_times=[]; cpu_render_times=[]; cpu_perception_times=[]; evaluator_times=[]; stage_samples={name:[] for name in ('render_raster_seconds','render_write_seconds','sensor_observe_seconds','sensor_read_seconds','sensor_hash_validation_seconds','baseline_predict_seconds','evaluator_mask_seconds','evaluator_matching_seconds','world_action_seconds','frame_loop_wall_seconds')}
        actions=actions or []
        if self.trace_memory: tracemalloc.start()
        episode_started=time.perf_counter_ns()
        for frame in range(frames):
            frame_started=time.perf_counter_ns(); image=self.sensor_dir/f"frame-{frame:04d}.ppm"
            state_before=self.scene.truth_hash(); pose_before=self.scene.agent_pose_hash(); t=time.perf_counter(); c=time.process_time(); render_info=self.renderer.render(self.scene,image,instrument=self.instrumentation); render_times.append(time.perf_counter()-t); cpu_render_times.append(time.process_time()-c)
            stage_samples['render_raster_seconds'].append(render_info['render_raster_seconds']); stage_samples['render_write_seconds'].append(render_info['render_write_seconds'])
            stage_samples['sensor_observe_seconds'].append(0.0)
            observe_started=time.perf_counter_ns(); obs=self.sensor.observe(self.scene,image,events=[]); stage_samples['sensor_observe_seconds'][-1]=(time.perf_counter_ns()-observe_started)/1e9; observations.append(obs)
            read_started=time.perf_counter_ns(); sensor_bytes=self.sensor.read_pixels(obs); read_finished=time.perf_counter_ns(); stage_samples['sensor_read_seconds'].append((read_finished-read_started)/1e9); hash_started=time.perf_counter_ns(); hashlib.sha256(sensor_bytes).hexdigest(); stage_samples['sensor_hash_validation_seconds'].append((time.perf_counter_ns()-hash_started)/1e9)
            t=time.perf_counter(); c=time.process_time(); pred=self.baseline.predict(obs,sensor_bytes); perception_times.append(time.perf_counter()-t); cpu_perception_times.append(time.process_time()-c); predictions.append(pred); stage_samples['baseline_predict_seconds'].append(perception_times[-1])
            if evaluate:
                t=time.perf_counter(); frame_metrics.append(evaluate_predictions(self.scene,self.sensor,[obs],pred,render_info=render_info.get("instrumentation"))); evaluator_times.append(time.perf_counter()-t); stage_samples['evaluator_mask_seconds'].append(evaluator_times[-1]); stage_samples['evaluator_matching_seconds'].append(0.0)
            else: stage_samples['evaluator_mask_seconds'].append(0.0); stage_samples['evaluator_matching_seconds'].append(0.0)
            action=actions[frame] if frame < len(actions) else {"type":"wait"}; action_started=time.perf_counter_ns(); event=self.scene.step(action); stage_samples['world_action_seconds'].append((time.perf_counter_ns()-action_started)/1e9); events.append(event)
            stage_samples['frame_loop_wall_seconds'].append((time.perf_counter_ns()-frame_started)/1e9)
            frame_records.append({"run_id":f"patio-{self.seed}-{self.scene.episode_id}","episode_id":self.scene.episode_id,"frame_index":frame,"tick":event["tick"]-1,"seed":self.seed,"scenario_config_hash":self.scene.scenario_config_hash(),"object_geometry_hash":self.scene.object_geometry_hash(),"appearance_hash":self.scene.appearance_hash(),"agent_pose_hash_rendered":pose_before,"state_hash_rendered":state_before,"state_hash_after_action":self.scene.truth_hash(),"image_sha256":hashlib.sha256(sensor_bytes).hexdigest(),"render_instrumentation":render_info.get("instrumentation")})
        observations_text="\n".join(observation_json(o) for o in observations)+"\n"; predictions_text="\n".join(json.dumps(p,sort_keys=True) for p in predictions)+"\n"; events_text="\n".join(json.dumps(e,sort_keys=True) for e in events)+"\n"
        (self.sensor_dir/"observations.jsonl").write_text(observations_text)
        (self.private_dir/"predictions.jsonl").write_text(predictions_text)
        (self.private_dir/"events.jsonl").write_text(events_text)
        serialization_started=time.perf_counter_ns(); (self.private_dir/"frame_records.jsonl").write_text("\n".join(json.dumps(r,sort_keys=True) for r in frame_records)+"\n"); serialization_seconds=(time.perf_counter_ns()-serialization_started)/1e9
        config_text=json.dumps({"scenario":self.scenario,"camera":{"width":self.camera.width,"height":self.camera.height,"radius":self.camera.radius,"fov":self.camera.fov}},sort_keys=True,separators=(",",":"))
        manifest={"run_id":f"patio-{self.seed}-{self.scene.episode_id}","contract":"patio-vision/0.2","world_version":"patio-lab-0","scenario":self.scenario,"seed":self.seed,"frames":frames,"camera":{"width":self.camera.width,"height":self.camera.height,"radius":self.camera.radius,"fov":self.camera.fov},"camera_config_hash":self.camera.config_hash(),"scenario_config_hash":self.scene.scenario_config_hash(),"object_geometry_hash":self.scene.object_geometry_hash(),"world_geometry_hash":self.scene.world_geometry_hash(),"agent_pose_hash":self.scene.agent_pose_hash(),"action_trace_hash":hashlib.sha256(events_text.encode()).hexdigest(),"python":sys.version,"platform":platform.platform(),"truth_hash_final":self.scene.truth_hash(),"layout_hash":self.scene.layout_hash(),"appearance_hash":self.scene.appearance_hash(),"config_sha256":hashlib.sha256(config_text.encode()).hexdigest(),"observations_sha256":hashlib.sha256(observations_text.encode()).hexdigest(),"replay_sha256":hashlib.sha256(events_text.encode()).hexdigest()}
        (self.private_dir/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        rss_raw=getattr(resource.getrusage(resource.RUSAGE_SELF),"ru_maxrss",None) if resource is not None else None
        rss=(rss_raw*1024 if rss_raw is not None and sys.platform != "darwin" else (rss_raw if rss_raw is not None else None)); traced_current,traced_peak=(tracemalloc.get_traced_memory() if self.trace_memory else (None,None));
        if self.trace_memory: tracemalloc.stop()
        summary=evaluate_run(self.scene,self.sensor,observations,predictions,sum(render_times),sum(perception_times),frame_metrics,sum(evaluator_times)) if evaluate else {}
        pipeline_seconds=sum(stage_samples['frame_loop_wall_seconds']); summary.update({"latency_render_p50":statistics.median(render_times) if render_times else 0,"latency_render_p95":percentile(render_times,.95),"latency_perception_p50":statistics.median(perception_times) if perception_times else 0,"latency_perception_p95":percentile(perception_times,.95),"cpu_render_seconds":sum(cpu_render_times),"cpu_perception_seconds":sum(cpu_perception_times),"rss_max_bytes":rss,"rss_source":"resource.ru_maxrss; process-lifetime maximum, not episode-isolated","tracemalloc_current_bytes":traced_current,"tracemalloc_peak_bytes":traced_peak,"observation_bytes":sum(len(observation_json(o).encode()) for o in observations),"render_fps":frames/sum(render_times) if sum(render_times)>0 else 0,"baseline_fps":frames/sum(perception_times) if sum(perception_times)>0 else 0,"pipeline_fps":frames/pipeline_seconds if pipeline_seconds>0 else 0,"episode_wall_seconds":(time.perf_counter_ns()-episode_started)/1e9,"serialization_seconds":serialization_seconds,"stage_metrics":{k:stage_statistics(v) for k,v in stage_samples.items()}})
        summary.update({"tracemalloc_enabled":self.trace_memory,"rss_unit":"bytes","rss_scope":"current process lifetime; episode isolation is supplied by an external worker"}); write_summary(self.private_dir,summary); return manifest,summary

def percentile(values,q):
    if not values:return 0.0
    vals=sorted(values); pos=(len(vals)-1)*q; lo=int(pos); hi=min(lo+1,len(vals)-1); return vals[lo]+(vals[hi]-vals[lo])*(pos-lo)

def stage_statistics(values):
    return {"samples":len(values),"median":statistics.median(values) if values else None,"mean":statistics.mean(values) if values else None,"p90":percentile(values,.90) if values else None,"p95":percentile(values,.95) if values else None,"min":min(values) if values else None,"max":max(values) if values else None,"total":sum(values)}
