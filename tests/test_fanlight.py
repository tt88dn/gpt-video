"""Order and measure each stone, including with the fan in motion at the loop seam."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import fanlight as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.fanlight import draw


class Fanlight(unittest.TestCase):
    def setUp(self):
        self.b = load('fanlight')

    def test_explicit_spacing_and_dependency(self):
        for bad in ('normal', '', None, 1, True, {'even': 1}, ['paired']):
            with self.assertRaisesRegex(ValueError, 'spacing'):
                checked(dict(self.b, spacing=bad))
        self.addCleanup(gate.backend.cache_clear)
        for kw in (dict(side_effect=ImportError), dict(return_value='4.13.0.90')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata, 'version', **kw), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.backend()

    def test_reversal_and_both_fold_patterns(self):
        for a, z in [('even', 'paired'), ('paired', 'even')]:
            b = checked(dict(self.b, spacing=a))
            observations = gate.reference(b)
            start = draw(0, b).tobytes()
            for f in reversed(gate.keyframes(b)):
                observations[f] = gate.measure(f, b, np.asarray(draw(f, b)))
            self.assertEqual(draw(0, b).tobytes(), start)
            m = gate.summarize(b, observations)
            sweep = m['opening_deg']
            self.assertTrue(sweep['0'] < sweep['75'] < sweep['140'] < sweep['150'])
            self.assertTrue(sweep['150'] > sweep['160'] > sweep['225'] > sweep['299'])
            with self.assertRaisesRegex(ValueError, 'sector_deg F0:'):
                gate.summarize(dict(b, spacing=z), observations)

    def test_position_blindness_and_pivot_motion(self):
        image = np.array(draw(113, self.b))
        pin = gate.measure(113, self.b, image)
        other = gate.measure(4, dict(self.b, spacing='paired'), np.roll(image, (-6, 8), axis=(0, 1)))
        np.testing.assert_allclose(other, pin+[8, -6])
        p = gate.reference(self.b)
        p[113] = other
        with self.assertRaisesRegex(ValueError, 'pivot_px F113:'):
            gate.summarize(self.b, p)

    def test_unresolved_roll_or_tips(self):
        image = np.array(draw(150, self.b))
        v = np.rint(gate.measure(150, self.b, image)).astype(int)
        for (x, y), kind in zip(v[[0, 1, 7]], ('pivot', 'leaf', 'tips'), strict=True):
            for h in (4, 23):
                broken = image.copy()
                broken[y-h:y+h, x-h:x+h] = [48, 33, 74]
                with self.assertRaisesRegex(ValueError, 'unknown: '+kind):
                    gate.measure(150, self.b, broken)
        image[151:191, 938:978] = image[151:191, 856:896]
        with self.assertRaisesRegex(ValueError, 'unknown: tips'):
            gate.measure(150, self.b, image)
        folded = np.array(draw(0, self.b))
        folded[222:232, 938:982] = [32, 245, 255]
        with self.assertRaisesRegex(ValueError, 'unknown: tips'):
            gate.measure(0, self.b, folded)

    def test_midpoint_can_stay_right_with_two_wrong_ribs(self):
        p = gate.reference(self.b)
        q = p.copy()
        # Equal and opposite angular slips about the measured centre, not translations.
        for col, a in [(7, .04), (8, -.04)]:
            r = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
            q[150, col] = p[150, 0]+r@(p[150, col]-p[150, 0])
        g, h = gate.geometry(p), gate.geometry(q)
        for k in ('mean', 'opening', 'radius', 'edges', 'roll'):
            np.testing.assert_allclose(g[k], h[k], atol=1e-10)
        with self.assertRaisesRegex(ValueError, 'sector_deg F150:'):
            gate.summarize(self.b, q)
        e = gate.errors(self.b, q)
        for k, frames in [('sector_deg', [150]), ('sector_step_deg', [150, 151])]:
            np.testing.assert_array_equal(np.flatnonzero(e[k] > gate.LIMITS[k]), frames)

    def test_each_rib_in_both_directions(self):
        # Numeric sensitivity test, not additional renders. A perturbation at
        # F299 also changes the incoming step at the loop boundary F0.
        for spacing in ('even', 'paired'):
            b = dict(self.b, spacing=spacing)
            p = gate.reference(b)
            for f in (0, 75, 149, 150, 151, 225, 299):
                for i in range(2, 14):
                    for a in np.deg2rad([-.22, .22]):
                        q = p.copy()
                        r = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
                        q[f, i] = q[f, 0]+r@(q[f, i]-q[f, 0])
                        e = gate.errors(b, q)
                        for k, expected in [('sector_deg', [f]),
                                            ('sector_step_deg', sorted([f, (f+1) % 300]))]:
                            self.assertEqual(np.flatnonzero(e[k] > gate.LIMITS[k]).tolist(), expected)
                        self.assertLess(e['radius_px'].max(), 1e-8)

    def test_independent_leaf_and_one_shortened_rib(self):
        for col, dx, dy, why in [(1, 3, 0, 'roll_deg'), (1, 0, 4, 'leaf_radius_px'),
                                 (7, 0, 2, 'radius_px')]:
            p = gate.reference(self.b)
            p[150, col] += [dx, dy]
            with self.assertRaisesRegex(ValueError, why+' F150:'):
                gate.summarize(self.b, p)

    def test_motion_can_fail_when_every_pose_passes(self):
        for f in (0, 212):
            p = gate.reference(self.b)
            p[f-1, :, 0] += .65
            p[f, :, 0] -= .65
            with self.assertRaisesRegex(ValueError, f'pivot_step_px F{f}:'):
                gate.summarize(self.b, p)
        p = gate.reference(self.b)
        p[149:151, 7, 0] += [.7, -.7]
        with self.assertRaisesRegex(ValueError, 'tip_step_px F150:'):
            gate.summarize(self.b, p)

    def test_no_estimates_for_missing_or_unordered_samples(self):
        p = gate.reference(self.b)
        for z in [p[:-1], p[:, :-1], np.full_like(p, np.inf), np.full_like(p, np.nan), [p, None]]:
            with self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.summarize(self.b, z)
        p[211, [7, 8]] = p[211, [8, 7]]
        with self.assertRaisesRegex(ValueError, 'unknown:'):
            gate.summarize(self.b, p)


class Evidence(unittest.TestCase):
    def test_matched_encoded_controls(self):
        folder = ROOT/'evidence/fanlight'

        def get(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))

        proof, pair, review = map(get, ['proof', 'paired', 'review'])
        self.assertEqual(proof['inputs_sha256'], bindings('fanlight'))
        for name in ('proof', 'paired'):
            self.assertEqual(sha(folder/(name+'.json')), review[name+'_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'), pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'), pair['alternate_sheet_sha256'])
        self.assertEqual(sha(folder/'sheet.jpg'), proof['sheet_sha256'])
        self.assertEqual(pair['original']['media_sha256'], proof['media_sha256'])
        self.assertEqual(pair['original']['status'], 'pass')
        for kind, row in [('even', proof['picture']), ('paired', pair['alternate'])]:
            m = row['measurements']
            self.assertEqual(m['spacing'], kind)
            self.assertEqual(m['limits'], gate.LIMITS)
            self.assertEqual((m['tips'], m['sectors'], m['pivots'], m['leaves']), (3600, 3300, 300, 300))
            self.assertTrue(m['wrap_step_tested'])
            for k, limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k], limit)
        self.assertTrue(pair['alternate']['negative_control']['reason'].startswith('sector_deg F148:'))
        self.assertTrue(pair['alternate']['rejected_under_original'].startswith('sector_deg F0:'))
        bad = pair['pinch']
        self.assertEqual(bad['status'], 'reject')
        self.assertEqual(bad['reason'], proof['negative_control']['reason'])
        self.assertEqual(bad['changed_frames'], list(range(148, 153)))
        self.assertEqual(bad['exact_rgb_tile_permutations'], 5)
        self.assertEqual(bad['changed_tip_indices'], [5, 6])
        self.assertEqual(bad['changed_sector_indices'], [4, 5, 6])
        self.assertEqual(bad['unchanged_tip_positions'], 3590)
        self.assertEqual(bad['unchanged_tip_positions']+
                         len(bad['changed_frames'])*len(bad['changed_tip_indices']),
                         proof['picture']['measurements']['tips'])
        self.assertEqual(len(bad['original_centre_deg']), 7)
        self.assertEqual(len(bad['pinched_centre_deg']), 7)
        self.assertAlmostEqual(bad['original_centre_deg'][3], 15, delta=.1)
        self.assertAlmostEqual(bad['pinched_centre_deg'][3], 7.8, delta=.1)
        for item in ('pivots', 'leaves', 'openings'):
            self.assertEqual(bad['identical_'+item], 300)
        self.assertLess(bad['max_radius_change_px'], .45)
        self.assertLess(bad['max_mean_change_deg'], .001)
        for k, frames in bad['misses'].items():
            expected = []
            if k in ('sector_deg', 'local_deg'):
                expected = list(range(148, 153))
            if k in ('sector_step_deg', 'tip_step_px', 'local_step_deg'):
                expected = [148, 153]
            self.assertEqual(frames, expected)
        for key in ('first_rgb_sha256', 'last_rgb_sha256'):
            self.assertEqual(bad[key], pair['original'][key])
        for mode, f in [('cover', 150), ('join', 0)]:
            self.assertEqual(pair[mode]['status'], 'unknown')
            self.assertEqual(pair[mode]['changed_frames'], [f])
            self.assertEqual(pair[mode]['unknown_frames'], [f])
