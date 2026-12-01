#!/usr/bin/env python3
"""Offline benchmark harness. Evaluator time is reported separately."""
import argparse, json, statistics, tempfile, time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from patio_lab.runner import ExperimentRunner
from patio_lab.renderer import Camera

def percentile(xs,q):
    if not xs:return 0.0
    ys=sorted(xs); p=(len(ys)-1)*q; lo=int(p); hi=min(lo+1,len(ys)-1); return ys[lo]+(ys[hi]-ys[lo])*(p-lo)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--seeds',default='7,11,19'); ap.add_argument('--frames',type=int,default=10); ap.add_argument('--out',default='runs/benchmark')
    a=ap.parse_args(); out=Path(a.out); out.mkdir(parents=True,exist_ok=True); rows=[]
    for seed in [int(x) for x in a.seeds.split(',')]:
        with tempfile.TemporaryDirectory() as d:
            t=time.perf_counter(); manifest,summary=ExperimentRunner(seed,d,camera=Camera()).run(a.frames); wall=time.perf_counter()-t
            rows.append({'seed':seed,'frames':a.frames,'wall_seconds':wall,'render_p50':summary['latency_render_p50'],'render_p95':summary['latency_render_p95'],'perception_p50':summary['latency_perception_p50'],'perception_p95':summary['latency_perception_p95'],'cpu_render_seconds':summary['cpu_render_seconds'],'cpu_perception_seconds':summary['cpu_perception_seconds'],'rss_max_bytes':summary['rss_max_bytes'],'observation_bytes':summary['observation_bytes'],'precision':summary['precision'],'recall':summary['recall'],'mean_iou':summary['mean_iou'],'render_seconds':summary['render_seconds'],'perception_seconds':summary['perception_seconds'],'evaluator_seconds':summary['evaluator_seconds']})
    aggregate={'benchmark':'patio-baseline-0.2','contract':'patio-vision/0.2','seeds':[r['seed'] for r in rows],'frames':a.frames,'rows':rows,'aggregate':{k:{'median':statistics.median(r[k] for r in rows),'p95':percentile([r[k] for r in rows],.95)} for k in ('render_p95','perception_p95','rss_max_bytes','precision','recall','mean_iou')}}
    (out/'benchmark.json').write_text(json.dumps(aggregate,indent=2,sort_keys=True)+'\n'); print(json.dumps(aggregate,indent=2,sort_keys=True))
if __name__=='__main__': main()
