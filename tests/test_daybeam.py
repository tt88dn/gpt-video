"""Two branches of the same reach, and independent evidence for each one."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import daybeam as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.daybeam import compose, draw


class Daybeam(unittest.TestCase):
    def setUp(self):
        self.b = load('daybeam')

    def test_require_explicit_brief_and_pinned_reader(self):
        for value in (False, 1, None, 'both', 'Above', [], {}):
            with self.assertRaisesRegex(ValueError, 'elbow must be'):
                checked(dict(self.b,elbow=value))
        self.addCleanup(gate.backend.cache_clear)
        for options in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**options), self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_random_seek_and_both_directions(self):
        for elbow in ('above','below'):
            b = checked(dict(self.b,elbow=elbow))
            expected = gate.reference(b)
            rgb = np.asarray(draw(0,b))
            for f in reversed(gate.keyframes(b)):
                expected[f] = gate.measure(f,b,np.asarray(draw(f,b)))
            np.testing.assert_array_equal(np.asarray(draw(0,b)),rgb)
            output = gate.summarize(b,expected)
            self.assertEqual(output['elbow'],elbow)
            self.assertEqual(output['pivots'],900)
            self.assertTrue(output['loop_step'])
            s = np.abs(gate.geometry(expected)['bend'])
            self.assertTrue(s[0]>s[75]>s[123]>s[150]<s[173]<s[225]<s[299])

    def test_identification_does_not_follow_the_script(self):
        image = np.asarray(draw(150,self.b))
        same = gate.measure(150,self.b,image)
        other = gate.measure(51,dict(self.b,elbow='below'),np.roll(image,(11,-13),axis=(0,1)))
        same[[0,1,2,3,5]] += [-13,11]
        np.testing.assert_allclose(other,same,atol=.001)
        p = gate.reference(self.b)
        p[150] = other
        with self.assertRaisesRegex(ValueError,'base_px F150'):
            gate.summarize(self.b,p)

    def test_missing_ambiguous_or_broken_art(self):
        image = np.array(draw(150,self.b))
        p = gate.measure(150,self.b,image)
        for i,kind in zip((0,1,2,3,5),('base','elbow','shade','mint','orange'),strict=True):
            x,y = np.rint(p[i]).astype(int)
            for r in (4,27):
                missing = image.copy()
                missing[y-r:y+r,x-r:x+r] = [0,0,0]
                with self.assertRaisesRegex(ValueError,'unknown: '+kind):
                    gate.measure(150,self.b,missing)
        x,y = np.rint(p[1]).astype(int)
        image[334:390,1040:1096] = image[y-28:y+28,x-28:x+28]
        with self.assertRaisesRegex(ValueError,'unknown: elbow'):
            gate.measure(150,self.b,image)

    def test_shallow_bend_or_axis_pair_is_unknown(self):
        for side in ('above','below'):
            b = dict(self.b,elbow=side)
            image = compose(150,b,2*np.sqrt(480**2-20**2))
            with self.assertRaisesRegex(ValueError,'unknown: near-straight arm F150'):
                gate.measure(150,b,np.asarray(image))
            p = gate.reference(b)
            p[97,4] = p[97,6]
            with self.assertRaisesRegex(ValueError,'unknown: near-straight arm F97'):
                gate.summarize(b,p)
            q = gate.reference(b)
            q[149,1,1] = q[149,0,1]
            with self.assertRaisesRegex(ValueError,'unknown: near-straight arm F149'):
                gate.summarize(b,q)

    def test_wrong_branch_preserves_registration_and_both_lengths(self):
        for case,other in [('above','below'),('below','above')]:
            b = dict(self.b,elbow=case)
            original = gate.reference(b)
            alternate = gate.reference(dict(b,elbow=other))
            with self.assertRaisesRegex(ValueError,'wrong_side F0:'):
                gate.summarize(b,alternate)
            # Exhaust the timeline, including both incoming steps at the loop seam.
            for f in range(b['frames']):
                q = original.copy()
                q[f] = alternate[f]
                errors = gate.diagnostics(b,q)
                for key in ('base_px','shade_px','length_px','axis_px','stripe_mid_px'):
                    self.assertLess(errors[key].max(),1e-8)
                self.assertEqual(np.flatnonzero(errors['wrong_side']).tolist(),[f])
                for k in ('pivot_step_px','axis_step_deg'):
                    self.assertEqual(np.flatnonzero(errors[k]>gate.LIMITS[k]).tolist(),
                                     sorted([f,(f+1)%300]))

    def test_independent_inlay_position_and_angle(self):
        for c in (3,5):
            for sign in (-1,1):
                p = gate.reference(self.b)
                p[150,c,1] += sign*4
                with self.assertRaisesRegex(ValueError,'axis_px F150'):
                    gate.summarize(self.b,p)
                q = gate.reference(self.b)
                a = np.deg2rad(.24*sign)
                q[150,c+1] = np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])@q[150,c+1]
                with self.assertRaisesRegex(ValueError,'axis_deg F150'):
                    gate.summarize(self.b,q)

    def test_shorten_one_link_and_break_only_the_seam(self):
        p = gate.reference(self.b)
        p[75,1] += p[75,4]*3
        with self.assertRaisesRegex(ValueError,'length_px F75'):
            gate.summarize(self.b,p)
        p = gate.reference(self.b)
        p[0,[0,1,2,3,5],0] += .7
        p[299,[0,1,2,3,5],0] -= .7
        with self.assertRaisesRegex(ValueError,'pivot_step_px F0'):
            gate.summarize(self.b,p)
        a = np.deg2rad(.14)
        q = gate.reference(self.b)
        r = np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
        q[0,6] = r@q[0,6]
        q[299,6] = r.T@q[299,6]
        with self.assertRaisesRegex(ValueError,'axis_step_deg F0'):
            gate.summarize(self.b,q)

    def test_bad_data_is_not_a_pass(self):
        p = gate.reference(self.b)
        for v in (p[:-1],p[:,:,:1],np.full_like(p,np.nan),np.zeros_like(p)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,v)
        for pos in (np.inf,-1,2000):
            q = p.copy()
            q[73,1,0] = pos
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)


class DaybeamEvidence(unittest.TestCase):
    def test_media_and_paired_receipts(self):
        folder = ROOT/'evidence/daybeam'
        proof,pair,review = [json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
                             for name in ('proof','paired','review')]
        self.assertEqual(proof['inputs_sha256'],bindings('daybeam'))
        for name in ('proof','paired'):
            self.assertEqual(sha(folder/(name+'.json')),review[name+'_sha256'])
        self.assertEqual(sha(folder/'sheet.jpg'),proof['sheet_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        self.assertEqual(pair['original']['status'],'pass')
        self.assertEqual(pair['window'],list(range(147,154)))
        self.assertEqual(pair['limits'],gate.LIMITS)
        self.assertEqual(pair['reflect']['reason'],proof['negative_control']['reason'])
        for elbow,case in [('above',proof['picture']),('below',pair['alternate'])]:
            m = case['measurements']
            self.assertEqual(m['elbow'],elbow)
            self.assertEqual((m['pivots'],m['link_axes'],m['lengths'],m['signed_bends']),(900,600,600,300))
            self.assertEqual((m['pivot_steps'],m['axis_steps']),(900,600))
            self.assertTrue(m['loop_step'])
            for k,bound in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k],bound)
        self.assertTrue(pair['alternate']['negative_control']['reason'].startswith('wrong_side F148:'))
        self.assertTrue(pair['alternate']['rejected_under_original'].startswith('wrong_side F0:'))
        r = pair['reflect']
        self.assertEqual(r['status'],'reject')
        self.assertEqual(r['changed_frames'],list(range(148,153)))
        self.assertEqual((r['identical_endpoint_pairs'],r['reflected_panels']),(300,5))
        self.assertEqual(r['changed_pixels_outside_panel'],0)
        self.assertLess(r['max_link_change_px'],.12)
        for k,misses in r['misses'].items():
            expect = []
            if k in ('wrong_side','elbow_px','axis_deg'):
                expect = list(range(148,153))
            if k in ('pivot_step_px','axis_step_deg'):
                expect = [148,153]
            self.assertEqual(misses,expect)
        self.assertEqual(pair['stripe']['identical_pivots'],900)
        self.assertEqual(pair['stripe']['misses']['axis_px'],[150])
        self.assertEqual(pair['stripe']['misses']['stripe_mid_px'],[150])
        for k in ('elbow','mint','orange','straight'):
            self.assertEqual(pair[k]['status'],'unknown')
            self.assertEqual(pair[k]['unknown_frames'],[150])
            self.assertEqual(pair[k]['changed_frames'],[150])
            self.assertEqual(pair[k]['unique_rgb_frames'],300)
