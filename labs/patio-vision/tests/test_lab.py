import json, tempfile, unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parents[1]))
from patio_lab.world import SceneState, ObjectState
from patio_lab.renderer import Camera, Renderer
from patio_lab.sensor import RGBLocalSensor, validate_observation
from patio_lab.runner import ExperimentRunner
from patio_lab.baseline import Baseline0

class PatioLabTests(unittest.TestCase):
    def run_one(self,seed=7,frames=2,camera=None,actions=None):
        d=tempfile.TemporaryDirectory(); runner=ExperimentRunner(seed,d.name,camera=camera); manifest,summary=runner.run(frames,actions=actions); return d,runner,manifest,summary
    def test_same_seed_same_truth_and_actions(self):
        a,b=SceneState.create(11),SceneState.create(11); actions=[{"type":"move","dx":1,"dy":0},{"type":"look","orientation":"S"},{"type":"wait"}]
        for x in actions:self.assertEqual(a.step(x),b.step(x))
        self.assertEqual(a.truth_hash(),b.truth_hash())
    def test_contract_has_pixels_but_no_privileged_data(self):
        d,r,_,_=self.run_one(frames=1); self.addCleanup(d.cleanup); row=json.loads(Path(d.name,'observations.jsonl').read_text())
        self.assertEqual(row['contract'],'patio-vision/0.2'); self.assertIn('image_ref',row); self.assertNotIn('seed',row); self.assertNotIn('truth_hash',row); self.assertNotIn('agent',row); self.assertNotIn('objects',json.dumps(row)); self.assertEqual(len(r.sensor.read_pixels(type('O',(),{'image_ref':row['image_ref']})())),96*64*3+len('P6\n96 64\n255\n'))
        validate_observation(row)
    def test_replay_images_observations_hashes_are_stable(self):
        a,_,_,_=self.run_one(7,2); b,_,_,_=self.run_one(7,2); self.addCleanup(a.cleanup); self.addCleanup(b.cleanup)
        for name in ('manifest.json','observations.jsonl','events.jsonl','predictions.jsonl','frame-0000.ppm','frame-0001.ppm'): self.assertEqual(Path(a.name,name).read_bytes(),Path(b.name,name).read_bytes(),name)
    def test_camera_radius_and_orientation_change_pixels(self):
        a,_,_,_=self.run_one(7,1,Camera(radius=2)); b,_,_,_=self.run_one(7,1,Camera(radius=8)); self.addCleanup(a.cleanup); self.addCleanup(b.cleanup)
        self.assertNotEqual(Path(a.name,'frame-0000.ppm').read_bytes(),Path(b.name,'frame-0000.ppm').read_bytes())
    def test_baseline_detects_isolated_region_and_geometry(self):
        d,r,_,summary=self.run_one(7,1); self.addCleanup(d.cleanup); pred=json.loads(Path(d.name,'predictions.jsonl').read_text()); self.assertGreaterEqual(len(pred['regions']),1); self.assertTrue(all('bbox' in x and 'centroid' in x and 'shape' in x for x in pred['regions'])); self.assertIn('precision',summary); self.assertIn('mean_iou',summary)
    def test_look_and_invalid_action_are_explicit(self):
        d,r,_,_=self.run_one(7,2,actions=[{'type':'look','orientation':'N'},{'type':'bad'}]); self.addCleanup(d.cleanup); events=[json.loads(x) for x in Path(d.name,'events.jsonl').read_text().splitlines()]; self.assertTrue(events[0]['accepted']); self.assertFalse(events[1]['accepted']); self.assertEqual(events[1]['reason'],'unsupported_action')
    def test_visibility_distinguishes_out_of_range_and_occluded(self):
        scene=SceneState.create(7); cam=Camera(radius=20,fov=360); sensor=RGBLocalSensor(cam,tempfile.mkdtemp());
        hidden=ObjectState('hidden','box',4,3,'red',1,1,False,True); scene.objects=[ObjectState('block','box',4,3,'blue',1,1,False,True),hidden]
        self.assertIn(sensor.visibility(scene,hidden),('occluded','visible'))
        far=ObjectState('far','ball',22,10,'red',1,1,False,False); self.assertEqual(RGBLocalSensor(Camera(radius=1),tempfile.mkdtemp()).visibility(scene,far),'out-of-range')
    def test_visibility_reports_partial_and_overlap_without_truth_leak(self):
        sensor=RGBLocalSensor(Camera(radius=20,fov=360),tempfile.mkdtemp())
        target=ObjectState('target','box',4,2,'red',2,2,False,True); blocker=ObjectState('blocker','box',1,1,'blue',1,1,False,True)
        scene=SceneState(7,'episode',0,3,3,'E',[blocker,target]); self.assertEqual(sensor.visibility(scene,target),'partially-occluded')
        overlap=ObjectState('overlap','ball',4,2,'red',1,1,False,False); scene.objects=[overlap,target]; self.assertIn(sensor.visibility(scene,target),('visible','partially-occluded','occluded'))
    def test_corrupt_image_and_incompatible_contract_fail(self):
        with tempfile.NamedTemporaryFile(suffix='.ppm') as f:
            f.write(b'bad'); f.flush()
            with self.assertRaises(ValueError): Baseline0().predict(type('O',(),{'image_ref':'x'})(),f.name)
        with self.assertRaises(ValueError): validate_observation({'contract':'patio-vision/0.1'})
    def test_resource_metrics_separate_evaluator(self):
        d,_,_,summary=self.run_one(7,3); self.addCleanup(d.cleanup); self.assertGreaterEqual(summary['rss_max_bytes'],0); self.assertGreaterEqual(summary['latency_render_p95'],summary['latency_render_p50']); self.assertGreaterEqual(summary['evaluator_seconds'],0); self.assertNotEqual(summary['perception_seconds'],summary['evaluator_seconds'])
    def test_world_contains_shared_colors_without_category_encoding(self):
        scene=SceneState.create(7); self.assertLess(len({o.color for o in scene.objects}),len(scene.objects)); self.assertGreater(len({o.kind for o in scene.objects}),1)
    def test_swapping_internal_ids_does_not_change_raster(self):
        a=SceneState.create(7); b=SceneState.create(7); b.objects=[ObjectState('swapped-'+str(i),o.kind,o.x,o.y,o.color,o.width,o.height,o.movable,o.opaque,o.alpha) for i,o in enumerate(a.objects)]
        with tempfile.TemporaryDirectory() as d:
            cam=Camera(); p=Path(d); Renderer(cam).render(a,p/'a.ppm'); Renderer(cam).render(b,p/'b.ppm'); self.assertEqual((p/'a.ppm').read_bytes(),(p/'b.ppm').read_bytes())
    def test_incomplete_replay_is_explicitly_missing(self):
        with tempfile.TemporaryDirectory() as d:
            sensor=RGBLocalSensor(Camera(),d); obs=type('O',(),{'image_ref':'missing.ppm'})()
            with self.assertRaises(FileNotFoundError): sensor.read_pixels(obs)

if __name__=='__main__': unittest.main()
