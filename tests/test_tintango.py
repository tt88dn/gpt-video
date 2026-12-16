"""An uncovered checker and two correct outlines cannot certify the blend between them."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import tintango as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.tintango import draw


class Tintango(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('tintango')
        cls.alt = checked(dict(cls.b,front='lagoon'))
        cls.f = np.asarray(draw(75,cls.b))
        cls.back = np.asarray(draw(75,cls.alt))
        cls.folder = ROOT/'evidence/tintango'
        cls.proof,cls.pair,cls.review = [
            json.loads((cls.folder/(file+'.json')).read_text())
            for file in ('proof','paired','review')]
        cls.p = np.array([gate.measure(f,cls.b,np.asarray(draw(f,cls.b))) for f in range(300)])

    def test_brief_and_pinned_backend(self):
        for front in (True,0,'guess','Coral',None,[],{}):
            with self.assertRaisesRegex(ValueError,'front'):
                checked(dict(self.b,front=front))
        self.addCleanup(gate.backend.cache_clear)
        for kw in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kw), self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_deterministic_order_independent_of_requests(self):
        np.testing.assert_array_equal(np.asarray(draw(75,self.b)),self.f)
        result = gate.summarize(self.b,self.p)
        self.assertEqual(result['reversed_samples'],0)
        self.assertEqual(result['samples_dark_light'],
                         self.proof['picture']['measurements']['samples_dark_light'])
        self.assertEqual(self.p[:,[0,4,8,15,16,17]].astype(int).tolist(),self.pair['trace']['rows'])
        # The order affects only the double exposure, not the outline or tile index.
        other = gate.measure(75,self.alt,self.back)
        self.assertEqual(other[17],0)
        np.testing.assert_array_equal(other[:17],self.p[75,:17])
        missed = gate.measure(75,self.b,self.back)
        self.assertEqual(missed[17],sum(other[15:17]))

    def test_analytical_mixture_is_not_a_mean_of_gel_colours(self):
        a,b,low,high = gate.CHIPS
        expected,reverse = gate.prediction(gate.CHIPS,'coral')
        np.testing.assert_allclose(expected[6],.6*a+.24*b+.16*low)
        np.testing.assert_allclose(expected[7],.6*a+.24*b+.16*high)
        for j in (0,1):
            np.testing.assert_allclose(expected[j+6]-reverse[j],.36*(a-b))
        self.assertGreater(np.max(abs((a+b)/2-expected[7])),gate.MIX_TOL)

    def test_one_sample_is_not_averaged_out(self):
        rgb = self.f.copy()
        rgb[548,988] = self.back[548,988]
        p = self.p.copy()
        p[75] = gate.measure(75,self.b,rgb)
        self.assertEqual(p[75,17],1)
        self.assertLess(p[75,21],1.)
        with self.assertRaisesRegex(ValueError,'wrong_order F75: 1'):
            gate.summarize(self.b,p)

    def test_neither_order_is_a_legitimate_observation(self):
        rgb = self.f.copy()
        rgb[548,988] = np.mean([self.f[548,988],self.back[548,988]],axis=0)
        with self.assertRaisesRegex(ValueError,'unknown: unresolved overlap'):
            gate.measure(75,self.b,rgb)
        for x,y in ((538,548),(988,348),(988,748)):
            rgb = self.f.copy()
            rgb[y,x] = 0
            with self.assertRaisesRegex(ValueError,'unknown: board or single'):
                gate.measure(75,self.b,rgb)

    def test_chips_require_identity_separation_and_visibility(self):
        for tint,why in [((31,180,207),'insufficient separation'),
                         ((10,200,0),'uncalibrated chips')]:
            rgb = self.f.copy()
            rgb[360:420,148:208] = tint
            with self.assertRaisesRegex(ValueError,'unknown: '+why):
                gate.measure(75,self.b,rgb)
        rgb = self.f.copy()
        rgb[670:676,1730:1734] = 0
        with self.assertRaisesRegex(ValueError,'unknown: covered reference'):
            gate.measure(75,self.b,rgb)

    def test_hidden_short_stroke_and_checker_phase(self):
        for x,y in ((648,345),(818,272),(1272,710),(1036,806)):
            rgb = self.f.copy()
            rgb[y-4:y+4,x-4:x+4] = 0
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(75,self.b,rgb)
        rgb = self.f.copy()
        rgb[210:222,330:670] = rgb[210:222,332:672].copy()
        with self.assertRaisesRegex(ValueError,'unknown: conflicting checker edges'):
            gate.measure(75,self.b,rgb)

    def test_missing_interior_and_edge_exclusion(self):
        for x in (1036,1049,1100):
            with self.assertRaisesRegex(ValueError,'unknown: insufficient clean interior'):
                gate.masks(0,[(426,272,1050,640),(x,438,x+624,806)],0)
        keep,groups,counts = gate.masks(75,[(648,272,1272,640),(648,438,1272,806)],150)
        self.assertGreaterEqual(counts.min(),gate.MIN_GROUP)
        x,y = gate.X[keep],gate.Y[keep]
        self.assertTrue((abs((x-150)%100-50)<=39).all())
        self.assertTrue((abs(y%100-50)<=39).all())
        mixed = groups>=6
        self.assertTrue(((x[mixed]>=664)&(x[mixed]<1256)).all())
        self.assertTrue(((y[mixed]>=454)&(y[mixed]<624)).all())

    def test_frame_contract_is_independent_of_visibility(self):
        for i,why in ((0,'rim_px'),(7,'rim_px'),(8,'checker_px')):
            p = self.p.copy()
            p[141,i] += 1
            with self.assertRaisesRegex(ValueError,why+' F141:'):
                gate.summarize(self.b,p)
        for raster in (self.f[1:],self.f[:,:,0],self.f.astype(float),None):
            with self.assertRaisesRegex(ValueError,'unknown: RGB'):
                gate.measure(75,self.b,raster)
        for p in (self.p[:-1],self.p[:,:21],[self.p[0],'missing'],np.full_like(self.p,np.nan)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,p)
        for i,v in ((4,.2),(9,119),(16,0),(17,-1),(17,5000),(18,7),(19,18),(20,11),(21,257)):
            p = self.p.copy()
            p[22,i] = v
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,p)

    def test_decoded_intervals_and_control_accuracy(self):
        for key,frames,n in [('swap',list(range(73,78)),480),('blink',[225],90)]:
            row = self.pair[key]
            self.assertEqual(row['changed_frames'],frames)
            self.assertEqual(row['reversed_frames'],frames)
            self.assertEqual(row['total_reversed_samples'],n)
            self.assertEqual(row['unchanged_rgb_outside_patch_frames'],300)
            self.assertEqual(row['unchanged_geometry_and_coverage_frames'],300)
            for hit in row['samples']:
                self.assertEqual(hit['changed_pixels'],48**2)
                self.assertLess(hit['overlap_mean_channel_shift'],2.)
                self.assertLessEqual(hit['max_channel_distance_from_rendered_alternate'],2)
        self.assertEqual(self.pair['swap']['reason'],self.proof['negative_control']['reason'])
        for key in ('haze','chip','rim'):
            row = self.pair[key]
            self.assertEqual(row['status'],'unknown')
            self.assertEqual(row['unknown_frames'],[75])
            self.assertEqual(row['changed_frames'],[75])
        self.assertLess(self.pair['haze']['samples'][0]['overlap_mean_channel_shift'],1.)

    def test_alternate_is_specific_to_its_own_brief(self):
        alt = self.pair['alternate']
        self.assertEqual(alt['status'],'pass')
        self.assertEqual(alt['measurements']['front'],'lagoon')
        self.assertTrue(alt['rejected_under_original'].startswith('wrong_order F0:'))
        self.assertTrue(alt['negative_control']['reason'].startswith('wrong_order F73:'))
        for measurements in (alt['measurements'],self.proof['picture']['measurements']):
            self.assertEqual(measurements['observed_rims'],600)
            self.assertEqual(measurements['sampled_chips'],1200)
            self.assertEqual(measurements['minimum_dark_light'][3],[214,214])
            self.assertGreater(measurements['min_order_separation'],2*gate.MIX_TOL)
            self.assertLessEqual(measurements['max_overlap_error'],gate.MIX_TOL)

    def test_bindings(self):
        self.assertEqual(self.proof['inputs_sha256'],bindings('tintango'))
        for name in ('proof','paired'):
            self.assertEqual(self.review[name+'_sha256'],sha(self.folder/(name+'.json')))
        self.assertEqual(self.proof['sheet_sha256'],sha(self.folder/'sheet.jpg'))
        self.assertEqual(self.proof['media_sha256'],self.pair['original']['media_sha256'])
        self.assertEqual(self.pair['comparison_sha256'],sha(self.folder/'comparison.jpg'))
        self.assertEqual(self.pair['alternate_sheet_sha256'],sha(self.folder/'alternate.jpg'))
