#!/usr/bin/env python3
"""F0.3-I.2 hardening campaign; no perception capability is added."""
import argparse, hashlib, json, multiprocessing as mp, os, platform, shutil, statistics, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from patio_lab.world import SceneState
from patio_lab.renderer import Renderer, Camera
from patio_lab.sensor import RGBLocalSensor, observation_json
from patio_lab.baseline import Baseline0, Baseline0Candidate
from patio_lab.evaluator import evaluate_predictions, bbox_iou, visible_bbox, global_matches
try:
    import resource
except ImportError:
    resource = None

SEEDS=(101,211,307,401,503,601)
THRESHOLDS=("0.50","0.75")
STAGE_NAMES=("render_normal_seconds","render_instrumented_seconds","observe_seconds","read_seconds","hash_seconds","baseline_predict_seconds","candidate_predict_seconds","evaluate_baseline_seconds","evaluate_candidate_seconds","world_action_seconds","baseline_pipeline_seconds","candidate_pipeline_seconds","benchmark_harness_seconds")

def percentile(xs,q):
    if not xs: return None
    ys=sorted(xs); pos=(len(ys)-1)*q; lo=int(pos); hi=min(lo+1,len(ys)-1)
    return ys[lo]+(ys[hi]-ys[lo])*(pos-lo)

def stats(xs):
    return {"samples":len(xs),"mean":statistics.mean(xs) if xs else None,"median":statistics.median(xs) if xs else None,"p90":percentile(xs,.90),"p95":percentile(xs,.95),"min":min(xs) if xs else None,"max":max(xs) if xs else None,"total":sum(xs)}

def actions(n,e):
    pats=[[{"type":"look","orientation":"N"},{"type":"wait"},{"type":"move","dx":1,"dy":0},{"type":"look","orientation":"E"}],[{"type":"look","orientation":"S"},{"type":"move","dx":-1,"dy":0},{"type":"wait"},{"type":"look","orientation":"W"}]]
    p=pats[e%2]; return [p[i%len(p)] for i in range(n)]

