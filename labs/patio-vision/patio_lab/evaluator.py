"""Ground-truth evaluator kept outside the agent channel."""
import itertools, json, time
from pathlib import Path

def bbox_iou(a,b):
    ax,ay,aw,ah=a; bx,by,bw,bh=b
    x1=max(ax,bx); y1=max(ay,by); x2=min(ax+aw,bx+bw); y2=min(ay+ah,by+bh)
    inter=max(0,x2-x1)*max(0,y2-y1); union=aw*ah+bw*bh-inter
    return inter/union if union else 0.0

def visible_bbox(scene, sensor, obj):
    cells=sensor.visible_cells(scene,obj)
    if not cells: return None
    points=[]
    for x,y in cells:
        sx,sy=sensor.camera.world_to_screen(scene,x,y)
        points.extend(((sx,sy),(sx+sensor.camera.scale-1,sy+sensor.camera.scale-1)))
    minx=max(0,min(p[0] for p in points)); miny=max(0,min(p[1] for p in points))
    maxx=min(sensor.camera.width-1,max(p[0] for p in points)); maxy=min(sensor.camera.height-1,max(p[1] for p in points))
    if maxx<minx or maxy<miny: return None
    return (minx,miny,maxx-minx+1,maxy-miny+1)

def evaluate_visibility(scene, sensor):
    return {o.object_id:sensor.visibility(scene,o) for o in scene.objects}

def _cell_components(cells):
    remaining=set(cells); count=0
    while remaining:
        count+=1; stack=[remaining.pop()]
        while stack:
            x,y=stack.pop()
            for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if p in remaining: remaining.remove(p); stack.append(p)
    return count

def _pixel_bbox(pixels):
    if not pixels: return None
    xs=[p[0] for p in pixels]; ys=[p[1] for p in pixels]
    return (min(xs),min(ys),max(xs)-min(xs)+1,max(ys)-min(ys)+1)

def mask_iou(a,b):
    sa,sb=set(tuple(p) for p in a),set(tuple(p) for p in b)
    union=sa|sb
    return len(sa&sb)/len(union) if union else 0.0

def diagnose_errors(scene, sensor, predictions, threshold=0.50, render_info=None):
    """Evaluator-only attribution; never serialized into sensor observations."""
    preds=predictions.get("regions",[]); truth=[]; by_id={r["object_id"]:r for r in (render_info or {}).get("objects",[])}
    for obj in scene.objects:
        record=by_id.get(obj.object_id); pixels=record.get("final_contribution_pixels",[]) if record else []
        box=_pixel_bbox(pixels) if record else visible_bbox(scene,sensor,obj)
        if box is not None: truth.append((obj,pixels,box,sensor.visibility(scene,obj),record))
    matches=global_matches([(o.object_id,b,status) for o,pixels,b,status,record in truth],preds,threshold)
    by_truth={ti:(pi,score) for score,ti,pi in matches}; rows=[]
    for ti,(obj,pixels,box,status,record) in enumerate(truth):
        match=by_truth.get(ti); pi,score=match if match else (None,0.0)
        reasons=[]
        if not match: reasons.append("false-negative")
        fragmented=None
        if fragmented: reasons.append("fragmentation")
        if status=="partially-occluded": reasons.append("partial-occlusion")
        if obj.alpha<255: reasons.append("transparency")
        if len(pixels)<4: reasons.append("small-visible-area")
        cropped=box[0]==0 or box[1]==0 or box[0]+box[2]>=sensor.camera.width or box[1]+box[3]>=sensor.camera.height
        if cropped: reasons.append("camera-crop")
        fusion=None
        if fusion: reasons.append("fusion")
        rows.append({"object_id":obj.object_id,"category":obj.kind,"mask_reference":record.get("object_id") if record else None,"total_silhouette_px":len(record.get("silhouette_pixels",[])) if record else None,"visible_area_px":len(pixels),"visible_fraction":len(pixels)/len(record.get("silhouette_pixels",[])) if record and record.get("silhouette_pixels") else None,"visibility":status,"reference_bbox":box,"prediction_index":pi,"iou":score,"correspondence":"TP" if match else "FN","false_negative":not bool(match),"fragmentation":fragmented,"fusion":fusion,"fusion_fragmentation_status":"unknown_no_prediction_masks","camera_crop":cropped,"transparency":obj.alpha<255,"size_insufficient":len(pixels)<4,"background_confusion":None,"causes":reasons})
    matched_predictions={pi for score,ti,pi in matches}
    pred_rows=[{"prediction_id":i,"bbox":p.get("bbox"),"area_px":p.get("area_px"),"entity_index":next((ti for score,ti,pi in matches if pi==i),None),"iou":next((score for score,ti,pi in matches if pi==i),None),"correspondence":"TP" if i in matched_predictions else "FP","fragmentation":None,"fusion":None,"evaluation_status":"matched" if i in matched_predictions else "unmatched"} for i,p in enumerate(preds)]
    return {"entities":rows,"predictions":pred_rows}

