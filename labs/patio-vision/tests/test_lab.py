import hashlib, json, tempfile, unittest, subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parents[1]))
from patio_lab.world import SceneState, ObjectState
from patio_lab.renderer import Camera, Renderer
from patio_lab.sensor import RGBLocalSensor, validate_observation
from patio_lab.runner import ExperimentRunner
from patio_lab.baseline import Baseline0, Baseline0Candidate, read_ppm
from patio_lab.evaluator import global_matches

class PatioLabTests(unittest.TestCase):
    def run_one(self, seed=7, frames=2, camera=None, actions=None):
        d=tempfile.TemporaryDirectory(); runner=ExperimentRunner(seed,d.name,camera=camera); manifest,summary=runner.run(frames,actions=actions); return d,runner,manifest,summary
    def test_same_seed_same_truth_and_actions(self):
        a,b=SceneState.create(11),SceneState.create(11); actions=[{"type":"move","dx":1,"dy":0},{"type":"look","orientation":"S"},{"type":"wait"}]
        for x in actions: self.assertEqual(a.step(x),b.step(x))
        self.assertEqual(a.truth_hash(),b.truth_hash())
    def test_contract_has_pixels_but_no_privileged_data(self):
        d,r,_,_=self.run_one(frames=1); self.addCleanup(d.cleanup)
        row=json.loads(Path(d.name,'sensor','observations.jsonl').read_text()); self.assertEqual(row['contract'],'patio-vision/0.2')
        for forbidden in ('seed','truth_hash','objects','object_id','global_x','global_y'): self.assertNotIn(forbidden,json.dumps(row))
        data=r.sensor.read_pixels(row); self.assertEqual(len(data),96*64*3+len(b'P6\n96 64\n255\n')); validate_observation(row)
        self.assertTrue(Path(d.name,'private','manifest.json').exists()); self.assertFalse(Path(d.name,'sensor','manifest.json').exists())
    def test_replay_images_observations_hashes_are_stable(self):
        a,_,_,_=self.run_one(7,2); b,_,_,_=self.run_one(7,2); self.addCleanup(a.cleanup); self.addCleanup(b.cleanup)
        for name in ('frame-0000.ppm','frame-0001.ppm'): self.assertEqual(Path(a.name,'sensor',name).read_bytes(),Path(b.name,'sensor',name).read_bytes(),name)
        self.assertEqual(Path(a.name,'sensor','observations.jsonl').read_bytes(),Path(b.name,'sensor','observations.jsonl').read_bytes())
    def test_camera_radius_orientation_and_fov_change_pixels(self):
        a,_,_,_=self.run_one(7,1,Camera(radius=2)); b,_,_,_=self.run_one(7,1,Camera(radius=8)); c,_,_,_=self.run_one(7,1,Camera(radius=8,fov=360)); self.addCleanup(a.cleanup); self.addCleanup(b.cleanup); self.addCleanup(c.cleanup)
        self.assertNotEqual(Path(a.name,'sensor','frame-0000.ppm').read_bytes(),Path(b.name,'sensor','frame-0000.ppm').read_bytes())
        self.assertNotEqual(Path(b.name,'sensor','frame-0000.ppm').read_bytes(),Path(c.name,'sensor','frame-0000.ppm').read_bytes())
    def test_baseline_consumes_bytes_and_geometry(self):
        d,r,_,summary=self.run_one(7,1); self.addCleanup(d.cleanup); obs=json.loads(Path(d.name,'sensor','observations.jsonl').read_text()); data=r.sensor.read_pixels(obs); pred=Baseline0().predict(obs,data)
        self.assertGreaterEqual(len(pred['regions']),1); self.assertTrue(all('bbox' in x and 'centroid' in x and 'shape' in x for x in pred['regions'])); self.assertIn('precision',summary)
        with self.assertRaises(TypeError): Baseline0().predict(obs,Path(d.name,'sensor','frame-0000.ppm'))
    def test_hash_corruption_contract_and_ppm_fail(self):
        d,r,_,_=self.run_one(7,1); self.addCleanup(d.cleanup); obs=json.loads(Path(d.name,'sensor','observations.jsonl').read_text()); data=r.sensor.read_pixels(obs)
        bad=dict(obs); bad['image_sha256']='0'*64
        with self.assertRaises(ValueError): r.sensor.read_pixels(bad)
        with self.assertRaises(ValueError): Baseline0().predict(bad,data)
        with self.assertRaises(ValueError): validate_observation({'contract':'patio-vision/0.1'})
        with self.assertRaises(ValueError): read_ppm(b'bad')
    def test_sensor_rejects_absolute_and_traversal_references(self):
        d,r,_,_=self.run_one(7,1); self.addCleanup(d.cleanup); obs=json.loads(Path(d.name,'sensor','observations.jsonl').read_text())
        for ref in ('/etc/passwd','../private/manifest.json','sensor/../private/manifest.json'):
            bad=dict(obs); bad['image_ref']=ref
            with self.assertRaises(ValueError): r.sensor.read_pixels(bad)
    def test_visibility_reference_scenes_are_exact(self):
        cam=Camera(radius=20,fov=360); sensor=RGBLocalSensor(cam,tempfile.mkdtemp())
        visible=ObjectState('v','box',4,3,'red',1,1,False,True); scene=SceneState(1,'e',0,3,3,'E',[visible]); self.assertEqual(sensor.visibility(scene,visible),'visible')
        far=ObjectState('far','box',10,3,'red',1,1,False,True); self.assertEqual(RGBLocalSensor(Camera(radius=2,fov=360),tempfile.mkdtemp()).visibility(scene,far),'out-of-range')
        partial=ObjectState('target','box',4,1,'red',2,2,False,True); blocker=ObjectState('blocker','box',3,2,'blue',1,1,False,True); scene=SceneState(1,'e',0,3,3,'E',[blocker,partial]); self.assertEqual(sensor.visibility(scene,partial),'partially-occluded')
    def test_wall_and_opaque_box_block_without_self_occlusion(self):
        sensor=RGBLocalSensor(Camera(radius=20,fov=360),tempfile.mkdtemp())
        wall_target=ObjectState('behind-wall','box',13,3,'red',1,1,False,True); scene=SceneState(1,'e',0,3,3,'E',[wall_target]); self.assertEqual(sensor.visibility(scene,wall_target),'occluded')
        blocker=ObjectState('blocker','box',4,3,'blue',1,1,False,True); target=ObjectState('target','box',5,3,'red',1,1,False,True); scene=SceneState(1,'e',0,3,3,'E',[blocker,target]); self.assertEqual(sensor.visibility(scene,target),'occluded')
        own=ObjectState('own','box',4,3,'red',2,1,False,True); scene=SceneState(1,'e',0,3,3,'E',[own]); self.assertEqual(sensor.visibility(scene,own),'visible')
    def test_renderer_entity_masks_transparency_and_layers(self):
        scene=SceneState(1,'e',0,3,3,'E',[ObjectState('cup','cup',4,3,'red',2,2,False,False,128),ObjectState('box','box',5,3,'blue',1,1,False,True)])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,'x.ppm'); Renderer(Camera(radius=20,fov=360)).render(scene,p); w,h,raw=read_ppm(p.read_bytes()); self.assertEqual((w,h),(96,64)); self.assertGreater(len(set(raw)),3)
    def test_renderer_pixels_respect_wall_box_and_partial_visibility(self):
        cam=Camera(radius=20,fov=360)
        with tempfile.TemporaryDirectory() as d:
            wall_scene=SceneState(1,'e',0,3,3,'E',[ObjectState('behind','box',13,3,'red',1,1,False,True)])
            p=Path(d,'wall.ppm'); Renderer(cam).render(wall_scene,p); _,_,raw=read_ppm(p.read_bytes()); self.assertNotIn(bytes((210,60,60)),raw)
            box_scene=SceneState(1,'e',0,3,3,'E',[ObjectState('block','box',4,3,'blue',1,1,False,True),ObjectState('behind','box',5,3,'red',1,1,False,True)])
            p=Path(d,'box.ppm'); Renderer(cam).render(box_scene,p); _,_,raw=read_ppm(p.read_bytes()); self.assertNotIn(bytes((210,60,60)),raw); self.assertIn(bytes((60,90,210)),raw)
            partial_scene=SceneState(1,'e',0,3,3,'E',[ObjectState('block','box',3,2,'blue',1,1,False,True),ObjectState('target','box',4,1,'red',2,2,False,True)])
            p=Path(d,'partial.ppm'); Renderer(cam).render(partial_scene,p); _,_,raw=read_ppm(p.read_bytes()); self.assertIn(bytes((210,60,60)),raw); self.assertIn(bytes((60,90,210)),raw)
    def test_look_and_invalid_action_are_explicit(self):
        d,_,_,_=self.run_one(7,2,actions=[{'type':'look','orientation':'N'},{'type':'bad'}]); self.addCleanup(d.cleanup); events=[json.loads(x) for x in Path(d.name,'private','events.jsonl').read_text().splitlines()]; self.assertTrue(events[0]['accepted']); self.assertFalse(events[1]['accepted'])
    def test_evaluator_has_visible_boxes_global_thresholds_and_conditions(self):
        d,_,_,summary=self.run_one(7,2); self.addCleanup(d.cleanup); frame=summary['frame_metrics'][0]; self.assertEqual(set(frame['thresholds']),{'0.50','0.75'}); self.assertIn('conditions',frame); self.assertIn('coverage',frame)
    def test_resource_metrics_separate_and_portable_marker(self):
        d,_,_,summary=self.run_one(7,3); self.addCleanup(d.cleanup); self.assertGreaterEqual(summary['rss_max_bytes'],0); self.assertIn('cpu_render_seconds',summary); self.assertIn('cpu_perception_seconds',summary); self.assertNotEqual(summary['perception_seconds'],summary['evaluator_seconds'])
    def test_global_matching_prefers_maximum_cardinality(self):
        truth=[('a',(0,0,10,10),'visible'),('b',(10,0,10,10),'visible')]
        preds=[{'bbox':(0,0,10,10)},{'bbox':(10,0,10,10)}]
        self.assertEqual(len(global_matches(truth,preds,0.50)),2)
    def test_contract_rejects_bad_hash_types_and_camera(self):
        d,_,_,_=self.run_one(7,1); self.addCleanup(d.cleanup); obs=json.loads(Path(d.name,'sensor','observations.jsonl').read_text())
        bad=dict(obs); bad['image_sha256']='g'*64
        with self.assertRaises(ValueError): validate_observation(bad)
        bad=dict(obs); bad['camera']=dict(obs['camera']); bad['camera']['fov']=0
        with self.assertRaises(ValueError): validate_observation(bad)
    def test_shared_colors_and_id_swap_do_not_change_raster(self):
        a=SceneState.create(7); b=SceneState.create(7); self.assertLess(len({o.color for o in a.objects}),len(a.objects)); b.objects=[ObjectState('swapped-'+str(i),o.kind,o.x,o.y,o.color,o.width,o.height,o.movable,o.opaque,o.alpha) for i,o in enumerate(a.objects)]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); cam=Camera(); Renderer(cam).render(a,p/'a.ppm'); Renderer(cam).render(b,p/'b.ppm'); self.assertEqual((p/'a.ppm').read_bytes(),(p/'b.ppm').read_bytes())

    def test_f02_compositions_and_parameter_hash_invariants(self):
        layouts={SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':c}).layout_hash() for c in range(6)}
        self.assertEqual(len(layouts),6)
        self.assertEqual(SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':2}).layout_hash(),SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':2}).layout_hash())
        geometry=SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':5})
        color=SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':5,'color_variant':1})
        moved=SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':5,'position_variant':1})
        self.assertEqual(geometry.layout_hash(),color.layout_hash()); self.assertNotEqual(geometry.layout_hash(),moved.layout_hash())
        self.assertTrue(SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':'overlap'}).collisions())
        with self.assertRaises(ValueError): SceneState(1,'e',0,3,3,'E',[ObjectState('a','box',4,3,'red',1,1,False,True),ObjectState('b','box',4,3,'blue',1,1,False,True)]).validate_layout()

    def test_f02_candidate_and_private_error_diagnostics(self):
        d,r,_,summary=self.run_one(frames=1); self.addCleanup(d.cleanup)
        obs=json.loads(Path(d.name,'sensor','observations.jsonl').read_text()); data=r.sensor.read_pixels(obs)
        candidate=Baseline0Candidate().predict(obs,data); self.assertEqual(candidate['image_sha256'],obs['image_sha256'])
        self.assertTrue(summary['error_diagnostics']); self.assertIn('coverage_definition',summary['frame_metrics'][0])
        self.assertNotIn('error_diagnostics',Path(d.name,'sensor','observations.jsonl').read_text())

    def test_f03_hashes_and_raster_instrumentation_are_independent(self):
        base=SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':5})
        pose=SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':5,'agent_variant':1,'variant':2})
        color=SceneState.create(101,scenario={'version':'patio-scenario/0.2','composition':5,'color_variant':1})
        self.assertEqual(base.object_geometry_hash(),pose.object_geometry_hash()); self.assertEqual(base.object_geometry_hash(),color.object_geometry_hash()); self.assertNotEqual(base.agent_pose_hash(),pose.agent_pose_hash())
        with tempfile.TemporaryDirectory() as d:
            plain=Path(d,'plain.ppm'); inst=Path(d,'inst.ppm'); cam=Camera(radius=20,fov=360); a=Renderer(cam).render(base,plain); b=Renderer(cam).render(base,inst,instrument=True)
            self.assertEqual(plain.read_bytes(),inst.read_bytes()); self.assertEqual(hashlib.sha256(plain.read_bytes()).hexdigest(),hashlib.sha256(inst.read_bytes()).hexdigest()); self.assertTrue(b['instrumentation']['objects']); self.assertIn('render_raster_seconds',a)

    def test_f03_empty_frame_is_not_perfect_and_has_prediction_rows(self):
        from patio_lab.evaluator import evaluate_predictions
        scene=SceneState(1,'empty',0,3,3,'E',[]); sensor=RGBLocalSensor(Camera(radius=2),tempfile.mkdtemp()); result=evaluate_predictions(scene,sensor,[],{'regions':[]})
        self.assertIsNone(result['precision']); self.assertIsNone(result['recall']); self.assertEqual(result['thresholds']['0.50']['status'],'empty_frame'); self.assertEqual(result['error_diagnostics']['predictions'],[])
        d,r,_,summary=self.run_one(frames=1); self.addCleanup(d.cleanup); self.assertIn('predictions',summary['frame_metrics'][0]['error_diagnostics'])

    def test_f031_alpha_final_contribution_and_agent_coverage(self):
        transparent=SceneState(1,'alpha',0,3,3,'E',[ObjectState('far','box',4,3,'red',1,1,False,False,128),ObjectState('near','box',4,3,'blue',1,1,False,False,128)])
        covered=SceneState(1,'agent',0,4,3,'E',[ObjectState('covered','box',4,3,'red',1,1,False,True)])
        with tempfile.TemporaryDirectory() as d:
            r=Renderer(Camera(radius=20,fov=360)); info=r.render(transparent,Path(d,'a.ppm'),instrument=True)['instrumentation']['objects']
            far=next(x for x in info if x['object_id']=='far'); near=next(x for x in info if x['object_id']=='near')
            self.assertAlmostEqual(next(iter(far['contribution_weights'].values())),(128/255)*(1-128/255),places=8)
            self.assertAlmostEqual(next(iter(near['contribution_weights'].values())),128/255,places=8)
            covered_info=r.render(covered,Path(d,'b.ppm'),instrument=True)['instrumentation']['objects'][0]
            self.assertEqual(covered_info['written_pixels'].__len__(),16); self.assertEqual(covered_info['final_contribution_pixels'],[])

    def test_f032_exact_opaque_partial_transparent_tie_and_raster_equality(self):
        cam=Camera(radius=20,fov=360)
        cases=[
            SceneState(1,'opaque',0,3,3,'E',[ObjectState('far','box',4,3,'red',1,1,False,True),ObjectState('near','box',4,3,'blue',1,1,False,True)]),
            SceneState(1,'partial',0,3,3,'E',[ObjectState('left','box',4,4,'red',2,1,False,True),ObjectState('right','box',5,4,'blue',1,1,False,True)]),
            SceneState(1,'transparent',0,3,3,'E',[ObjectState('far','box',4,3,'red',1,1,False,False,128),ObjectState('near','box',4,3,'blue',1,1,False,False,128)]),
            SceneState(1,'transparent-covered',0,3,3,'E',[ObjectState('transparent','box',5,3,'red',2,2,False,False,128),ObjectState('opaque','box',4,3,'blue',2,2,False,True)]),
            SceneState(1,'agent',0,4,3,'E',[ObjectState('covered','box',4,3,'red',1,1,False,True)]),
            SceneState(1,'tie',0,3,3,'E',[ObjectState('a','box',4,3,'red',1,1,False,True),ObjectState('b','box',4,3,'blue',1,1,False,True)])]
        with tempfile.TemporaryDirectory() as d:
            r=Renderer(cam)
            for i,scene in enumerate(cases):
                plain=Path(d,f'{i}-plain.ppm'); inst=Path(d,f'{i}-inst.ppm'); a=r.render(scene,plain); b=r.render(scene,inst,True)
                self.assertEqual(plain.read_bytes(),inst.read_bytes())
                records={x['object_id']:x for x in b['instrumentation']['objects']}
                if scene.episode_id=='opaque': self.assertEqual(records['far']['final_contribution_pixels'],[])
                if scene.episode_id=='partial':
                    expected_left={(x,y) for y in range(36,40) for x in range(52,60)}
                    expected_right={(x,y) for y in range(40,44) for x in range(52,56)}
                    self.assertEqual(set(map(tuple,records['left']['final_contribution_pixels'])),expected_left)
                    self.assertEqual(set(map(tuple,records['right']['final_contribution_pixels'])),expected_right)
                if scene.episode_id=='transparent':
                    self.assertAlmostEqual(next(iter(records['far']['contribution_weights'].values())),(128/255)*(1-128/255),places=8)
                if scene.episode_id=='transparent-covered':
                    self.assertEqual(records['transparent']['written_pixels'],[])
                    self.assertEqual(records['transparent']['final_contribution_pixels'],[])
                    self.assertEqual(len(records['opaque']['final_contribution_pixels']),64)
                if scene.episode_id=='agent': self.assertEqual(records['covered']['final_contribution_pixels'],[])
                if scene.episode_id=='tie':
                    c=r.render(scene,Path(d,'tie-repeat.ppm'),True); self.assertEqual(b['instrumentation']['draw_order'],c['instrumentation']['draw_order'])

    def test_f032_percentile_and_pilot_artifact_reconstruction(self):
        from patio_lab.runner import percentile
        self.assertEqual(percentile([1.0,2.0,3.0,4.0,5.0],.95),4.8)
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable,str(Path(__file__).parents[1]/'closure_campaign.py'),'--pilot','--episodes','1','--frames','2','--warmup','1','--out',d],check=True,capture_output=True,text=True)
            rows=[json.loads(x) for x in Path(d,'frame-metrics.jsonl').read_text().splitlines()]
            stage=json.loads(Path(d,'stage-metrics.json').read_text())['stages']['baseline_pipeline_seconds']
            self.assertEqual(stage['samples'],2); self.assertAlmostEqual(stage['p95'],percentile([r['baseline_pipeline_seconds'] for r in rows],.95))
            self.assertEqual(json.loads(Path(d,'baseline-paired-comparison.json').read_text())['frames'],2)

if __name__=='__main__': unittest.main()