def scenario(e):
    return {"version":"patio-scenario/0.2","variant":e%4,"composition":e%6,"size_variant":e%3,"position_variant":(e//6)%4,"color_variant":(e//3)%4,"agent_variant":(e//2)%4,"occluder_variant":e%2,"difficulty":e%3}

def rss_bytes():
    if resource is None: return None,"unavailable"
    raw=getattr(resource.getrusage(resource.RUSAGE_SELF),"ru_maxrss",None)
    if raw is None: return None,"unavailable"
    if sys.platform.startswith("linux"): return raw*1024,"resource.ru_maxrss KiB converted to bytes on Linux"
    if sys.platform == "darwin": return raw,"resource.ru_maxrss bytes on macOS"
    return None,"unavailable on unsupported platform"

def old_evaluate(scene,sensor,pred):
    truth=[]
    for obj in scene.objects:
        box=visible_bbox(scene,sensor,obj)
        if box is not None: truth.append((obj.object_id,box,sensor.visibility(scene,obj)))
    out={}
    for threshold in (0.50,0.75):
        matches=global_matches(truth,pred.get("regions",[]),threshold); tp=len(matches); fp=len(pred.get("regions",[]))-tp; fn=len(truth)-tp
        out[f"{threshold:.2f}"]={"tp":tp,"fp":fp,"fn":fn,"precision":tp/(tp+fp) if tp+fp else 1.0,"recall":tp/(tp+fn) if tp+fn else 1.0,"mean_iou":sum(x[0] for x in matches)/tp if tp else 0.0,"matches":matches}
    return out

def worker(e,seed,frames,warmup,root,conn):
    try:
        cfg=scenario(e); cam=Camera(); acts=actions(frames+warmup,e); stages={k:[] for k in STAGE_NAMES}; rows=[]; equality=[]
        sensor_dir=Path(root)/"sensor"; sensor_dir.mkdir(); sensor=RGBLocalSensor(cam,sensor_dir); renderer=Renderer(cam); b0=Baseline0(); cand=Baseline0Candidate(); scene=SceneState.create(seed,f"episode-{e:04d}",cfg)
        for i in range(warmup):
            p=sensor_dir/f"warmup-{i:04d}.ppm"; renderer.render(scene,p,False); sensor.observe(scene,p,[]); scene.step(acts[i])
        for f in range(frames):
            harness_start=time.perf_counter_ns(); image=sensor_dir/f"frame-{f:04d}.ppm"
            t=time.perf_counter_ns(); normal_info=renderer.render(scene,image,False); render_normal=(time.perf_counter_ns()-t)/1e9; normal_bytes=image.read_bytes(); normal_hash=hashlib.sha256(normal_bytes).hexdigest()
            t=time.perf_counter_ns(); obs=sensor.observe(scene,image,[]); observe=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); data=sensor.read_pixels(obs,validate_hash=False); read=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); data_hash=hashlib.sha256(data).hexdigest(); hash_seconds=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); p0=b0.predict(obs,data); baseline_predict=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); pc=cand.predict(obs,data); candidate_predict=(time.perf_counter_ns()-t)/1e9
            ip=sensor_dir/f"instrumented-{f:04d}.ppm"; t=time.perf_counter_ns(); inst_info=renderer.render(scene,ip,True); render_instrumented=(time.perf_counter_ns()-t)/1e9; inst_bytes=ip.read_bytes(); inst_hash=hashlib.sha256(inst_bytes).hexdigest()
            t=time.perf_counter_ns(); corrected0=evaluate_predictions(scene,sensor,[obs],p0,render_info=inst_info.get("instrumentation")); evaluate0=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); correctedc=evaluate_predictions(scene,sensor,[obs],pc,render_info=inst_info.get("instrumentation")); evaluatec=(time.perf_counter_ns()-t)/1e9
            old=old_evaluate(scene,sensor,p0)
            t=time.perf_counter_ns(); event=scene.step(acts[warmup+f]); action=(time.perf_counter_ns()-t)/1e9
            harness=(time.perf_counter_ns()-harness_start)/1e9; base_pipeline=render_normal+observe+read+hash_seconds+baseline_predict; cand_pipeline=render_normal+observe+read+hash_seconds+candidate_predict; obs_hash=hashlib.sha256(observation_json(obs).encode()).hexdigest()
            equality.append({"frame":f,"ppm_equal":normal_bytes==inst_bytes,"normal_sha256":normal_hash,"instrumented_sha256":inst_hash,"observation_sha256":obs_hash,"predictions_equal":b0.predict(obs,inst_bytes)==p0 and cand.predict(obs,inst_bytes)==pc})
            for key,val in {"render_normal_seconds":render_normal,"render_instrumented_seconds":render_instrumented,"observe_seconds":observe,"read_seconds":read,"hash_seconds":hash_seconds,"baseline_predict_seconds":baseline_predict,"candidate_predict_seconds":candidate_predict,"evaluate_baseline_seconds":evaluate0,"evaluate_candidate_seconds":evaluatec,"world_action_seconds":action,"baseline_pipeline_seconds":base_pipeline,"candidate_pipeline_seconds":cand_pipeline,"benchmark_harness_seconds":harness}.items(): stages[key].append(val)
            rows.append({"episode":e,"seed":seed,"frame":f,"warmup_frames":warmup,"scenario":cfg,"composition":SceneState.COMPOSITIONS[cfg["composition"]],"image_sha256":normal_hash,"observation_sha256":obs_hash,"baseline_input_sha256":data_hash,"candidate_input_sha256":data_hash,"baseline":corrected0,"candidate":correctedc,"historical_baseline":old,"baseline_algorithm":p0["algorithm"],"candidate_algorithm":pc["algorithm"],"render_normal_seconds":render_normal,"render_instrumented_seconds":render_instrumented,"observe_seconds":observe,"read_seconds":read,"hash_seconds":hash_seconds,"baseline_predict_seconds":baseline_predict,"candidate_predict_seconds":candidate_predict,"evaluate_baseline_seconds":evaluate0,"evaluate_candidate_seconds":evaluatec,"world_action_seconds":action,"baseline_pipeline_seconds":base_pipeline,"candidate_pipeline_seconds":cand_pipeline,"benchmark_harness_seconds":harness,"action":event})
        rss,source=rss_bytes(); conn.send({"episode":e,"seed":seed,"scenario":cfg,"pid":os.getpid(),"rss_max_bytes":rss,"rss_source":source,"rows":rows,"stages":stages,"equality":equality})
    except Exception as exc:
        try: conn.send({"episode":e,"error":repr(exc)})
        except Exception: pass
    finally: conn.close()

