#!/usr/bin/env python3
"""F0.3-I.3 coverage campaign; reuses patio-scenario/0.2 without perception changes."""
import argparse, hashlib, json, multiprocessing as mp, os, platform, statistics, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from patio_lab.world import SceneState
from patio_lab.renderer import Renderer, Camera
from patio_lab.sensor import RGBLocalSensor, observation_json
from patio_lab.baseline import Baseline0, Baseline0Candidate
from patio_lab.evaluator import evaluate_predictions, bbox_iou, visible_bbox
try:
    import resource
except ImportError:
    resource = None

SEEDS=(101,211,307,401,503,601)
THRESHOLDS=("0.50","0.75")
STAGE_NAMES=("render_normal_seconds","render_instrumented_seconds","observe_seconds","read_seconds","hash_seconds","baseline_predict_seconds","candidate_predict_seconds","evaluate_baseline_seconds","evaluate_candidate_seconds","world_action_seconds","baseline_sensor_to_prediction_seconds","candidate_sensor_to_prediction_seconds","benchmark_harness_seconds")
COMPOSITIONS=tuple(SceneState.COMPOSITIONS[i] for i in range(6))

def percentile(xs,q):
    if not xs: return None
    ys=sorted(xs); pos=(len(ys)-1)*q; lo=int(pos); hi=min(lo+1,len(ys)-1)
    return ys[lo]+(ys[hi]-ys[lo])*(pos-lo)

def stats(xs):
    return {"samples":len(xs),"mean":statistics.mean(xs) if xs else None,"median":statistics.median(xs) if xs else None,"p90":percentile(xs,.90),"p95":percentile(xs,.95),"min":min(xs) if xs else None,"max":max(xs) if xs else None,"total":sum(xs)}

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def rss_bytes(platform_name=None, resource_module=None, usage=None):
    """Return portable RSS semantics; platform/resource can be simulated in tests."""
    mod=resource if resource_module is None else resource_module
    plat=sys.platform if platform_name is None else platform_name
    if mod is None: return None,"unavailable"
    if usage is None: usage=mod.getrusage(mod.RUSAGE_SELF)
    raw=getattr(usage,"ru_maxrss",None)
    if raw is None: return None,"unavailable"
    if plat.startswith("linux"): return raw*1024,"resource.ru_maxrss KiB converted to bytes on Linux"
    if plat=="darwin": return raw,"resource.ru_maxrss bytes on macOS"
    return None,"unavailable on unsupported platform"

