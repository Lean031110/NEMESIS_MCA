#!/usr/bin/env python3
"""Offline benchmark: historical pilot or diverse F0.1 campaign."""
import argparse, json, statistics, tempfile, time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from patio_lab.runner import ExperimentRunner
from patio_lab.renderer import Camera
from patio_lab.world import SceneState

def percentile(xs,q):
    if not xs:return 0.0
    ys=sorted(xs); p=(len(ys)-1)*q; lo=int(p); hi=min(lo+1,len(ys)-1); return ys[lo]+(ys[hi]-ys[lo])*(p-lo)

def actions_for(frames, episode):
    seq=[]
    patterns=[[{"type":"look","orientation":"N"},{"type":"wait"},{"type":"move","dx":1,"dy":0},{"type":"look","orientation":"E"}],
              [{"type":"look","orientation":"S"},{"type":"move","dx":-1,"dy":0},{"type":"wait"},{"type":"look","orientation":"W"}]]
    pattern=patterns[episode%len(patterns)]
    return [pattern[i%len(pattern)] for i in range(frames)]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--campaign',choices=('pilot','f01'),default='pilot'); ap.add_argument('--seeds',default='7,11,19'); ap.add_argument('--frames',type=int); ap.add_argument('--episodes',type=int); ap.add_argument('--warmup',type=int); ap.add_argument('--out',default='runs/benchmark')
    a=ap.parse_args()
    if a.campaign=='f01':
        frames=a.frames or 100; episodes=a.episodes or 30; warmup=a.warmup if a.warmup is not None else 10
        if episodes<30 or frames<100 or warmup<=0: ap.error('campaign f01 requires at least 30 episodes, 100 frames and positive warmup')
    else:
        frames=a.frames or 5; episodes=a.episodes or 0; warmup=a.warmup or 0
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    seeds=[int(x) for x in a.seeds.split(',') if x.strip()]; episodes=episodes or len(seeds); rows=[]
    for episode in range(episodes):
        seed=seeds[episode%len(seeds)] + (episode//len(seeds))*1009
        scenario={"version":"patio-scenario/0.2","variant":episode%4,"composition":episode%6,"size_variant":episode%3,"position_variant":(episode//6)%4,"color_variant":(episode//3)%4,"agent_variant":(episode//2)%4,"occluder_variant":episode%2,"difficulty":episode%3}
        with tempfile.TemporaryDirectory() as d:
            if warmup:
                ExperimentRunner(seed,Path(d)/'warmup',episode_id=f'episode-warmup-{episode}',camera=Camera(),scenario=scenario).run(warmup,actions=actions_for(warmup,episode),evaluate=False)
            measured=Path(d)/'measured'; t=time.perf_counter(); manifest,summary=ExperimentRunner(seed,measured,episode_id=f'episode-{episode:04d}',camera=Camera(),scenario=scenario).run(frames,actions=actions_for(frames,episode)); wall=time.perf_counter()-t
            causes={}
            for diagnostic in summary.get('error_diagnostics',[]):
                for cause in diagnostic.get('causes',[]): causes[cause]=causes.get(cause,0)+1
            rows.append({'episode':episode,'seed':seed,'scenario':scenario,'composition_name':SceneState.COMPOSITIONS[scenario['composition']],'layout_hash':manifest['layout_hash'],'appearance_hash':manifest['appearance_hash'],'error_causes':causes,'frames':frames,'wall_seconds':wall,'render_p50':summary['latency_render_p50'],'render_p95':summary['latency_render_p95'],'perception_p50':summary['latency_perception_p50'],'perception_p95':summary['latency_perception_p95'],'render_fps':summary['render_fps'],'pipeline_fps':summary['pipeline_fps'],'cpu_render_seconds':summary['cpu_render_seconds'],'cpu_perception_seconds':summary['cpu_perception_seconds'],'rss_max_bytes':summary['rss_max_bytes'],'observation_bytes':summary['observation_bytes'],'precision':summary['precision'],'recall':summary['recall'],'mean_iou':summary['mean_iou'],'render_seconds':summary['render_seconds'],'perception_seconds':summary['perception_seconds'],'evaluator_seconds':summary['evaluator_seconds']})
    numeric=('render_p95','perception_p95','render_fps','pipeline_fps','cpu_render_seconds','cpu_perception_seconds','rss_max_bytes','precision','recall','mean_iou','evaluator_seconds')
    aggregate={'benchmark':'patio-baseline-0.2','contract':'patio-vision/0.2','campaign':'f0.3-instrumentation' if a.campaign=='f01' else 'historical-pilot','episodes':episodes,'frames_per_episode':frames,'warmup_frames':warmup,'seeds':seeds,'unique_layouts':len({r['layout_hash'] for r in rows}),'rows':rows,'aggregate':{k:{'median':statistics.median(r[k] for r in rows if r[k] is not None),'p95':percentile([r[k] for r in rows if r[k] is not None],.95)} for k in numeric}}
    (out/'benchmark.json').write_text(json.dumps(aggregate,indent=2,sort_keys=True)+'\n'); print(json.dumps(aggregate,indent=2,sort_keys=True))
if __name__=='__main__': main()
