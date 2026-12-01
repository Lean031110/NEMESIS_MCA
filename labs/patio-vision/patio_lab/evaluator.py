"""Ground-truth evaluator. It is never imported by the agent adapter."""
import json, time
from pathlib import Path

def bbox_iou(a,b):
    ax,ay,aw,ah=a; bx,by,bw,bh=b; x1=max(ax,bx); y1=max(ay,by); x2=min(ax+aw,bx+bw); y2=min(ay+ah,by+bh)
    inter=max(0,x2-x1)*max(0,y2-y1); union=aw*ah+bw*bh-inter
    return inter/union if union else 0.0

def evaluate_visibility(scene, sensor):
    return {o.object_id:sensor.visibility(scene,o) for o in scene.objects}

def evaluate_predictions(scene, sensor, observations, predictions):
    # Ground truth is transformed into camera-space boxes only inside evaluator.
    truth=[]
    for o in scene.objects:
        status=sensor.visibility(scene,o)
        if status in ("visible","partially-occluded"):
            x,y=sensor.camera.world_to_screen(scene,o.x,o.y); truth.append((o.object_id,(x,y,o.width*sensor.camera.scale,o.height*sensor.camera.scale),status))
    preds=predictions.get("regions",[]); used=set(); matches=[]
    for t in truth:
        best=(-1,None)
        for i,p in enumerate(preds):
            if i not in used:
                score=bbox_iou(t[1],p["bbox"])
                if score>best[0]: best=(score,i)
        if best[0]>=0.1: used.add(best[1]); matches.append(best[0])
    tp=len(matches); fp=max(0,len(preds)-tp); fn=max(0,len(truth)-tp)
    return {"precision":tp/(tp+fp) if tp+fp else 1.0,"recall":tp/(tp+fn) if tp+fn else 1.0,"mean_iou":sum(matches)/len(matches) if matches else 0.0,"tp":tp,"fp":fp,"fn":fn,"visibility":evaluate_visibility(scene,sensor)}

def evaluate_run(scene, sensor, observations, predictions, render_seconds=0.0, perception_seconds=0.0, frame_metrics=None, evaluator_seconds=0.0):
    """Aggregate frame-local evaluation; never compare frame zero with final truth."""
    start=time.perf_counter()
    if frame_metrics is None:
        frame_metrics=[evaluate_predictions(scene,sensor,observations,predictions)]
    tp=sum(m["tp"] for m in frame_metrics); fp=sum(m["fp"] for m in frame_metrics); fn=sum(m["fn"] for m in frame_metrics)
    ious=[m["mean_iou"] for m in frame_metrics if m["tp"]]
    metrics={"precision":tp/(tp+fp) if tp+fp else 1.0,"recall":tp/(tp+fn) if tp+fn else 1.0,"mean_iou":sum(ious)/len(ious) if ious else 0.0,"tp":tp,"fp":fp,"fn":fn,"frames":len(observations),"frame_metrics":frame_metrics,"render_seconds":render_seconds,"perception_seconds":perception_seconds,"evaluator_seconds":evaluator_seconds or time.perf_counter()-start,"limitations":["Baseline 0 no identifica clases; matching usa geometría del evaluador; tracking aún no está implementado."]}
    return metrics

def write_summary(out_dir, summary): Path(out_dir,"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
