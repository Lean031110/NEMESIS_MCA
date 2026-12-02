import sys, tempfile, types, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from patio_lab.world import SceneState
from quality_campaign import (
    COMPOSITIONS, SEEDS, scenario, rss_bytes, entity_status, visual_state_hash,
    path_to, plan_actions, micro_frame, choose_targets
)

class QualityCampaignTests(unittest.TestCase):
    def test_thirty_scenarios_are_valid_and_five_per_composition(self):
        counts={c:0 for c in COMPOSITIONS}
        for e in range(30):
            cfg=scenario(e); scene=SceneState.create(SEEDS[e%len(SEEDS)], f'e{e}', cfg)
            counts[scene.COMPOSITIONS[cfg['composition']]]+=1
        self.assertEqual(counts, {c:5 for c in COMPOSITIONS})

    def test_scenario_overlap_avoids_only_invalid_inherited_size_parameter(self):
        self.assertEqual(scenario(16)['composition'],3)
        self.assertEqual(scenario(16)['size_variant'],0)
        self.assertEqual(scenario(16)['version'],'patio-scenario/0.2')

    def test_walk_path_is_deterministic_and_reaches_target(self):
        scene=SceneState.create(101, scenario=scenario(0))
        start=(scene.agent_x,scene.agent_y); target=(15,5)
        first=path_to(scene,start,target); second=path_to(scene,start,target)
        self.assertEqual(first,second)
        if first:
            self.assertEqual(first[-1],target)

    def test_plan_actions_is_deterministic(self):
        scene=SceneState.create(101, scenario=scenario(0))
        with tempfile.TemporaryDirectory() as d:
            pos,neg,_,_=choose_targets(scene,d)
            self.assertEqual(plan_actions(scene,pos,neg,30,10),plan_actions(scene,pos,neg,30,10))

    def test_overlap_has_real_positive_and_negative_views(self):
        scene=SceneState.create(101, scenario={'version':'patio-scenario/0.2','composition':'overlap'})
        with tempfile.TemporaryDirectory() as d:
            pos,neg,_,_=choose_targets(scene,d)
            self.assertGreaterEqual(len(pos),8); self.assertGreaterEqual(len(neg),1)
            self.assertTrue(any(c['visible']>0 for c in pos)); self.assertTrue(all(c['visible']==0 for c in neg))

    def test_visual_state_hash_ignores_internal_entity_order(self):
        records=[{'object_id':'b','category':'box','silhouette_pixels':[[1,1]],'final_contribution_pixels':[[1,1]]},{'object_id':'a','category':'ball','silhouette_pixels':[[2,2]],'final_contribution_pixels':[]}]
        camera=types.SimpleNamespace(width=96,height=64,radius=6,fov=90,scale=4)
        self.assertEqual(visual_state_hash('image',records,camera),visual_state_hash('image',list(reversed(records)),camera))

    def test_entity_status_distinguishes_required_visibility_states(self):
        base={'silhouette_pixels':[[0,0],[1,0]],'final_contribution_pixels':[]}
        self.assertEqual(entity_status({**base,'clipped_pixels':[[0,0],[1,0]]}),'outside_raster')
        self.assertEqual(entity_status({**base,'fov_or_range_pixels':[[0,0],[1,0]]}),'out_of_range')
        self.assertEqual(entity_status({**base,'wall_blocked_pixels':[[0,0]]}),'occluded')
        self.assertEqual(entity_status({**base}),'no_visible_contribution')
        self.assertEqual(entity_status({'silhouette_pixels':[[0,0],[1,0]],'final_contribution_pixels':[[0,0]],'opaque_blocked_pixels':[]}),'partially_occluded')

    def test_micro_metrics_use_tp_fp_fn_not_mean_ratios(self):
        rows=[{'baseline':{'thresholds':{'0.50':{'tp':1,'fp':0,'fn':1}}}},{'baseline':{'thresholds':{'0.50':{'tp':0,'fp':1,'fn':0}}}}]
        out=micro_frame(rows,'baseline','0.50')
        self.assertEqual((out['tp'],out['fp'],out['fn']),(1,1,1))
        self.assertAlmostEqual(out['precision'],.5); self.assertAlmostEqual(out['recall'],.5)

    def test_rss_linux_kib_is_converted_to_bytes(self):
        mod=types.SimpleNamespace(RUSAGE_SELF=1,getrusage=lambda _:types.SimpleNamespace(ru_maxrss=7))
        value,source=rss_bytes('linux',mod)
        self.assertEqual(value,7168); self.assertIn('KiB',source)

    def test_rss_macos_is_already_bytes(self):
        mod=types.SimpleNamespace(RUSAGE_SELF=1,getrusage=lambda _:types.SimpleNamespace(ru_maxrss=7000))
        value,source=rss_bytes('darwin',mod)
        self.assertEqual(value,7000); self.assertIn('bytes',source)

    def test_rss_unsupported_platform_is_null(self):
        mod=types.SimpleNamespace(RUSAGE_SELF=1,getrusage=lambda _:types.SimpleNamespace(ru_maxrss=7000))
        value,source=rss_bytes('win32',mod)
        self.assertIsNone(value); self.assertIn('unsupported',source)

    def test_rss_missing_resource_is_null(self):
        import quality_campaign
        original=quality_campaign.resource
        try:
            quality_campaign.resource=None
            value,source=rss_bytes('linux')
        finally:
            quality_campaign.resource=original
        self.assertIsNone(value); self.assertEqual(source,'unavailable')

    def test_action_trace_contains_accepted_and_rejected_world_events(self):
        scene=SceneState.create(101, scenario=scenario(0))
        accepted=scene.step({'type':'wait'}); rejected=scene.step({'type':'move','dx':2,'dy':0})
        self.assertTrue(accepted['accepted']); self.assertFalse(rejected['accepted'])

    def test_camera_pose_variation_is_present_in_planned_targets(self):
        scene=SceneState.create(101, scenario=scenario(0))
        with tempfile.TemporaryDirectory() as d:
            pos,_,_,_=choose_targets(scene,d)
            self.assertGreaterEqual(len({p['pose'][2] for p in pos}),2)

if __name__=='__main__': unittest.main()