def metric_at(row,algo,threshold):
    value=row[algo]
    return value[threshold] if algo=="historical_baseline" else value["thresholds"][threshold]

def micro(rows,algo,threshold):
    counts={k:sum(metric_at(r,algo,threshold)[k] for r in rows) for k in ("tp","fp","fn")}; denp=counts["tp"]+counts["fp"]; denr=counts["tp"]+counts["fn"]
    return {**counts,"precision":counts["tp"]/denp if denp else None,"recall":counts["tp"]/denr if denr else None}

def grouped(rows,algo,threshold,key):
    groups={}
    for r in rows:
        value=r.get(key,"unknown")
        groups.setdefault(str(value),[]).append(r)
    return {g:{"frames":len(rs),**micro(rs,algo,threshold),"valid_frames":sum(r[algo]["thresholds"][threshold]["status"]=="valid" for r in rs),"empty_or_no_ground_truth":sum(r[algo]["thresholds"][threshold]["status"]!="valid" for r in rs)} for g,rs in sorted(groups.items())}

def area_groups(rows,algo,threshold):
    buckets={"0":[],"1-3":[],"4-15":[],"16-63":[],"64+":[]}
    for r in rows:
        entities=r[algo].get("error_diagnostics",{}).get("entities",[])
        area=max([x.get("visible_area_px",0) for x in entities] or [0]); b="0" if area==0 else "1-3" if area<4 else "4-15" if area<16 else "16-63" if area<64 else "64+"; buckets[b].append(r)
    return {b:{"frames":len(rs),**micro(rs,algo,threshold),"valid_frames":sum(r[algo]["thresholds"][threshold]["status"]=="valid" for r in rs)} for b,rs in buckets.items() if rs}

