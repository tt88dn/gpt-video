"""Separate camera, flight, reflection and evidence failures."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.core import ROOT,bindings,checked,load,sha
from lab.cases import stillwater as gate
from lab.scenes import stillwater as scene
from tools.stillwater_pair import timing


def ideal(b):
    camera,flight = gate.targets(b)
    return [dict(camera=c,source=p,reflected=p.copy(),fan_loss=.012,silhouette_loss=.019)
            for c,p in zip(camera,flight)]


class Tracks(unittest.TestCase):
    def setUp(self):
        self.b = load('stillwater')

    def test_explicit_arc_and_hover(self):
        for key,bad in (('second_launch',151),('second_launch',183),
                        ('rise_px',61),('rise_px',101),('rise_px',72.),('rise_px',True)):
            with self.assertRaisesRegex(ValueError,key):
                checked(dict(self.b,**{key:bad}))
        for t in (152,166,182):
            b = checked(dict(self.b,second_launch=t))
            result = gate.summarize(b,ideal(b))
            self.assertEqual(result['hover_observations'],t-123)
            self.assertEqual(result['camera_pan_tilt_px'],[-299,72])
            self.assertEqual(result['hover_world_range_xy_px'],[0,0])

    def test_two_frame_lag_keeps_endpoints_and_valid_hover(self):
        probes = ideal(self.b)
        self.assertEqual(timing(probes)['measured_lag_frames'],0)
        for i in range(64,88):
            probes[i]['reflected'] = probes[i-2]['source']
        data = gate.diagnostics(self.b,probes)
        self.assertEqual(np.flatnonzero(data['mirror_px']).tolist(),list(range(64,88)))
        self.assertEqual(timing(probes)['measured_lag_frames'],2)
        with self.assertRaisesRegex(ValueError,'mirror_px F64:'):
            gate.summarize(self.b,probes)

    def test_no_lag_estimate_from_stationary_eye(self):
        probes = ideal(self.b)
        for p in probes:
            p['reflected'] = p['source'] = [100,100]
        with self.assertRaisesRegex(ValueError,'unknown: lag'):
            timing(probes)

    def test_one_bad_observation_cannot_be_averaged_away(self):
        for field in ('fan_loss','silhouette_loss'):
            probes = ideal(self.b)
            probes[136][field] = gate.LIMITS[field]+.001
            with self.assertRaisesRegex(ValueError,field+' F136:'):
                gate.summarize(self.b,probes)

    def test_matching_wrong_birds_do_not_pass(self):
        probes = ideal(self.b)
        for key in ('source','reflected'):
            probes[241][key][1] += 7
        self.assertEqual(gate.diagnostics(self.b,probes)['mirror_px'][241],0)
        with self.assertRaisesRegex(ValueError,'flight_px F241:'):
            gate.summarize(self.b,probes)

    def test_reject_incomplete_nonfinite_or_unpinned_evidence(self):
        probes = ideal(self.b)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,probes[:-1])
        probes[99]['fan_loss'] = np.nan
        with self.assertRaisesRegex(ValueError,'unknown: bad silhouette'):
            gate.summarize(self.b,probes)
        gate.backend.cache_clear()
        with patch.object(gate.metadata,'version',return_value='4.0.0.0'):
            with self.assertRaisesRegex(ValueError,'unknown:.*requires'):
                gate.backend()
        gate.backend.cache_clear()


class Features(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('stillwater')
        cls.rgb = np.asarray(scene.draw(74,cls.b))

    def test_seeking_keeps_lake_coordinates_and_eye_alignment(self):
        b = checked(dict(self.b,second_launch=180,rise_px=72))
        probes = ideal(b)
        for f in (180,0,299,74,136,163,180):
            probes[f] = gate.measure(f,b,np.asarray(scene.draw(f,b)))
        gate.summarize(b,probes)
        self.assertTrue(np.array_equal(self.rgb,np.asarray(scene.draw(74,self.b))))

    def test_missing_duplicated_or_conflicting_landmarks_block(self):
        for fault,reason in (('eye','eye absent'),('copy','eye absent'),
                             ('line','broken'),('move','inconsistent'),('lamp','shore jewels')):
            pixels = self.rgb.copy()
            if fault=='eye':
                pixels[770:840,870:950]=0
            elif fault=='copy':
                pixels[100:160,380:440]=self.rgb[173:233,881:941]
            elif fault=='line':
                pixels[490:520,800:860]=0
            elif fault=='move':
                pixels[468:552,240:340]=np.roll(self.rgb[468:552,240:340],4,axis=0)
            else:
                pixels[468:552,240:340]=0
            with self.assertRaisesRegex(ValueError,'unknown: '+reason):
                gate.measure(74,self.b,pixels)

    def test_hidden_wing_cannot_be_inferred_from_eye(self):
        pixels = self.rgb.copy()
        pixels[610:990,528:867] = 0
        with self.assertRaisesRegex(ValueError,'unknown: incomplete bird'):
            gate.measure(74,self.b,pixels)

    def test_global_shift_preserves_pair_but_misses_camera(self):
        probes = ideal(self.b)
        probes[74] = gate.measure(74,self.b,np.roll(self.rgb,6,axis=1))
        self.assertLess(gate.diagnostics(self.b,probes)['mirror_px'][74],.95)
        with self.assertRaisesRegex(ValueError,'camera_px F74:'):
            gate.summarize(self.b,probes)


class RetainedEvidence(unittest.TestCase):
    def test_paired_controls_belong_to_reviewed_master(self):
        folder = ROOT/'evidence/stillwater'
        def read(name):
            return json.loads((folder/name).read_text(encoding='utf8'))
        proof,paired,review = (read(name+'.json') for name in ('proof','paired','review'))
        self.assertEqual(proof['inputs_sha256'],bindings('stillwater'))
        self.assertEqual(review['proof_sha256'],sha(folder/'proof.json'))
        self.assertEqual(review['paired_sha256'],sha(folder/'paired.json'))
        self.assertEqual(paired['comparison_sha256'],sha(folder/'comparison.jpg'))
        self.assertEqual(paired['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(paired['late']['moving']['measured_lag_frames'],2)
        self.assertEqual(paired['late']['misses']['mirror_px'],list(range(64,88)))
        self.assertEqual(paired['feathers']['misses']['mirror_px'],[])
        self.assertEqual(paired['feathers']['misses']['fan_loss'],[136])
        for lost in ('eye','shore'):
            self.assertEqual(paired[lost]['unknown_frames'],[74])
