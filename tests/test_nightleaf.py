"""An absent owl is not the same thing as an unobservable aperture."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import nightleaf as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.nightleaf import draw


class Nightleaf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('nightleaf')
        cls.ink = np.asarray(draw(103, cls.b))
        cls.cover = np.asarray(draw(167, cls.b))
        cls.history = np.asarray([gate.measure(f, cls.b, np.asarray(draw(f, cls.b)))
                                  for f in range(300)])

    def test_require_calibrated_layout_and_version(self):
        for radius in (True, 62., 0, '78', None, [], {}):
            with self.assertRaisesRegex(ValueError, 'radius must be'):
                checked(dict(self.b, radius=radius))
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in (dict(side_effect=ImportError), dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata, 'version', **kwargs), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.backend()

    def test_both_raw_layouts_and_seeks(self):
        for radius in (62, 78):
            b = checked(dict(self.b, radius=radius))
            if radius == 62:
                probes = self.history.copy()
            else:
                probes = np.asarray([gate.measure(f, b, np.asarray(draw(f, b))) for f in range(300)])
            for f in reversed(gate.keyframes(b)):
                np.testing.assert_array_equal(probes[f], gate.measure(f, b, np.asarray(draw(f, b))))
            result = gate.summarize(b, probes)
            self.assertEqual(result['edges'], 300)
            self.assertEqual(result['apertures'], 600)
            self.assertIn(167, result['covered_absence_only'])
            self.assertEqual(result['hidden_pose'], 'NOT VERIFIED')
            self.assertGreater(result['visible_ink_at_peek_px'], 20000)
            with self.assertRaisesRegex(ValueError, 'radius_px F0:'):
                gate.summarize(dict(b, radius=140-radius), probes)

    def test_measurement_never_snaps_to_the_brief_or_frame(self):
        with patch.object(gate, 'reference', side_effect=AssertionError):
            for f in (0, 167, 299):
                p = gate.measure(f, dict(self.b, radius=78), self.ink)
                np.testing.assert_array_equal(self.history[103], p)
        # Replacing a complete, valid view on another frame still fails the motion contract.
        p = self.history.copy()
        p[54] = p[103]
        with self.assertRaisesRegex(ValueError, 'edge_px F54:'):
            gate.summarize(self.b, p)

    def test_edge_and_rims_must_be_readable(self):
        for x, y in [(656, 477), (872, 343), (1048, 665)]:
            img = self.ink.copy()
            img[y-8:y+8, x-18:x+18] = [18, 57, 69]
            with self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.measure(103, self.b, img)
        img = self.ink.copy()
        img[315:505, 1400:1590] = img[315:505, 777:967]
        with self.assertRaisesRegex(ValueError, 'unknown:'):
            gate.measure(103, self.b, img)

    def test_occluded_and_flat_grey_are_unknown(self):
        for color in ((0, 0, 0), (126, 126, 126)):
            img = self.ink.copy()
            img[398:416, 851:873] = color
            with self.assertRaisesRegex(ValueError, 'unknown: unsupported'):
                gate.measure(103, self.b, img)
        for img in (self.ink[:, :, 1], self.ink[:-1], self.ink.astype(float)):
            with self.assertRaisesRegex(ValueError, 'unknown: RGB'):
                gate.measure(103, self.b, img)

    def test_a_balanced_exchange_breaks_both_sides(self):
        for side in (4, 12, 40, 72):
            im = self.ink.copy()
            for y in (410, 598):
                sl = slice(y-side//2, y+side//2)
                x, z = 872-side//2, 1048-side//2
                im[sl, x:x+side] = self.ink[sl, z:z+side]
                im[sl, z:z+side] = self.ink[sl, x:x+side]
            p = self.history.copy()
            p[103] = gate.measure(103, self.b, im)
            np.testing.assert_array_equal(p[:, :7], self.history[:, :7])
            np.testing.assert_array_equal(p[:, 9:17], self.history[:, 9:17])
            self.assertEqual(p[103, 7:9].tolist(), [2*side**2]*2)
            with self.assertRaisesRegex(ValueError, 'leak F103:'):
                gate.summarize(self.b, p)

    def test_one_wrong_pixel_patch_in_a_hidden_frame(self):
        self.assertEqual(self.history[167, 9:19].tolist(), [0]*10)
        for size in (1, 3, 12):
            im = self.cover.copy()
            im[405:405+size, 866:866+size] = [252, 169, 19]
            p = self.history.copy()
            p[167] = gate.measure(167, self.b, im)
            # A fleck smaller than the opening is still not evidence for zero area.
            with self.assertRaisesRegex(ValueError, 'unknown:' if size == 1 else 'leak F167:'):
                gate.summarize(self.b, p)

    def test_pupil_check_is_separate_and_side_specific(self):
        # The right eye is covered at F103, not wrongly classified as missing.
        self.assertEqual(self.history[103, 16], 0)
        for f, x, idx in [(0, 872, 17), (0, 1048, 18), (103, 872, 17)]:
            im = np.array(draw(f, self.b))
            im[395:407, x-14:x-2] = [255, 180, 45]
            p = self.history.copy()
            p[f] = gate.measure(f, self.b, im)
            np.testing.assert_array_equal(p[:, :17], self.history[:, :17])
            self.assertGreater(p[f, idx], 0)
            self.assertEqual(p[f, 35-idx], 0)
            with self.assertRaisesRegex(ValueError, f'pupil F{f}:'):
                gate.summarize(self.b, p)

    def test_steps_include_the_seam(self):
        for col, name in [(0, 'edge'), (1, 'ring'), (5, 'ring')]:
            p = self.history.copy()
            p[:, :7] = gate.reference(self.b)
            p[0, col] += .8
            p[-1, col] -= .8
            with self.assertRaisesRegex(ValueError, name+'_step_px F0:'):
                gate.summarize(self.b, p)

    def test_bad_history_is_not_interpolated(self):
        p = self.history
        for q in (p[:-1], p[:, :-1], np.full_like(p, np.nan), np.full_like(p, np.inf),
                  np.zeros_like(p), [p[0], 'not an array']):
            with self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.summarize(self.b, q)
        for col, value in [(7, -1), (9, 500000), (14, 9e9), (17, 1)]:
            q = p.copy()
            q[167, col] = value
            with self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.summarize(self.b, q)


class NightleafEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = ROOT/'evidence/nightleaf'
        cls.proof, cls.pair, cls.review = [
            json.loads((cls.folder/(name+'.json')).read_text())
            for name in ('proof', 'paired', 'review')]

    def test_record_bindings(self):
        self.assertEqual(self.proof['inputs_sha256'], bindings('nightleaf'))
        for name in ('proof', 'paired'):
            self.assertEqual(sha(self.folder/(name+'.json')), self.review[name+'_sha256'])
        self.assertEqual(sha(self.folder/'sheet.jpg'), self.proof['sheet_sha256'])
        self.assertEqual(sha(self.folder/'comparison.jpg'), self.pair['comparison_sha256'])
        self.assertEqual(sha(self.folder/'alternate.jpg'), self.pair['alternate_sheet_sha256'])
        self.assertEqual(self.proof['media_sha256'], self.pair['original']['media_sha256'])
        self.assertEqual(self.pair['limits'], gate.LIMITS)
        self.assertEqual(self.proof['negative_control']['reason'], self.pair['swap']['reason'])

    def test_layouts_and_coverage(self):
        for r, src in [(62, self.proof['picture']), (78, self.pair['alternate'])]:
            m = src['measurements']
            self.assertEqual((m['radius'], m['apertures'], m['edges']), (r, 600, 300))
            self.assertEqual(m['hidden_pose'], 'NOT VERIFIED')
            self.assertIn(167, m['covered_absence_only'])
            self.assertTrue(m['uncertain_sliver'])
            for name, limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][name], limit)
        self.assertTrue(self.pair['alternate']['rejected_under_original'].startswith('radius_px F0:'))
        self.assertTrue(self.pair['alternate']['negative_control']['reason'].startswith('leak F101:'))

    def test_complete_decoded_trace(self):
        row = self.pair['swap']
        interval = list(range(101, 106))
        self.assertEqual(row['changed_frames'], interval)
        for k in ('equal_edge_and_two_circles', 'equal_silhouette_boxes', 'equal_area_m10_m01'):
            self.assertEqual(row[k], 300)
        self.assertEqual(row['changed_outside_squares_px'], 0)
        trace = self.pair['trace']
        data = np.array(trace['rows'])
        self.assertEqual(data.shape, (300, 23))
        for idx, name in enumerate(trace['columns']):
            if name.startswith('good_') or name == 'swap_right_miss':
                self.assertTrue((data[:, idx] == 0).all())
            elif name.startswith('swap_'):
                self.assertEqual(np.flatnonzero(data[:, idx]).tolist(), interval)
        for hit in row['same_for_both']:
            f = hit['frame']
            self.assertEqual(hit['area'], data[f, 10])
            self.assertEqual(hit['changed_rgb'], 20736)
            self.assertEqual(data[f, 19:21].tolist(), [10368, 10368])
            xy = np.round(data[f, 11:13]/data[f, 10]+[gate.X, gate.Y], 4)
            np.testing.assert_array_equal(hit['centroid_xy'], xy)

    def test_small_controls_and_unknowns(self):
        for mode in ('edge', 'veil', 'rim', 'leak', 'eye', 'loss'):
            row = self.pair[mode]
            self.assertEqual(row['unique_rgb_frames'], 300)
            self.assertEqual(row['changed_frames'], [167] if mode == 'leak' else [103])
            if mode in ('edge', 'veil', 'rim'):
                self.assertEqual(row['status'], 'unknown')
                self.assertEqual(row['unknown_frames'], [103])
            else:
                self.assertEqual(row['status'], 'reject')
        self.assertTrue(self.pair['eye']['unchanged_silhouette_counts_and_moments'])
        self.assertEqual(self.pair['eye']['misses']['pupil'], [103])
        for mode in ('leak', 'loss'):
            self.assertEqual(self.pair[mode]['maxima'][mode], 144)
