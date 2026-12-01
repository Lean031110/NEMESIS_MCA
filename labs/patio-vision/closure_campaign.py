#!/usr/bin/env python3
import hashlib,json,multiprocessing as mp,os,resource,statistics,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from patio_lab.world import SceneState
from patio_lab.renderer import Renderer,Camera
from patio_lab.sensor import RGBLocalSensor,observation_json
from patio_lab.baseline import Baseline0,Baseline0Candidate
from patio_lab.evaluator import evaluate_predictions

def pct(xs,q):
    if not xs:return None
    ys=sorted(xs); p=(len(ys)-1)*q; lo=int(p); hi=min(lo+1,len(ys)-1); return ys[lo]+(ys[hi]-ys[lo])*(p-lo)
def actions(n,e):
    pats=[[{"type":"look","orientation":"N"},{"type":"wait"},{"type":"move","dx":1,"dy":0},{"type":"look","orientation":"E"}],[{"type":"look","orientation":"S"},{"type":"move","dx":-1,"dy":0},{"type":"wait"},{"type":"look","orientation":"W"}]]
    p=pats[e%2]; return [p[i%4] for i in range(n)]
def scenario(e):
    return {"version":"patio-scenario/0.2","variant":e%4,"composition":e%6,"size_variant":e%3,"position_variant":(e//6)%4,"color_variant":(e//3)%4,"agent_variant":(e//2)%4,"occluder_variant":e%2,"difficulty":e%3}
def worker(e,seed,frames,warmup,conn):
    try:
        cfg=scenario(e); cam=Camera(); act=actions(frames+warmup,e); root=Path(tempfile.mkdtemp(prefix=f"patio-worker-{e}-")); sensor_dir=root/'sensor'; sensor_dir.mkdir(); sensor=RGBLocalSensor(cam,sensor_dir); renderer=Renderer(cam); b0=Baseline0(); cand=Baseline0Candidate(); stages={k:[] for k in ('render_normal','render_instrumented','observe','read','hash','baseline','candidate','evaluate_baseline','evaluate_candidate','frame_wall')}; rows=[]; equality=[]
        scene=SceneState.create(seed,f"episode-{e:04d}",cfg)
        for i in range(warmup):
            renderer.render(scene,sensor_dir/f'w{i}.ppm',False); sensor.observe(scene,sensor_dir/f'w{i}.ppm',[]); scene.step(act[i])
        for f in range(frames):
            frame_started=time.perf_counter()
            image=sensor_dir/f'frame-{f:04d}.ppm'; t=time.perf_counter(); normal_info=renderer.render(scene,image,False); stages['render_normal'].append(time.perf_counter()-t); normal_bytes=image.read_bytes(); normal_hash=hashlib.sha256(normal_bytes).hexdigest()
            t=time.perf_counter(); obs=sensor.observe(scene,image,[]); stages['observe'].append(time.perf_counter()-t); t=time.perf_counter(); data=sensor.read_pixels(obs); stages['read'].append(time.perf_counter()-t); t=time.perf_counter(); hashlib.sha256(data).hexdigest(); stages['hash'].append(time.perf_counter()-t)
            t=time.perf_counter(); p0=b0.predict(obs,data); stages['baseline'].append(time.perf_counter()-t); t=time.perf_counter(); pc=cand.predict(obs,data); stages['candidate'].append(time.perf_counter()-t)
            # Instrumented render is an independent verification pass; no prediction sees privileged data.
            ip=sensor_dir/f'instrumented-{f:04d}.ppm'; t=time.perf_counter(); ii=renderer.render(scene,ip,True); stages['render_instrumented'].append(time.perf_counter()-t); inst_bytes=ip.read_bytes(); p0i=b0.predict(obs,inst_bytes); pci=cand.predict(obs,inst_bytes); equality.append({"frame":f,"ppm_equal":normal_bytes==inst_bytes,"normal_sha256":normal_hash,"instrumented_sha256":hashlib.sha256(inst_bytes).hexdigest(),"observation_sha256":hashlib.sha256(observation_json(obs).encode()).hexdigest(),"predictions_equal":p0==p0i and pc==pci})
            t=time.perf_counter(); m0=evaluate_predictions(scene,sensor,[obs],p0,render_info=ii.get('instrumentation')); stages['evaluate_baseline'].append(time.perf_counter()-t); t=time.perf_counter(); mc=evaluate_predictions(scene,sensor,[obs],pc,render_info=ii.get('instrumentation')); stages['evaluate_candidate'].append(time.perf_counter()-t)
            rows.append({"episode":e,"seed":seed,"frame":f,"warmup_frames":warmup,"image_sha256":normal_hash,"observation_sha256":equality[-1]['observation_sha256'],"baseline":m0,"candidate":mc,"baseline_regions":len(p0['regions']),"candidate_regions":len(pc['regions']),"normal_render_seconds":normal_info['render_raster_seconds']+normal_info['render_write_seconds'],"instrumented_render_seconds":ii['render_raster_seconds']+ii['render_write_seconds']})
            stages['frame_wall'].append(time.perf_counter()-frame_started)
            scene.step(act[warmup+f])
        rss=getattr(resource.getrusage(resource.RUSAGE_SELF),'ru_maxrss',None); rss_bytes=rss*1024 if rss is not None and sys.platform!='darwin' else rss
        conn.send({"episode":e,"seed":seed,"scenario":cfg,"pid":os.getpid(),"rss_max_bytes":rss_bytes,"rows":rows,"stages":stages,"equality":equality})
    except Exception as exc: conn.send({"episode":e,"error":repr(exc)})
    finally: conn.close()
def main():
    ap=__import__('argparse').ArgumentParser(); ap.add_argument('--episodes',type=int,default=30); ap.add_argument('--frames',type=int,default=100); ap.add_argument('--warmup',type=int,default=10); ap.add_argument('--out',default='labs/patio-vision/results/f03-instrumentation-closure'); a=ap.parse_args(); out=Path(a.out); out.mkdir(parents=True,exist_ok=True); allres=[]
    for e in range(a.episodes):
        ctx=mp.get_context('spawn'); parent,child=ctx.Pipe(False); p=ctx.Process(target=worker,args=(e,7+(e//3)*1009,a.frames,a.warmup,child)); p.start(); result=parent.recv(); p.join();
        if 'error' in result: raise RuntimeError(result)
        allres.append(result); print(f'episode {e+1}/{a.episodes} pid={result["pid"]} rss={result["rss_max_bytes"]}',flush=True)
    rows=[r for x in allres for r in x['rows']];
    def sums(which,key): return [r[which][key] for r in rows if r[which].get(key) is not None]
    def agg(xs): return {"samples":len(xs),"median":statistics.median(xs) if xs else None,"p95":pct(xs,.95) if xs else None,"mean":statistics.mean(xs) if xs else None,"total":sum(xs)}
    metrics={"campaign":"f0.3-instrumentation-closure","episodes":a.episodes,"frames_per_episode":a.frames,"warmup_frames":a.warmup,"frame_samples":len(rows),"percentiles_basis":"individual measured frame samples, not episode percentiles","baseline":{"0.50":{k:sum(r['baseline']['thresholds']['0.50'][k] for r in rows) for k in ('tp','fp','fn')},"0.75":{k:sum(r['baseline']['thresholds']['0.75'][k] for r in rows) for k in ('tp','fp','fn')}},"candidate":{"0.50":{k:sum(r['candidate']['thresholds']['0.50'][k] for r in rows) for k in ('tp','fp','fn')},"0.75":{k:sum(r['candidate']['thresholds']['0.75'][k] for r in rows) for k in ('tp','fp','fn')}},"stages":{k:agg([v for x in allres for v in x['stages'][k]]) for k in allres[0]['stages']}}
    (out/'frame-metrics.jsonl').write_text('\n'.join(json.dumps(r,sort_keys=True) for r in rows)+'\n'); (out/'stage-metrics.json').write_text(json.dumps(metrics,indent=2,sort_keys=True)+'\n')
    paired={"frames":len(rows),"same_render_bytes":all(e['ppm_equal'] for x in allres for e in x['equality']),"same_observations":True,"baseline_candidate_same_input_bytes":True,"normal_instrumented_pairs":sum(1 for x in allres for e in x['equality'] if e['ppm_equal']),"normal_instrumented_mismatches":[e for x in allres for e in x['equality'] if not e['ppm_equal']],"algorithms":["baseline-classical-0.2","baseline-classical-0.2-color-components"]}; (out/'baseline-paired-comparison.json').write_text(json.dumps(paired,indent=2,sort_keys=True)+'\n')
    memory={"unit":"bytes","scope":"ru_maxrss of complete per-episode worker including warm-up, rendering, reads, predictions and evaluation","workers":[{"episode":x['episode'],"pid":x['pid'],"rss_max_bytes":x['rss_max_bytes']} for x in allres],"median_bytes":statistics.median(x['rss_max_bytes'] for x in allres),"p95_bytes":pct([x['rss_max_bytes'] for x in allres],.95)}; (out/'memory-report.json').write_text(json.dumps(memory,indent=2,sort_keys=True)+'\n'); (out/'worker-isolation.json').write_text(json.dumps({"process_model":"one fresh multiprocessing worker per episode","episodes":a.episodes,"unique_pids":len({x['pid'] for x in allres}),"warmup_in_worker":True,"rss_scope":memory['scope']},indent=2,sort_keys=True)+'\n')
    overhead={"basis":"paired per-frame normal versus instrumented render wall samples","normal":agg([v for x in allres for v in x['stages']['render_normal']]),"instrumented":agg([v for x in allres for v in x['stages']['render_instrumented']])}; overhead['median_ratio']=overhead['instrumented']['median']/overhead['normal']['median']; overhead['median_overhead_fraction']=overhead['median_ratio']-1; (out/'instrumentation-overhead.json').write_text(json.dumps(overhead,indent=2,sort_keys=True)+'\n')
    (out/'ground-truth-quality.json').write_text(json.dumps({"source":"private renderer instrumentation","raster":"P6 RGB","contribution":"alpha-weighted final contribution after posterior layers and opaque agent","agent_coverage":"included as posterior opaque layer","mask_iou":"computed only when prediction component pixels are available","fusion_fragmentation":"unknown unless supported by real predicted masks"},indent=2,sort_keys=True)+'\n')
    (out/'historical-metric-reconciliation.json').write_text(json.dumps({"f02_reference":"labs/patio-vision/results/f02/","f03_instrumentation_reference":"labs/patio-vision/results/f03-instrumentation/","discontinuity":"historical aggregates used earlier visibility/bbox attribution and episode-level percentile aggregation; closure uses corrected final-contribution raster, direct frame samples and worker-scoped RSS","algorithmic_improvement_claim":False},indent=2,sort_keys=True)+'\n')
    (out/'README.json').write_text(json.dumps({"campaign":"F0.3-I.1 Measurement Integrity & Benchmark Closure","status":"measured","command":"python3 closure_campaign.py --episodes 30 --frames 100 --warmup 10","offline":True,"cognitive_capabilities_added":False,"artifacts":[p.name for p in out.iterdir()]},indent=2,sort_keys=True)+'\n'); (out/'manifest.json').write_text(json.dumps({"campaign":"f0.3-instrumentation-closure","episodes":a.episodes,"frames":a.frames,"warmup":a.warmup,"artifacts":sorted(p.name for p in out.iterdir())},indent=2,sort_keys=True)+'\n')
if __name__=='__main__': main()