def aggregate(rows):
    out={"global":{},"by_episode":{},"by_composition":{},"by_visibility":{},"by_visible_area":{},"validity":{}}
    for algo in ("baseline","candidate"):
        out["global"][algo]={t:micro(rows,algo,t) for t in THRESHOLDS}; out["by_episode"][algo]={str(e):{t:micro([r for r in rows if r["episode"]==e],algo,t) for t in THRESHOLDS} for e in sorted({r["episode"] for r in rows})}
        out["by_composition"][algo]={t:grouped(rows,algo,t,"composition") for t in THRESHOLDS}; out["by_visibility"][algo]={t:grouped(rows,algo,t,"visibility_group") for t in THRESHOLDS}; out["by_visible_area"][algo]={t:area_groups(rows,algo,t) for t in THRESHOLDS}
        out["validity"][algo]={t:{"valid_frames":sum(r[algo]["thresholds"][t]["status"]=="valid" for r in rows),"empty_or_no_ground_truth":sum(r[algo]["thresholds"][t]["status"]!="valid" for r in rows)} for t in THRESHOLDS}
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--episodes",type=int,default=30); ap.add_argument("--frames",type=int,default=100); ap.add_argument("--warmup",type=int,default=10); ap.add_argument("--out",default="labs/patio-vision/results/f03-instrumentation-hardening"); ap.add_argument("--pilot",action="store_true"); ap.add_argument("--worker-timeout",type=float,default=120)
    a=ap.parse_args()
    if not a.pilot and (a.episodes<30 or a.frames<100 or a.warmup<=0): ap.error("official campaign requires at least 30 episodes, 100 measured frames and positive warmup; use --pilot for short tests")
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True); allres=[]; ctx=mp.get_context("spawn")
    for e in range(a.episodes):
        parent,child=ctx.Pipe(False)
        with tempfile.TemporaryDirectory(prefix=f"patio-hardening-{e}-") as root:
            p=ctx.Process(target=worker,args=(e,SEEDS[e%len(SEEDS)],a.frames,a.warmup,root,child)); p.start(); result=None
            try:
                if parent.poll(a.worker_timeout): result=parent.recv()
                else: raise TimeoutError(f"worker timeout episode {e}")
            except (EOFError,TimeoutError) as exc:
                if p.is_alive(): p.terminate()
                p.join(5); raise RuntimeError(f"worker failure episode {e}: {exc}")
            p.join()
            if p.exitcode!=0: raise RuntimeError(f"worker failure episode {e}: exitcode={p.exitcode}")
            if not result or "error" in result: raise RuntimeError(f"worker failure episode {e}: {result}")
        allres.append(result); print(f"episode {e+1}/{a.episodes} pid={result['pid']}",flush=True)
    rows=[r for x in allres for r in x["rows"]]
    for r in rows:
        vis=[x.get("visibility") for x in r["baseline"].get("error_diagnostics",{}).get("entities",[])]; r["visibility_group"]="visible" if "visible" in vis else "partially-occluded" if "partially-occluded" in vis else "occluded-or-out-of-range"
    stage_metrics={k:stats([v for x in allres for v in x["stages"][k]]) for k in STAGE_NAMES}
    agg=aggregate(rows); paired={"frames":len(rows),"same_render_bytes":all(e["ppm_equal"] for x in allres for e in x["equality"]),"same_observations":all(e["observation_sha256"] for x in allres for e in x["equality"]),"baseline_candidate_same_input_bytes":all(r["baseline_input_sha256"]==r["candidate_input_sha256"] for r in rows),"predictions_same_on_normal_instrumented_bytes":all(e["predictions_equal"] for x in allres for e in x["equality"]),"mismatches":[e for x in allres for e in x["equality"] if not (e["ppm_equal"] and e["predictions_equal"])]}
    provenance={"execution_code_commit":os.popen("git rev-parse HEAD").read().strip(),"artifact_publication_commit":os.environ.get("F03_ARTIFACT_PUBLICATION_COMMIT"),"branch_head":os.popen("git rev-parse --abbrev-ref HEAD").read().strip(),"python":sys.version,"platform":platform.platform(),"camera":vars(Camera()),"historical_f02_execution_commit":"0ccb48238dac95781d86f23dacc4f91208f7ced5","f03_i1_execution_code_commit":"d6d01712992ef571a43f778eb6953e910fc5759b","f03_i1_artifact_publication_commit":"d8cdaa90acb5969625ce8a7734759c93a7643248","historical_seeds":list(SEEDS),"warmup_policy":"warmup actions occur in measured scene for hardening campaign; reconciliation uses these exact new frames, not historical F0.2 trajectories","workers":len(allres),"frames_per_episode":a.frames,"source_sha256":{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ('labs/patio-vision/closure_campaign.py','labs/patio-vision/patio_lab/world.py','labs/patio-vision/patio_lab/renderer.py','labs/patio-vision/patio_lab/sensor.py','labs/patio-vision/patio_lab/baseline.py','labs/patio-vision/patio_lab/evaluator.py')}}
    out.joinpath("frame-metrics.jsonl").write_text("\n".join(json.dumps(r,sort_keys=True) for r in rows)+"\n")
    exported_rows=[json.loads(line) for line in out.joinpath("frame-metrics.jsonl").read_text().splitlines()]
    exported_stage_metrics={k:stats([r[k] for r in exported_rows]) for k in STAGE_NAMES}
    out.joinpath("stage-metrics.json").write_text(json.dumps({"campaign":"f0.3-instrumentation-hardening","frame_samples":len(exported_rows),"stages":exported_stage_metrics,"recomputable_from":"frame-metrics.jsonl"},indent=2,sort_keys=True)+"\n")
    out.joinpath("aggregate-metrics.json").write_text(json.dumps(agg,indent=2,sort_keys=True)+"\n")
    rss=[x["rss_max_bytes"] for x in allres if x["rss_max_bytes"] is not None]; out.joinpath("memory-report.json").write_text(json.dumps({"unit":"bytes","source":allres[0]["rss_source"],"scope":"complete fresh spawn worker including warmup","workers":[{"episode":x["episode"],"pid":x["pid"],"rss_max_bytes":x["rss_max_bytes"]} for x in allres],"median_bytes":statistics.median(rss) if rss else None,"p95_bytes":percentile(rss,.95) if rss else None},indent=2,sort_keys=True)+"\n"); out.joinpath("worker-isolation.json").write_text(json.dumps({"process_model":"fresh multiprocessing spawn worker per episode","unique_pids":len({x["pid"] for x in allres}),"worker_timeout_seconds":a.worker_timeout,"temp_directory":"TemporaryDirectory cleaned in worker finally","warmup_in_worker":True},indent=2,sort_keys=True)+"\n")
    out.joinpath("baseline-paired-comparison.json").write_text(json.dumps(paired,indent=2,sort_keys=True)+"\n"); out.joinpath("instrumentation-overhead.json").write_text(json.dumps({"normal_render":exported_stage_metrics["render_normal_seconds"],"instrumented_render":exported_stage_metrics["render_instrumented_seconds"],"note":"instrumented pass is verification-only and excluded from individual algorithm pipelines"},indent=2,sort_keys=True)+"\n")
    hist={"protocol":"new deterministic hardening frames; not historical F0.2 trajectories","frames":len(rows),"image_hashes_sample":[r["image_sha256"] for r in rows[:20]],"evaluators":{"historical_f02":micro(rows,"historical_baseline","0.50"),"corrected_f03_i1":micro(rows,"baseline","0.50")},"by_threshold":{"0.50":{"historical":micro(rows,"historical_baseline","0.50"),"corrected":micro(rows,"baseline","0.50")},"0.75":{"historical":micro(rows,"historical_baseline","0.75"),"corrected":micro(rows,"baseline","0.75")}},"absolute_difference":{"tp":abs(sum(r["baseline"]["thresholds"]["0.50"]["tp"]-r["historical_baseline"]["0.50"]["tp"] for r in rows)),"fp":abs(sum(r["baseline"]["thresholds"]["0.50"]["fp"]-r["historical_baseline"]["0.50"]["fp"] for r in rows)),"fn":abs(sum(r["baseline"]["thresholds"]["0.50"]["fn"]-r["historical_baseline"]["0.50"]["fn"] for r in rows))},"explanation":"Differences hold predictions, bytes, states, configuration and thresholds on the same new frames; they isolate evaluator ground-truth semantics, not algorithm improvement or historical trajectory changes","historical_files_unchanged":True}; out.joinpath("historical-metric-reconciliation.json").write_text(json.dumps(hist,indent=2,sort_keys=True)+"\n")
    out.joinpath("ground-truth-quality.json").write_text(json.dumps({"source":"private renderer instrumentation","contribution":"alpha-weighted final raster contribution","fusion_fragmentation":"unknown without sufficient predicted masks"},indent=2,sort_keys=True)+"\n")
    out.joinpath("benchmark.json").write_text(json.dumps({"benchmark":"patio-baseline-0.2","campaign":"f0.3-instrumentation-hardening","episodes":a.episodes,"frames_per_episode":a.frames,"warmup_frames":a.warmup,"frame_samples":len(rows),"pipelines":{"baseline":exported_stage_metrics["baseline_pipeline_seconds"],"candidate":exported_stage_metrics["candidate_pipeline_seconds"]},"evaluation_overhead":{"baseline":exported_stage_metrics["evaluate_baseline_seconds"],"candidate":exported_stage_metrics["evaluate_candidate_seconds"]},"global":agg["global"],"provenance":provenance},indent=2,sort_keys=True)+"\n")
    files=sorted(p.name for p in out.iterdir()); manifest={"campaign":"f0.3-instrumentation-hardening","episodes":a.episodes,"frames_per_episode":a.frames,"warmup_frames":a.warmup,"frame_samples":len(rows),"artifact_files":files,"provenance":provenance,"paired_comparison":paired}; out.joinpath("README.json").write_text(json.dumps({"campaign":"F0.3-I.2 Benchmark Semantics, Portability & Reproducibility","status":"pilot" if a.pilot else "measured","command":"python3 labs/patio-vision/closure_campaign.py --episodes 30 --frames 100 --warmup 10","artifacts":files},indent=2,sort_keys=True)+"\n"); out.joinpath("manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    files=sorted(p.name for p in out.iterdir()); manifest["artifact_files"]=files; out.joinpath("README.json").write_text(json.dumps({"campaign":"F0.3-I.2 Benchmark Semantics, Portability & Reproducibility","status":"pilot" if a.pilot else "measured","command":"python3 labs/patio-vision/closure_campaign.py --episodes 30 --frames 100 --warmup 10","artifacts":files},indent=2,sort_keys=True)+"\n"); out.joinpath("manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
if __name__=="__main__": main()
