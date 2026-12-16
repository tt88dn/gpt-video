"""End stops and total travel cannot certify a carry."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import turnover as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.turnover import draw, tile


class Turnover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('turnover')
        cls.frame = np.asarray(draw(0,cls.b))
        cls.middle = np.asarray(draw(75,cls.b))
        cls.folder = ROOT/'evidence/turnover'
        cls.proof,cls.pair,cls.review = [
            json.loads((cls.folder/(file+'.json')).read_text())
            for file in ('proof','paired','review')]
        cls.trace = np.asarray(cls.pair['trace']['rows'])
        cls.p = np.column_stack((cls.trace[:,:8],np.zeros((300,3))))

    def test_linkage_and_library(self):
        for x in (True, 180, 'auto', 'reverse', None, [], {}):
            with self.assertRaisesRegex(ValueError,'coupling'):
                checked(dict(self.b,coupling=x))
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_measurement_is_not_an_animation_lookup(self):
        with patch.object(gate,'reference',side_effect=AssertionError), \
                patch.object(gate,'transfer',side_effect=AssertionError):
            original = gate.measure(75,self.b,self.middle)
            self.assertEqual(original[5:8].tolist(),[140,140,140])
            for f in (0,69,150,224,299):
                q = gate.measure(f,dict(self.b,coupling='cascade'),self.middle)
                np.testing.assert_array_equal(original,q)
        p = self.p.copy()
        p[0] = original
        with self.assertRaisesRegex(ValueError,'angle_deg F0:'):
            gate.summarize(self.b,p)

    def test_raw_wheels_seek_both_ways(self):
        for mode in ('together','cascade'):
            b = checked(dict(self.b,coupling=mode))
            expected = gate.reference(b)[1]
            for f in (299,225,230,219,75,81,69,0,70,66,90,220):
                rgb = np.asarray(draw(f,b))
                q = gate.measure(f,b,rgb)
                np.testing.assert_array_equal(q[5:8],expected[f])
                self.assertTrue((q[8:]==0).all())

    def test_raw_shapes_at_every_integer_offset(self):
        # Includes the points where a clipped stamp leaves or enters the aperture.
        # These are constructed 240 x 320 tiles, not additional video frames.
        for high in (True,False):
            for displacement in range(281):
                face = np.asarray(tile(high,displacement))
                seen = gate.index(0,face)
                self.assertEqual(seen,displacement)
                self.assertEqual(gate.print_error(0,face,seen,high),0)

    def test_unreadable_or_contradictory_evidence(self):
        for color in ((0,0,0),(115,115,115)):
            for x,y in [(464,456),(744,471),(1024,480),(1440,401),(1440,544),
                        (1363,266),(1517,266),(366,544),(1122,544)]:
                rgb = self.frame.copy()
                rgb[y-14:y+14,x-14:x+14] = color
                with self.subTest(x=x,y=y), self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.measure(0,self.b,rgb)
        # Two clear but inconsistent sides, an extra crank pin and a missing second stamp.
        rgb = self.frame.copy()
        rgb[384:704,548:576] = self.middle[384:704,548:576]
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.measure(0,self.b,rgb)
        rgb = self.frame.copy()
        rgb[640:728,1396:1484] = self.frame[357:445,1396:1484]
        with self.assertRaisesRegex(ValueError,'unknown: hidden or ambiguous pin'):
            gate.measure(0,self.b,rgb)
        rgb = self.middle.copy()
        rgb[660:702,352:380] = (255,230,190)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.measure(75,self.b,rgb)

    def test_sign_strokes_and_direction_are_independent(self):
        # A lit horizontal stroke alone is not a plus sign.
        im = self.frame.copy()
        im[255:262,1514:1521] = (21,41,67)
        with self.assertRaisesRegex(ValueError,'unknown: lamp'):
            gate.measure(0,self.b,im)
        # A second lit sign is not a direction.
        reverse = np.asarray(draw(225,self.b))
        im = self.frame.copy()
        im[230:300,1330:1400] = reverse[230:300,1330:1400]
        with self.assertRaisesRegex(ValueError,'unknown: direction'):
            gate.measure(0,self.b,im)
        # Two legible signs, but the wrong one is lit for this frame.
        im[230:300,1480:1550] = reverse[230:300,1480:1550]
        p = self.p.copy()
        p[0] = gate.measure(0,self.b,im)
        with self.assertRaisesRegex(ValueError,'direction F0:'):
            gate.summarize(self.b,p)

    def test_pin_stamps_and_print_are_not_substitutes(self):
        im = self.frame.copy()
        im[384:704,384:544] = self.frame[384:704,664:824]
        p = self.p.copy()
        p[0] = gate.measure(0,self.b,im)
        self.assertTrue((p[0,5:8]==0).all())
        with self.assertRaisesRegex(ValueError,'wrong_digit F0:'):
            gate.summarize(self.b,p)
        for n,name in enumerate(gate.WHEELS):
            x = 344+n*280
            im = self.frame.copy()
            im[384:704,x:x+240] = self.middle[384:704,x:x+240]
            p[0] = gate.measure(0,self.b,im)
            with self.assertRaisesRegex(ValueError,name+'_px F0:'):
                gate.summarize(self.b,p)

    def test_each_wheel_and_direction_under_single_sample_errors(self):
        for f in (75,225):
            for i,name in enumerate(gate.WHEELS):
                p = self.p.copy()
                p[f,5+i] += 1
                with self.assertRaisesRegex(ValueError,f'{name}_px F{f}:'):
                    gate.summarize(self.b,p)
            p = self.p.copy()
            p[f,4] = 1-p[f,4]
            with self.assertRaisesRegex(ValueError,f'direction F{f}:'):
                gate.summarize(self.b,p)
        p = self.p.copy()
        p[0,2] = .5
        p[-1,2] = -.5
        with self.assertRaisesRegex(ValueError,'angle_step_deg F0:'):
            gate.summarize(self.b,p)

    def test_malformed_samples(self):
        for rgb in (self.frame[:-1],self.frame[:,:,0],self.frame.astype(float)):
            with self.assertRaisesRegex(ValueError,'unknown: RGB'):
                gate.measure(0,self.b,rgb)
        for p in (self.p[:-1],self.p[:,:10],np.full_like(self.p,np.nan),
                  np.full_like(self.p,np.inf),[self.p[0],'not a reading']):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,p)
        for i,z in ((4,.5),(5,281),(6,-1),(7,.1),(8,-2),(10,3)):
            p = self.p.copy()
            p[101,i] = z
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,p)

    def test_history_and_end_stops(self):
        self.assertEqual(self.trace.shape,(300,9))
        gate.summarize(self.b,self.p)
        row = self.pair['lead']
        q = self.p.copy()
        q[:,5] = self.trace[:,8]
        self.assertEqual(gate.travel(q),row['travel'])
        self.assertEqual(row['travel']['total_abs_travel_px'],[560]*3)
        self.assertEqual(row['travel']['centres_at_0_150_299'],[[0]*3,[280]*3,[0]*3])
        self.assertEqual(row['travel']['first_halfway_or_higher'],[63,75,75])
        self.assertEqual(row['travel']['last_halfway_or_higher'],[225]*3)
        self.assertEqual(row['changed_frames'],list(range(54,85)))
        self.assertEqual(row['unchanged_outside_hundreds'],300)
        self.assertEqual(row['unchanged_crank_and_other_wheels'],300)
        self.assertEqual(row['peak_frame'],69)
        np.testing.assert_array_equal(q[69,5:8],[254,26,26])
        np.testing.assert_array_equal(q[54:85,5],self.p[66:97,5])
        errors = gate.analyse(self.b,q)
        for k,limit in gate.LIMITS.items():
            self.assertEqual(np.flatnonzero(errors[k]>limit).tolist(),row['misses'][k])
        self.assertEqual(row['misses']['hundreds_px'],row['changed_frames'])
        self.assertEqual(row['maxima']['hundreds_px'],228)
        self.assertEqual(row['reason'],self.proof['negative_control']['reason'])

    def test_cascade_is_a_distinct_brief(self):
        for version,up,down in [(self.proof['picture'],[75]*3,[225]*3),
                                (self.pair['alternate'],[81,75,70],[219,225,230])]:
            m = version['measurements']
            self.assertEqual(m['travel']['first_halfway_or_higher'],up)
            self.assertEqual(m['travel']['last_halfway_or_higher'],down)
            self.assertEqual((m['crank_samples'],m['wheel_samples']),(300,900))
            for k,limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k],limit)
        alt = self.pair['alternate']
        self.assertTrue(alt['negative_control']['reason'].startswith('hundreds_px F60:'))
        self.assertTrue(alt['rejected_under_original'].startswith('hundreds_px F66:'))
        with self.assertRaisesRegex(ValueError,'hundreds_px F66:'):
            gate.summarize(dict(self.b,coupling='cascade'),self.p)

    def test_single_frame_controls_and_unknowns(self):
        for mode,metric,f in [('borrow','units_px',225),('crank','angle_deg',225),
                              ('glyph','wrong_digit',0)]:
            row = self.pair[mode]
            self.assertEqual(row['changed_frames'],[f])
            self.assertEqual(row['misses'][metric],[f])
            self.assertEqual(row['status'],'reject')
        self.assertEqual(self.pair['borrow']['maxima']['units_px'],22)
        self.assertEqual(self.pair['crank']['misses']['engagement_px'],[225])
        for mode in ('pin','cover','stamp','lamp'):
            row = self.pair[mode]
            self.assertEqual(row['status'],'unknown')
            self.assertEqual(row['unknown_frames'],[0])
            self.assertEqual(row['changed_frames'],[0])
            self.assertEqual(row['unique_rgb_frames'],300)

    def test_bindings(self):
        self.assertEqual(self.proof['inputs_sha256'],bindings('turnover'))
        for name in ('proof','paired'):
            self.assertEqual(self.review[name+'_sha256'],sha(self.folder/(name+'.json')))
        self.assertEqual(self.proof['sheet_sha256'],sha(self.folder/'sheet.jpg'))
        self.assertEqual(self.proof['media_sha256'],self.pair['original']['media_sha256'])
        self.assertEqual(self.pair['comparison_sha256'],sha(self.folder/'comparison.jpg'))
        self.assertEqual(self.pair['alternate_sheet_sha256'],sha(self.folder/'alternate.jpg'))
        self.assertEqual(self.pair['limits'],gate.LIMITS)