def global_matches(truth, preds, threshold):
    candidates=[]
    for ti,t in enumerate(truth):
        for pi,p in enumerate(preds):
            score=bbox_iou(t[1],p["bbox"])
            if score >= threshold: candidates.append((score,ti,pi))
    best=[]
    def search(pos, used_t, used_p, chosen):
        nonlocal best
        if len(chosen)>len(best) or (len(chosen)==len(best) and sum(x[0] for x in chosen)>sum(x[0] for x in best)): best=list(chosen)
        for i in range(pos,len(candidates)):
            score,ti,pi=candidates[i]
            if ti not in used_t and pi not in used_p:
                search(i+1,used_t|{ti},used_p|{pi},chosen+[(score,ti,pi)])
    search(0,set(),set(),[])
    return sorted(best,reverse=True)

def evaluate_predictions(scene, sensor, observations, predictions, render_info=None):
    truth=[]
    records={r["object_id"]:r for r in (render_info or {}).get("objects",[])}
    for o in scene.objects:
        status=sensor.visibility(scene,o); box=_pixel_bbox(records[o.object_id].get("final_contribution_pixels",[])) if o.object_id in records else visible_bbox(scene,sensor,o)
        if box is not None: truth.append((o.object_id,box,status,records.get(o.object_id,{}).get("final_contribution_pixels",[])))
    preds=predictions.get("regions",[])
    by_threshold={}
    for threshold in (0.50,0.75):
        matches=global_matches(truth,preds,threshold); tp=len(matches); fp=len(preds)-tp; fn=len(truth)-tp
        mask_values=[mask_iou(truth[ti][3],preds[pi].get("pixels",[])) for _,ti,pi in matches if truth[ti][3] and preds[pi].get("pixels")]
        by_threshold[f"{threshold:.2f}"]={"precision":tp/(tp+fp) if tp+fp else None,"recall":tp/(tp+fn) if tp+fn else None,"tp":tp,"fp":fp,"fn":fn,"status":"empty_frame" if not truth and not preds else ("no_visible_ground_truth" if not truth else ("no_predictions" if not preds else "valid")),"mean_iou":sum(m[0] for m in matches)/tp if tp else None,"mask_iou":sum(mask_values)/len(mask_values) if mask_values else None,"mask_iou_reason":None if mask_values else "missing ground-truth or prediction mask","matches":[{"bbox_iou":m[0],"mask_iou":mask_iou(truth[m[1]][3],preds[m[2]].get("pixels",[])) if truth[m[1]][3] and preds[m[2]].get("pixels") else None,"truth_index":m[1],"prediction_index":m[2]} for m in matches]}
    primary=by_threshold["0.50"]
    condition={}
    for status in ("visible","partially-occluded","occluded","out-of-range"):
        subset=[t for t in truth if t[2]==status]
        condition[status]={"truth":len(subset),"note":"visible boxes only; occluded/out-of-range have no visible target"}
    diagnostics=diagnose_errors(scene,sensor,predictions,render_info=render_info)
    return {"precision":primary["precision"],"recall":primary["recall"],"mean_iou":primary["mean_iou"],"tp":primary["tp"],"fp":primary["fp"],"fn":primary["fn"],"thresholds":by_threshold,"visibility":evaluate_visibility(scene,sensor),"coverage":len(truth)/len(scene.objects) if scene.objects else 0.0,"coverage_definition":"fraction of world entities with a visible raster box in this frame","abstentions":len(predictions.get("abstentions",[])),"conditions":condition,"error_diagnostics":diagnostics}

def evaluate_run(scene, sensor, observations, predictions, render_seconds=0.0, perception_seconds=0.0, frame_metrics=None, evaluator_seconds=0.0):
    start=time.perf_counter()
    if frame_metrics is None: frame_metrics=[evaluate_predictions(scene,sensor,observations,predictions)]
    tp=sum(m["tp"] for m in frame_metrics); fp=sum(m["fp"] for m in frame_metrics); fn=sum(m["fn"] for m in frame_metrics)
    ious=[m["mean_iou"] for m in frame_metrics if m.get("mean_iou") is not None]
    diagnostics=[m.get("error_diagnostics",{}) for m in frame_metrics]
    metrics={"precision":tp/(tp+fp) if tp+fp else None,"recall":tp/(tp+fn) if tp+fn else None,"mean_iou":sum(ious)/len(ious) if ious else None,"tp":tp,"fp":fp,"fn":fn,"frames":len(observations),"frame_metrics":frame_metrics,"error_diagnostics":diagnostics,"render_seconds":render_seconds,"perception_seconds":perception_seconds,"evaluator_seconds":evaluator_seconds or time.perf_counter()-start,"limitations":["Baseline 0 no identifica clases; métricas son detección de regiones; tracking aún no está implementado."]}
    return metrics

def write_summary(out_dir, summary): Path(out_dir,"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
