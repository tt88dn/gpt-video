"""The surface can be wrong even when the vessel and fill area are right."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import seaglass as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.seaglass import draw


def ideal(b):
    centre,rock,roll=gate.planned(b)
    p=np.zeros((300,13))
    p[:,:2]=centre
    p[:,2:5]=[206,206,252]
    p[:,5]=rock+roll
    p[:,6]=p[:,12]=roll
    p[:,7]=505.75
    p[:,9]=50
    return p


class Seaglass(unittest.TestCase):
    def setUp(self):
        self.b=load('seaglass')

    def test_brief_and_missing_dependency(self):
        for v in (0,1,5,'4',4.0,True,None,[4]):
            with self.assertRaisesRegex(ValueError,'bank_deg'):
                checked(dict(self.b,bank_deg=v))
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in [dict(return_value='4.12.0.88'),dict(side_effect=ImportError)]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_reverse_seek_and_both_banks(self):
        for k in (4,-4):
            b=checked(dict(self.b,bank_deg=k))
            p=ideal(b)
            first=draw(75,b)
            for f in reversed(gate.keyframes(b)):
                p[f]=gate.measure(f,b,np.asarray(draw(f,b)))
            self.assertEqual(first.tobytes(),draw(75,b).tobytes())
            self.assertAlmostEqual(p[75,12],-8+k,delta=.1)
            self.assertAlmostEqual(p[75,5]-p[75,6],16,delta=.1)
            self.assertAlmostEqual(p[150,5]-p[150,6],-16,delta=.1)
            self.assertEqual(gate.summarize(b,p)['observed_bottles'],300)
            with self.assertRaisesRegex(ValueError,'roll_deg F'):
                gate.summarize(dict(b,bank_deg=-k),p)

    def test_measured_angle_not_inferred_from_either_brief(self):
        rgb=np.asarray(draw(75,self.b))
        p=gate.measure(75,self.b,rgb)
        np.testing.assert_array_equal(p,gate.measure(190,dict(self.b,bank_deg=-4),rgb))
        # A six-pixel horizontal roll of the entire picture is not a new tilt.
        q=gate.measure(75,self.b,np.roll(rgb,6,axis=1))
        np.testing.assert_allclose(q[0]-p[0],6,atol=.02)
        np.testing.assert_allclose(q[[5,6,12]],p[[5,6,12]],atol=.01)

    def test_level_compares_to_measured_horizon_not_screen_or_plan(self):
        p=ideal(self.b)
        p[75,12]=0
        with self.assertRaisesRegex(ValueError,'level_deg F75:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[75,6]+=.07
        p[75,12]-=.21
        with self.assertRaisesRegex(ValueError,'level_deg F75:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[75,6]+=.05
        p[75,12]+=.05
        self.assertEqual(gate.summarize(self.b,p)['maxima']['level_deg'],0)

    def test_one_wrong_diameter_with_unchanged_ends_and_area(self):
        p=ideal(self.b)
        rgb=np.array(draw(150,self.b))
        before=gate.measure(150,self.b,rgb)
        rgb[424:496,772:1148]=rgb[424:496,772:1148][:,::-1].copy()
        p[150]=gate.measure(150,self.b,rgb)
        np.testing.assert_array_equal(before[:10],p[150,:10])
        self.assertAlmostEqual(p[150,5],p[150,12],delta=.1)
        with self.assertRaisesRegex(ValueError,'level_deg F150:'):
            gate.summarize(self.b,p)
        steps=gate.errors(self.b,p)['level_step_deg']
        self.assertEqual(np.flatnonzero(steps>.3).tolist(),[150,151])

    def test_missing_evidence_is_not_filled_in(self):
        rgb=np.array(draw(150,self.b))
        for x,y,key in [(925,210,'neck'),(758,460,'bottle'),(145,392,'horizon'),
                        (1745,616,'horizon'),(960,460,'surface'),(865,550,'fill')]:
            q=rgb.copy()
            q[y-14:y+14,x-14:x+14]=0
            with self.subTest(key=key,x=x),self.assertRaisesRegex(ValueError,'unknown: '+key):
                gate.measure(150,self.b,q)
        q=rgb.copy()
        q[184:236,1054:1106]=q[184:236,899:951]
        with self.assertRaisesRegex(ValueError,'unknown: neck'):
            gate.measure(150,self.b,q)

    def test_surface_shape_and_total_fill_are_separate(self):
        rgb=np.array(draw(150,self.b))
        p=ideal(self.b)
        q=rgb.copy()
        q[354:380,967:995]=[16,90,155]
        p[150]=gate.measure(150,self.b,q)
        self.assertAlmostEqual(p[150,12],8,delta=.08)
        with self.assertRaisesRegex(ValueError,'fill_pp F150:'):
            gate.summarize(self.b,p)
        q=rgb.copy()
        q[428:492,965:969]=np.roll(q[428:492,965:969],3,axis=0)
        q[428:435,965:969]=rgb[428:435,965:969]
        p[150]=gate.measure(150,self.b,q)
        with self.assertRaisesRegex(ValueError,'surface_residual_px F150:'):
            gate.summarize(self.b,p)

    def test_local_limits_and_hidden_jumps(self):
        for col,key in [(0,'centre_px'),(2,'rim_px'),(3,'rim_px'),(4,'neck_length_px'),
                        (5,'rock_deg'),(6,'roll_deg'),(7,'horizon_px'),(8,'horizon_residual_px'),
                        (10,'offset_px'),(11,'surface_residual_px')]:
            p=ideal(self.b)
            p[105,col]+=2.
            with self.assertRaisesRegex(ValueError,key+' F105:'):
                gate.summarize(self.b,p)
        for col,jump,key in [(0,.6,'centre_step_px'),(5,.2,'neck_step_deg'),(12,.2,'level_step_deg')]:
            p=ideal(self.b)
            p[81:83,col]+=[jump,-jump]
            with self.assertRaisesRegex(ValueError,key+' F82:'):
                gate.summarize(self.b,p)

    def test_malformed_readings(self):
        p=ideal(self.b)
        for q in [p[:-1],p[:,1:],np.full_like(p,np.nan),p.tolist()[:-1]+[None]]:
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)
        for col,v in [(2,0),(3,-2),(4,-10),(8,-1),(9,-1),(9,101),(11,-1)]:
            q=p.copy()
            q[93,col]=v
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)


class Evidence(unittest.TestCase):
    def test_level_only_same_rim_horizon_and_area(self):
        folder=ROOT/'evidence/seaglass'
        def read(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('seaglass'))
        self.assertEqual(sha(folder/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(folder/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        bad=pair['lock']
        frames=list(range(148,153))
        self.assertEqual(bad['status'],'reject')
        self.assertEqual(bad['changed_frames'],frames)
        expected={k:[] for k in gate.LIMITS}
        expected.update(level_deg=frames,level_step_deg=[148,153])
        self.assertEqual(bad['misses'],expected)
        for key in ['first_rgb_sha256','last_rgb_sha256']:
            self.assertEqual(bad[key],pair['original'][key])
        for field in ['identical_bottles','identical_horizons','identical_fill_areas']:
            self.assertEqual(bad[field],300)
        self.assertLess(bad['maximum_changed_pixel_radius_px'],195)
        self.assertLess(bad['max_to_cork_deg'],.1)
        for name in ['surface','horizon']:
            self.assertEqual(pair[name]['unknown_frames'],[150])
            self.assertEqual(pair[name]['status'],'unknown')
        alt=pair['alternate']
        self.assertTrue(alt['rejected_under_original'].startswith('roll_deg F'))
        self.assertTrue(alt['negative_control']['reason'].startswith('level_deg F148:'))
        for m in (proof['picture']['measurements'],alt['measurements']):
            self.assertEqual(m['observed_bottles'],300)
            self.assertEqual(m['surface_columns_per_frame'],335)
            for k,limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k],limit)