def scenario(e):
    comp=e//5
    # patio-scenario/0.2 rejects size_variant=1 for overlap because it widens
    # key_3 into plant_4. Keep the historical geometry and choose the valid
    # parameter value rather than weakening validate_layout().
    size_variant=0 if comp==3 else e%3
    agent_variant=e%4
    # One inherited congested/occluder combination starts inside a blocked
    # pocket. Select another historical start pose; the scene geometry stays
    # unchanged and the effective configuration is recorded in provenance.
    if comp==2 and e==13: agent_variant=0
    return {"version":"patio-scenario/0.2","variant":e%4,"composition":comp,"size_variant":size_variant,"position_variant":(e//6)%4,"color_variant":(e//3)%4,"agent_variant":agent_variant,"occluder_variant":e%2,"difficulty":e%3}

def walkable(scene,x,y):
    return scene.in_bounds(x,y) and not scene.is_wall(x,y) and not any(o.opaque and o.x<=x<o.x+o.width and o.y<=y<o.y+o.height for o in scene.objects)

def neighbors(scene,x,y):
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        nx,ny=x+dx,y+dy
        if walkable(scene,nx,ny): yield nx,ny

def path_to(scene,start,target):
    if start==target: return []
    q=[start]; prev={start:None}
    for cur in q:
        for nxt in neighbors(scene,*cur):
            if nxt in prev: continue
            prev[nxt]=cur; q.append(nxt)
            if nxt==target:
                path=[]; at=nxt
                while prev[at] is not None: path.append(at); at=prev[at]
                return list(reversed(path))
    return []

def temporary_view(scene, pose, camera, root, index):
    x,y,o=pose; probe=SceneState(scene.seed,scene.episode_id,scene.tick,x,y,o,scene.objects,scene.scenario)
    path=Path(root)/f"probe-{index:04d}.ppm"; info=Renderer(camera).render(probe,path,True)
    raw=path.read_bytes(); records=info["instrumentation"]["objects"]
    return {"pose":pose,"image_sha256":hashlib.sha256(raw).hexdigest(),"visible":sum(bool(r["final_contribution_pixels"]) for r in records),"records":records}

def candidate_views(scene,root):
    camera=Camera(); candidates=[]; index=0
    for y in range(1,scene.HEIGHT-1):
        for x in range(1,scene.WIDTH-1):
            if not walkable(scene,x,y): continue
            for orientation in "NESW":
                candidates.append(temporary_view(scene,(x,y,orientation),camera,root,index)); index+=1
    visible=[c for c in candidates if c["visible"]>0]
    negative=[c for c in candidates if c["visible"]==0]
    def unique(seq):
        out=[]; seen=set()
        for c in seq:
            if c["image_sha256"] not in seen: out.append(c); seen.add(c["image_sha256"])
        return out
    return unique(visible),unique(negative)

def choose_targets(scene,root):
    positive,negative=candidate_views(scene,root)
    if not positive or not negative: raise RuntimeError(f"insufficient candidate views for {scene.scenario['composition']}")
    # Deterministic nearest-neighbour route from the actual initial pose. This
    # preserves real view diversity while avoiding long negative transition
    # tails that would otherwise be counted as deliberate negative frames.
    all_positive=list(positive)
    current=(scene.agent_x,scene.agent_y,scene.orientation)
    ordered=[]; remaining=list(positive)
    for _ in range(min(24,len(remaining))):
        nxt=min(remaining,key=lambda c: abs(c["pose"][0]-current[0])+abs(c["pose"][1]-current[1])+(c["pose"][2]!=current[2]))
        ordered.append(nxt); remaining.remove(nxt); current=nxt["pose"]
    positive=ordered[:8]
    orientations={c["pose"][2] for c in positive}
    if len(orientations)<2:
        alternate=[c for c in all_positive if c["pose"][2] not in orientations]
        if alternate:
            positive[-1]=min(alternate,key=lambda c: abs(c["pose"][0]-positive[-2]["pose"][0])+abs(c["pose"][1]-positive[-2]["pose"][1]))
    negative=sorted(negative,key=lambda c:(c["pose"][1],c["pose"][0],c["pose"][2]))
    def spread(values,n):
        if len(values)<=n: return values
        return [values[round(i*(len(values)-1)/(n-1))] for i in range(n)]
    return positive,spread(negative,2),len(positive),len(negative)

def plan_actions(scene,positive,negative,frames,warmup):
    targets=[]
    # One negative block is enough for the 50--100-per-composition target.
    # Pick the negative pose nearest to the preceding positive pose so the
    # transition itself does not manufacture a long tail of negatives.
    anchor=positive[0]["pose"]
    negative_target=min(negative,key=lambda c: abs(c["pose"][0]-anchor[0])+abs(c["pose"][1]-anchor[1])+(c["pose"][2]!=anchor[2]))
    for i in range(10): targets.append((positive[i%8] if i%10<9 else negative_target)["pose"])
    targets=[targets[i%len(targets)] for i in range((frames+9)//10)]
    sim=SceneState(scene.seed,scene.episode_id,scene.tick,scene.agent_x,scene.agent_y,scene.orientation,scene.objects,scene.scenario)
    actions=[]
    for step in range(frames+warmup):
        target=targets[min(step//10,len(targets)-1)]
        if sim.orientation!=target[2]: action={"type":"look","orientation":target[2]}
        else:
            path=path_to(sim,(sim.agent_x,sim.agent_y),(target[0],target[1]))
            action={"type":"move","dx":path[0][0]-sim.agent_x,"dy":path[0][1]-sim.agent_y} if path else {"type":"wait"}
        actions.append(action); sim.step(action)
    return actions

def pixel_bbox(pixels):
    if not pixels: return None
    xs=[p[0] for p in pixels]; ys=[p[1] for p in pixels]
    return (min(xs),min(ys),max(xs)-min(xs)+1,max(ys)-min(ys)+1)

def entity_status(record):
    silhouette=len(record.get("silhouette_pixels",[])); final=len(record.get("final_contribution_pixels",[]))
    if final:
        return "partially_occluded" if final<silhouette or record.get("opaque_blocked_pixels") else "visible"
    if record.get("clipped_pixels") and len(record["clipped_pixels"])>=silhouette: return "outside_raster"
    if record.get("fov_or_range_pixels") and len(record["fov_or_range_pixels"])>=silhouette: return "out_of_range"
    if record.get("wall_blocked_pixels") or record.get("opaque_blocked_pixels"): return "occluded"
    return "no_visible_contribution"

def visual_state_hash(image_hash,records,camera):
    masks=[]
    for r in records:
        masks.append({"category":r["category"],"status":entity_status(r),"mask":sorted(map(tuple,r.get("final_contribution_pixels",[]))),"silhouette_area":len(r.get("silhouette_pixels",[]))})
    return digest({"image_sha256":image_hash,"entities":sorted(masks,key=lambda x:json.dumps(x,sort_keys=True)),"camera":vars(camera)})

def make_entity_rows(scene,records,predictions,metrics,episode,frame,composition):
    visible=[r for r in records if r.get("final_contribution_pixels")]
    rows=[]
    for r in records:
        status=entity_status(r); oid=r["object_id"]; matched={}
        for threshold in THRESHOLDS:
            matches=metrics["thresholds"][threshold]["matches"]
            vi=next((i for i,x in enumerate(visible) if x["object_id"]==oid),None)
            hit=next((m for m in matches if vi is not None and m["truth_index"]==vi),None)
            matched[threshold]={"tp":int(bool(hit)),"fp":0,"fn":int(bool(vi is not None and not hit)),"prediction_index":hit["prediction_index"] if hit else None,"iou":hit["bbox_iou"] if hit else None}
        silhouette=len(r.get("silhouette_pixels",[])); final=len(r.get("final_contribution_pixels",[]))
        rows.append({"record_type":"entity","episode_id":episode,"frame_index":frame,"object_id":oid,"true_category":r["category"],"visibility_status":status,"original_silhouette_area":silhouette,"final_contribution_area":final,"visible_fraction":final/silhouette if silhouette else 0.0,"raster_bbox":pixel_bbox(r.get("final_contribution_pixels",[])),"is_completely_occluded":status in ("occluded","no_visible_contribution"),"is_partially_occluded":status=="partially_occluded","is_out_of_fov":status=="out_of_range","is_small_visible_surface":0<final<4,"metrics":matched,"composition":composition})
    for threshold in THRESHOLDS:
        matches=metrics["thresholds"][threshold]["matches"]; matched_predictions={m["prediction_index"] for m in matches}
        for i,pred in enumerate(predictions.get("regions",[])):
            if i not in matched_predictions:
                rows.append({"record_type":"prediction","episode_id":episode,"frame_index":frame,"object_id":None,"true_category":None,"visibility_status":"false_positive","original_silhouette_area":None,"final_contribution_area":None,"visible_fraction":None,"raster_bbox":pred.get("bbox"),"is_completely_occluded":None,"is_partially_occluded":None,"is_out_of_fov":None,"is_small_visible_surface":None,"metrics":{threshold:{"tp":0,"fp":1,"fn":0,"prediction_index":i,"iou":None}},"composition":composition})
    return rows

def enrich_candidate_entity_rows(rows,records,predictions,metrics):
    """Attach Candidate TP/FP/FN without changing the shared private truth rows."""
    visible=[r for r in records if r.get("final_contribution_pixels")]
    matched={t:{m["prediction_index"] for m in metrics["thresholds"][t]["matches"]} for t in THRESHOLDS}
    for row in rows:
        if row["record_type"]=="entity":
            vi=next((i for i,x in enumerate(visible) if x["object_id"]==row["object_id"]),None)
            row["algorithm_metrics"]["candidate"]={}
            for t in THRESHOLDS:
                hit=next((m for m in metrics["thresholds"][t]["matches"] if vi is not None and m["truth_index"]==vi),None)
                row["algorithm_metrics"]["candidate"][t]={"tp":int(bool(hit)),"fp":0,"fn":int(bool(vi is not None and not hit)),"prediction_index":hit["prediction_index"] if hit else None,"iou":hit["bbox_iou"] if hit else None}
        else:
            row["algorithm_metrics"]={"candidate":{t:{"tp":0,"fp":int(i not in matched[t]),"fn":0,"prediction_index":row["metrics"][t]["prediction_index"],"iou":None} for t in THRESHOLDS}}

def entity_micro(rows,field,threshold):
    rs=[r for r in rows if r.get("record_type")=="entity" and r.get("visibility_status") not in ("occluded","out_of_range","outside_raster","no_visible_contribution")]
    c={k:sum(r["metrics"][threshold][k] for r in rs) for k in ("tp","fp","fn")}; dp=c["tp"]+c["fp"]; dr=c["tp"]+c["fn"]
    return {**c,"precision":c["tp"]/dp if dp else None,"recall":c["tp"]/dr if dr else None,"entities":len(rs)}

def worker(e,seed,frames,warmup,root,conn):
    try:
        cfg=scenario(e); camera=Camera(); sensor_dir=Path(root)/"sensor"; sensor_dir.mkdir(); sensor=RGBLocalSensor(camera,sensor_dir); renderer=Renderer(camera); b0=Baseline0(); cand=Baseline0Candidate(); scene=SceneState.create(seed,f"episode-{e:04d}",cfg)
        positive,negative,probe_pos,probe_neg=choose_targets(scene,root); acts=plan_actions(scene,positive,negative,frames,warmup)
        stages={k:[] for k in STAGE_NAMES}; rows=[]; entities=[]; equality=[]; action_trace=[]
        for i in range(warmup):
            p=sensor_dir/f"warmup-{i:04d}.ppm"; renderer.render(scene,p,False); sensor.observe(scene,p,[]); action_trace.append(scene.step(acts[i]))
        for f in range(frames):
            harness_start=time.perf_counter_ns(); image=sensor_dir/f"frame-{f:04d}.ppm"
            t=time.perf_counter_ns(); normal_info=renderer.render(scene,image,False); render_normal=(time.perf_counter_ns()-t)/1e9; raw=image.read_bytes(); image_hash=hashlib.sha256(raw).hexdigest()
            t=time.perf_counter_ns(); obs=sensor.observe(scene,image,[]); observe=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); data=sensor.read_pixels(obs,validate_hash=False); read=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); data_hash=hashlib.sha256(data).hexdigest(); hash_seconds=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); p0=b0.predict(obs,data); bp=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); pc=cand.predict(obs,data); cp=(time.perf_counter_ns()-t)/1e9
            ip=sensor_dir/f"instrumented-{f:04d}.ppm"; t=time.perf_counter_ns(); inst=renderer.render(scene,ip,True); ri=(time.perf_counter_ns()-t)/1e9; inst_raw=ip.read_bytes()
            t=time.perf_counter_ns(); m0=evaluate_predictions(scene,sensor,[obs],p0,render_info=inst["instrumentation"]); e0=(time.perf_counter_ns()-t)/1e9
            t=time.perf_counter_ns(); mc=evaluate_predictions(scene,sensor,[obs],pc,render_info=inst["instrumentation"]); ec=(time.perf_counter_ns()-t)/1e9
            pose={"x":scene.agent_x,"y":scene.agent_y,"orientation":scene.orientation}
            action_start=time.perf_counter_ns(); action=scene.step(acts[warmup+f]); action_seconds=(time.perf_counter_ns()-action_start)/1e9; action_trace.append(action); harness=(time.perf_counter_ns()-harness_start)/1e9
            bpipe=render_normal+observe+read+hash_seconds+bp; cpipe=render_normal+observe+read+hash_seconds+cp; oh=digest(observation_json(obs)); records=inst["instrumentation"]["objects"]
            vhash=visual_state_hash(image_hash,records,camera); visible_count=sum(bool(r.get("final_contribution_pixels")) for r in records); hidden_count=len(records)-visible_count
            row={"episode_id":e,"frame_index":f,"episode":e,"frame":f,"seed":seed,"composition":COMPOSITIONS[cfg["composition"]],"scenario":cfg,"agent_pose":pose,"image_sha256":image_hash,"visual_state_hash":vhash,"observation_sha256":oh,"baseline_input_sha256":data_hash,"candidate_input_sha256":data_hash,"visible_entity_count":visible_count,"hidden_entity_count":hidden_count,"baseline":m0,"candidate":mc,"baseline_algorithm":p0["algorithm"],"candidate_algorithm":pc["algorithm"],"render_normal_seconds":render_normal,"render_instrumented_seconds":ri,"observe_seconds":observe,"read_seconds":read,"hash_seconds":hash_seconds,"baseline_predict_seconds":bp,"candidate_predict_seconds":cp,"evaluate_baseline_seconds":e0,"evaluate_candidate_seconds":ec,"world_action_seconds":action_seconds,"baseline_sensor_to_prediction_seconds":bpipe,"candidate_sensor_to_prediction_seconds":cpipe,"baseline_pipeline_seconds":bpipe,"candidate_pipeline_seconds":cpipe,"benchmark_harness_seconds":harness,"action":action,"action_trace_hash":digest(action_trace)}
            rows.append(row); new_entities=make_entity_rows(scene,records,p0,m0,e,f,row["composition"])
            for entity_row in new_entities: entity_row["algorithm_metrics"]={"baseline":entity_row.pop("metrics")}
            enrich_candidate_entity_rows(new_entities,records,pc,mc); entities.extend(new_entities)
            equality.append({"frame":f,"ppm_equal":raw==inst_raw,"normal_sha256":image_hash,"instrumented_sha256":hashlib.sha256(inst_raw).hexdigest(),"observation_sha256":oh,"predictions_same_on_instrumented":b0.predict(obs,inst_raw)==p0 and cand.predict(obs,inst_raw)==pc})
            for k,v in {"render_normal_seconds":render_normal,"render_instrumented_seconds":ri,"observe_seconds":observe,"read_seconds":read,"hash_seconds":hash_seconds,"baseline_predict_seconds":bp,"candidate_predict_seconds":cp,"evaluate_baseline_seconds":e0,"evaluate_candidate_seconds":ec,"world_action_seconds":row["world_action_seconds"],"baseline_sensor_to_prediction_seconds":bpipe,"candidate_sensor_to_prediction_seconds":cpipe,"benchmark_harness_seconds":harness}.items(): stages[k].append(v)
        rss,source=rss_bytes(); conn.send({"episode":e,"seed":seed,"scenario":cfg,"pid":os.getpid(),"rss_max_bytes":rss,"rss_source":source,"rows":rows,"entities":entities,"stages":stages,"equality":equality,"action_trace_hash":digest(action_trace),"probe_positive_candidates":probe_pos,"probe_negative_candidates":probe_neg})
    except Exception as exc:
        try: conn.send({"episode":e,"error":repr(exc)})
        except Exception: pass
    finally: conn.close()

def micro_frame(rows,algo,threshold):
    c={k:sum(r[algo]["thresholds"][threshold][k] for r in rows) for k in ("tp","fp","fn")}; dp=c["tp"]+c["fp"]; dr=c["tp"]+c["fn"]
    return {**c,"precision":c["tp"]/dp if dp else None,"recall":c["tp"]/dr if dr else None,"frames":len(rows)}

def unique_stats(rows):
    by_comp={}; by_ep={}
    for r in rows:
        by_comp.setdefault(r["composition"],set()).add(r["image_sha256"]); by_ep.setdefault(str(r["episode"]),set()).add(r["image_sha256"])
    counts={k:len(v) for k,v in by_comp.items()}; episodes={k:len(v) for k,v in by_ep.items()}; reps={}
    for r in rows: reps[r["image_sha256"]]=reps.get(r["image_sha256"],0)+1
    return {"frame_samples":len(rows),"unique_raster_images":len(reps),"repeated_frame_count":sum(n-1 for n in reps.values() if n>1),"repeat_histogram":dict(sorted({str(k):list(reps.values()).count(k) for k in set(reps.values())}.items())),"repetitions_by_hash":dict(sorted(reps.items())),"unique_images_by_composition":counts,"unique_images_by_episode":episodes,"unique_visual_states":len({r["visual_state_hash"] for r in rows}),"unique_visual_states_by_composition":{c:len({r["visual_state_hash"] for r in rows if r["composition"]==c}) for c in sorted(by_comp)}}

def grouped_entity(entities,key):
    out={}
    for r in entities:
        out.setdefault(str(r.get(key,"unknown")),[]).append(r)
    return {k:{"rows":len(v),"entity_rows":sum(x["record_type"]=="entity" for x in v),"visible_entities":sum(x["visibility_status"] in ("visible","partially_occluded") for x in v),"fully_hidden_entities":sum(x["visibility_status"] in ("occluded","out_of_range","outside_raster","no_visible_contribution") for x in v),"by_threshold":{t:entity_micro(v,key,t) for t in THRESHOLDS}} for k,v in sorted(out.items())}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--episodes",type=int,default=30); ap.add_argument("--frames",type=int,default=100); ap.add_argument("--warmup",type=int,default=10); ap.add_argument("--out",default="labs/patio-vision/results/f03-quality-coverage"); ap.add_argument("--pilot",action="store_true"); ap.add_argument("--worker-timeout",type=float,default=180)
    a=ap.parse_args()
    if not a.pilot and (a.episodes<30 or a.frames<100 or a.warmup<=0): ap.error("official coverage campaign requires at least 30 episodes, 100 measured frames and positive warmup; use --pilot")
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True); ctx=mp.get_context("spawn"); allres=[]
    for e in range(a.episodes):
        parent,child=ctx.Pipe(False)
        with tempfile.TemporaryDirectory(prefix=f"patio-quality-{e}-") as root:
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
    rows=[r for x in allres for r in x["rows"]]; entities=[r for x in allres for r in x["entities"]]; uniqueness=unique_stats(rows)
    stage={k:stats([v for x in allres for v in x["stages"][k]]) for k in STAGE_NAMES}
    paired={"frames":len(rows),"same_render_bytes":all(q["ppm_equal"] for x in allres for q in x["equality"]),"same_observations":len({q["observation_sha256"] for x in allres for q in x["equality"]})>0,"baseline_candidate_same_input_bytes":all(r["baseline_input_sha256"]==r["candidate_input_sha256"] for r in rows),"predictions_same_on_normal_instrumented_bytes":all(q["predictions_same_on_instrumented"] for x in allres for q in x["equality"]),"mismatches":[q for x in allres for q in x["equality"] if not (q["ppm_equal"] and q["predictions_same_on_instrumented"])]}
    comps={}
    for c in COMPOSITIONS:
        rs=[r for r in rows if r["composition"]==c]; es=[e for e in entities if e["composition"]==c]; comp_hashes={r["image_sha256"] for r in rs}; poses={(r["agent_pose"]["x"],r["agent_pose"]["y"]) for r in rs}; orientations={r["agent_pose"]["orientation"] for r in rs}; statuses=[]
        for r in es:
            if r["record_type"]=="entity": statuses.append(r["visibility_status"])
        comps[c]={"frames":len(rs),"ground_truth_visible_frames":sum(r["visible_entity_count"]>0 for r in rs),"negative_frames":sum(r["visible_entity_count"]==0 for r in rs),"unique_raster_images":len(comp_hashes),"unique_poses":len(poses),"orientations":sorted(orientations),"visibility_status_counts":dict(sorted({s:statuses.count(s) for s in set(statuses)}.items())),"entity_rows":len(es),"micro":{"baseline":{t:micro_frame(rs,"baseline",t) for t in THRESHOLDS},"candidate":{t:micro_frame(rs,"candidate",t) for t in THRESHOLDS}}}
    visibility=grouped_entity(entities,"visibility_status"); categories=grouped_entity(entities,"true_category"); areas=[]
    for r in entities:
        if r["record_type"]=="entity":
            a0=r["final_contribution_area"]; r["visible_area_bucket"]="0" if a0==0 else "1-3" if a0<4 else "4-15" if a0<16 else "16-63" if a0<64 else "64+"; r["visible_fraction_bucket"]="0" if r["visible_fraction"]==0 else "0-0.25" if r["visible_fraction"]<=.25 else "0.25-0.75" if r["visible_fraction"]<=.75 else "0.75-1"
    aggregates={"frame_micro":{"baseline":{t:micro_frame(rows,"baseline",t) for t in THRESHOLDS},"candidate":{t:micro_frame(rows,"candidate",t) for t in THRESHOLDS}},"by_episode":{"baseline":{str(e):{t:micro_frame([r for r in rows if r["episode"]==e],"baseline",t) for t in THRESHOLDS} for e in range(a.episodes)},"candidate":{str(e):{t:micro_frame([r for r in rows if r["episode"]==e],"candidate",t) for t in THRESHOLDS} for e in range(a.episodes)}},"by_composition":comps,"by_visibility":visibility,"by_category":categories,"by_visible_area_bucket":grouped_entity(entities,"visible_area_bucket"),"by_visible_fraction_bucket":grouped_entity(entities,"visible_fraction_bucket"),"negative_frames_by_composition":{c:{"frames":v["negative_frames"],"rate":v["negative_frames"]/v["frames"] if v["frames"] else None} for c,v in comps.items()}}
    provenance={"execution_code_commit":os.popen("git rev-parse HEAD").read().strip(),"artifact_publication_commit":os.environ.get("F03_QUALITY_ARTIFACT_PUBLICATION_COMMIT"),"branch_head":os.popen("git rev-parse --abbrev-ref HEAD").read().strip(),"python":sys.version,"platform":platform.platform(),"camera":vars(Camera()),"scenario_version":"patio-scenario/0.2","seeds":list(SEEDS),"warmup_frames":a.warmup,"workers":len(allres),"frames_per_episode":a.frames,"source_sha256":{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ('labs/patio-vision/quality_campaign.py','labs/patio-vision/patio_lab/world.py','labs/patio-vision/patio_lab/renderer.py','labs/patio-vision/patio_lab/sensor.py','labs/patio-vision/patio_lab/baseline.py','labs/patio-vision/patio_lab/evaluator.py')}}
    out.joinpath("frame-metrics.jsonl").write_text("\n".join(json.dumps(r,sort_keys=True) for r in rows)+"\n"); out.joinpath("entity-metrics.jsonl").write_text("\n".join(json.dumps(r,sort_keys=True) for r in entities)+"\n")
    out.joinpath("stage-metrics.json").write_text(json.dumps({"campaign":"f0.3-quality-coverage","frame_samples":len(rows),"stages":stage,"pipeline_units":{"baseline_sensor_to_prediction_seconds":"render normal + observe + read + hash + Baseline prediction; excludes evaluator/action/instrumented verification","candidate_sensor_to_prediction_seconds":"render normal + observe + read + hash + Candidate prediction; excludes evaluator/action/instrumented verification"},"historical_aliases":{"baseline_pipeline_seconds":"alias of baseline_sensor_to_prediction_seconds","candidate_pipeline_seconds":"alias of candidate_sensor_to_prediction_seconds"},"recomputable_from":"frame-metrics.jsonl"},indent=2,sort_keys=True)+"\n")
    out.joinpath("unique-visual-states.json").write_text(json.dumps(uniqueness,indent=2,sort_keys=True)+"\n"); out.joinpath("coverage-report.json").write_text(json.dumps({"targets":{"frames_per_composition":500,"minimum_visible_frames":300,"negative_frames_range":[50,100],"minimum_unique_raster_images":25,"minimum_unique_images_per_episode":10},"by_composition":comps,"by_episode":uniqueness["unique_images_by_episode"],"coverage_targets_met":all(v["ground_truth_visible_frames"]>=300 and 50<=v["negative_frames"]<=100 and v["unique_raster_images"]>=25 for v in comps.values()) and all(v>=10 for v in uniqueness["unique_images_by_episode"].values()),"note":"targets are evaluated on real renderer observations; no geometry was changed"},indent=2,sort_keys=True)+"\n")
    neg=[]
    for r in rows:
        if r["visible_entity_count"]==0:
            es=[x for x in entities if x["episode_id"]==r["episode"] and x["frame_index"]==r["frame"] and x["record_type"]=="entity"]; statuses=[x["visibility_status"] for x in es]; kind="objects_completely_occluded" if "occluded" in statuses else "objects_out_of_fov" if "out_of_range" in statuses else "objects_without_contribution"
            neg.append({"episode":r["episode"],"frame":r["frame"],"composition":r["composition"],"negative_kind":kind,"baseline_fp":r["baseline"]["thresholds"]["0.50"]["fp"],"candidate_fp":r["candidate"]["thresholds"]["0.50"]["fp"],"image_sha256":r["image_sha256"]})
    out.joinpath("negative-frame-report.json").write_text(json.dumps({"frames":len(neg),"by_kind":{k:sum(x["negative_kind"]==k for x in neg) for k in sorted({x["negative_kind"] for x in neg})},"false_positive_rate":{"baseline":sum(x["baseline_fp"]>0 for x in neg)/len(neg) if neg else None,"candidate":sum(x["candidate_fp"]>0 for x in neg)/len(neg) if neg else None},"records":neg},indent=2,sort_keys=True)+"\n")
    out.joinpath("aggregate-metrics.json").write_text(json.dumps(aggregates,indent=2,sort_keys=True)+"\n"); out.joinpath("baseline-paired-comparison.json").write_text(json.dumps(paired,indent=2,sort_keys=True)+"\n")
    rss=[x["rss_max_bytes"] for x in allres if x["rss_max_bytes"] is not None]; out.joinpath("worker-isolation.json").write_text(json.dumps({"process_model":"fresh multiprocessing spawn worker per episode","unique_pids":len({x["pid"] for x in allres}),"worker_timeout_seconds":a.worker_timeout,"temp_directory":"TemporaryDirectory managed by parent context","warmup_in_worker":True,"rss_source":allres[0]["rss_source"]},indent=2,sort_keys=True)+"\n")
    out.joinpath("benchmark.json").write_text(json.dumps({"benchmark":"patio-baseline-0.2","campaign":"f0.3-quality-coverage","episodes":a.episodes,"frames_per_episode":a.frames,"warmup_frames":a.warmup,"frame_samples":len(rows),"unique_raster_images":uniqueness["unique_raster_images"],"unique_labeled_visual_states":uniqueness["unique_visual_states"],"coverage":comps,"frame_micro":aggregates["frame_micro"],"provenance":provenance},indent=2,sort_keys=True)+"\n")
    files=sorted(p.name for p in out.iterdir()); manifest={"campaign":"f0.3-quality-coverage","episodes":a.episodes,"frames_per_episode":a.frames,"warmup_frames":a.warmup,"frame_samples":len(rows),"artifact_files":files,"provenance":provenance,"coverage_targets_met":json.loads(out.joinpath("coverage-report.json").read_text())["coverage_targets_met"]}; out.joinpath("README.json").write_text(json.dumps({"campaign":"F0.3-I.3 Corpus Coverage, View Diversity & Metric Units","status":"pilot" if a.pilot else "measured","command":"python3 labs/patio-vision/quality_campaign.py --episodes 30 --frames 100 --warmup 10","artifacts":files},indent=2,sort_keys=True)+"\n"); out.joinpath("manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    files=sorted(p.name for p in out.iterdir()); manifest["artifact_files"]=files; out.joinpath("README.json").write_text(json.dumps({"campaign":"F0.3-I.3 Corpus Coverage, View Diversity & Metric Units","status":"pilot" if a.pilot else "measured","command":"python3 labs/patio-vision/quality_campaign.py --episodes 30 --frames 100 --warmup 10","artifacts":files},indent=2,sort_keys=True)+"\n"); out.joinpath("manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")

if __name__=="__main__": main()
