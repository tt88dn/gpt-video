"""Do not infer separation from ink area, pose, or missing pixels."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import inkfall as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.inkfall import draw


class Inkfall(unittest.TestCase):
    def setUp(self):
        self.b = load('inkfall')

    def test_timing_and_backend(self):
        for r in (True, 150., 149, 151, 165, '166', None, {}, [], -1):
            with self.assertRaisesRegex(ValueError, 'release'):
                checked(dict(self.b, release=r))
        self.addCleanup(gate.backend.cache_clear)
        for kw in [dict(side_effect=ImportError), dict(return_value='4.12.0.88')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata, 'version', **kw), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.backend()

    def test_two_schedules_seek_backwards(self):
        for r in (150, 166):
            b = checked(dict(self.b, release=r))
            p = gate.reference(b)
            first = draw(r, b).tobytes()
            for f in reversed(gate.keyframes(b)):
                p[f] = gate.measure(f, b, np.asarray(draw(f, b)))
            self.assertEqual(first, draw(r, b).tobytes())
            self.assertEqual(gate.summarize(b, p)['first_detached'], r)
            with self.assertRaisesRegex(ValueError, 'bodies F150:'):
                gate.summarize(dict(b, release=316-r), p)

    def test_blind_observer_and_wrong_location(self):
        rgb = np.asarray(draw(152, self.b))
        base = gate.measure(152, self.b, rgb)
        np.testing.assert_array_equal(base, gate.measure(3, dict(self.b, release=166), rgb))
        with self.assertRaisesRegex(ValueError, "unknown: bodies"):
            # Moving up brings the bow of the boat into the observation window.
            gate.measure(152, self.b, np.roll(rgb, (-8, 16), axis=(0, 1)))
        moved = np.roll(rgb, (8, 16), axis=(0, 1))
        q = gate.measure(152, self.b, moved)
        np.testing.assert_allclose(q-base, [16, 8, 16, 8, 0, 0, 0, 0, 16, 8, 16, 8])
        p = gate.reference(self.b)
        p[152] = q
        with self.assertRaisesRegex(ValueError, 'lip_px F152:'):
            gate.summarize(self.b, p)

    def test_one_frame_equal_area_thread(self):
        rgb = np.array(draw(152, self.b))
        original = gate.measure(152, self.b, rgb)
        rgb[382:398, 956:964] = (19, 38, 70)
        rgb[458:474, 928:936] = (255, 248, 217)
        p = gate.reference(self.b)
        p[152] = gate.measure(152, self.b, rgb)
        np.testing.assert_array_equal(p[152]-original, [0, 0, 0, 0, -1, -16, 0, 8, 0, 0, 0, 0])
        with self.assertRaisesRegex(ValueError, 'bodies F152:'):
            gate.summarize(self.b, p)

    def test_disconnected_still_does_not_mean_right(self):
        rgb = np.array(draw(152, self.b))
        rgb[382:388, 956:964] = (19, 38, 70)
        p = gate.reference(self.b)
        p[152] = gate.measure(152, self.b, rgb)
        np.testing.assert_array_equal(p[152, 4:6], [2, 10])
        with self.assertRaisesRegex(ValueError, 'gap_px F152:'):
            gate.summarize(self.b, p)

    def test_thin_connection_and_narrow_gap_are_unknown(self):
        rgb = np.array(draw(152, self.b))
        for width in (1, 2, 3):
            for h, w in [(16, width), (16-width, 8)]:
                bad = rgb.copy()
                bad[382:382+h, 956:956+w] = [19, 38, 70]
                with self.assertRaisesRegex(ValueError, 'unknown: neck'):
                    gate.measure(152, self.b, bad)
        # Faint thread: the two thresholds cannot establish the same state.
        rgb[382:398, 956:964] = [152, 152, 152]
        with self.assertRaisesRegex(ValueError, 'unknown: neck'):
            gate.measure(152, self.b, rgb)

    def test_missing_duplicate_and_covered_evidence(self):
        rgb = np.array(draw(152, self.b))
        for y, x, why in [(318, 960, 'lip'), (488, 960, 'glint'), (390, 960, 'paper')]:
            bad = rgb.copy()
            bad[y-6:y+6, x-12:x+12] = (215, 141, 184)
            with self.assertRaisesRegex(ValueError, 'unknown: '+why):
                gate.measure(152, self.b, bad)
        for y, x, h, w, why in [(318, 960, 8, 56, 'lip'), (488, 960, 12, 12, 'glint')]:
            bad = rgb.copy()
            bad[y-h:y+h, 854-w:854+w] = rgb[y-h:y+h, x-w:x+w]
            with self.assertRaisesRegex(ValueError, 'unknown: '+why):
                gate.measure(152, self.b, bad)
        rgb[436:482, 820:842] = [19, 38, 70]
        with self.assertRaisesRegex(ValueError, 'unknown: bodies'):
            gate.measure(152, self.b, rgb)

    def test_limits_on_a_single_frame_and_a_step(self):
        for col, reason in [(6, 'area_px2'), (7, 'neck_px'), (8, 'bounds_px'), (11, 'lower_edge_px')]:
            p = gate.reference(self.b)
            p[86, col] += gate.LIMITS[reason]+.01
            with self.assertRaisesRegex(ValueError, reason+' F86:'):
                gate.summarize(self.b, p)
        for col, reason in [(0, 'lip_step_px'), (3, 'glint_step_px')]:
            p = gate.reference(self.b)
            p[224:226, col] += [.7, -.7]
            with self.assertRaisesRegex(ValueError, reason+' F225:'):
                gate.summarize(self.b, p)

    def test_incomplete_or_inconsistent_measurements(self):
        p = gate.reference(self.b)
        for bad in [p[:-1], p[:, :-1], [None], np.full_like(p, np.nan), np.full_like(p, np.inf)]:
            with self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.summarize(self.b, bad)
        for col, value in [(4, 3), (5, 2), (7, 1)]:
            q = p.copy()
            q[152, col] = value
            with self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.summarize(self.b, q)


class Evidence(unittest.TestCase):
    def test_evidence_bound_to_profiles(self):
        folder = ROOT/'evidence/inkfall'

        def get(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))

        proof, pair, review = map(get, ['proof', 'paired', 'review'])
        self.assertEqual(proof['inputs_sha256'], bindings('inkfall'))
        for name in ('proof', 'paired'):
            self.assertEqual(sha(folder/(name+'.json')), review[name+'_sha256'])
        self.assertEqual(sha(folder/'sheet.jpg'), proof['sheet_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'), pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'), pair['alternate_sheet_sha256'])
        self.assertEqual(pair['original']['media_sha256'], proof['media_sha256'])
        self.assertEqual(pair['original']['status'], 'pass')
        for r, m in [(150, proof['picture']['measurements']), (166, pair['alternate']['measurements'])]:
            self.assertEqual(m['first_detached'], r)
            self.assertEqual(m['joined_frames'], r)
            self.assertEqual(m['free_frames'], 300-r)
            self.assertEqual(m['lip_glint_pairs'], 300)
            self.assertEqual(m['limits'], gate.LIMITS)
            for k, limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k], limit)
        self.assertTrue(pair['alternate']['negative_control']['reason'].startswith('bodies F166:'))
        self.assertTrue(pair['alternate']['rejected_under_original'].startswith('bodies F150:'))
        bad = pair['thread']
        interval = list(range(150, 155))
        self.assertEqual(bad['changed_frames'], interval)
        self.assertEqual(bad['status'], 'reject')
        self.assertEqual(bad['reason'], proof['negative_control']['reason'])
        self.assertEqual(bad['first_detached'], 155)
        self.assertEqual(bad['exact_rgb_interventions'], 5)
        for kind in ('areas', 'bounds', 'lip_glint_pairs'):
            self.assertEqual(bad['identical_'+kind], 300)
        for key in ('first_rgb_sha256', 'last_rgb_sha256'):
            self.assertEqual(bad[key], pair['original'][key])
        for key in ('added', 'removed'):
            self.assertEqual(bad['pixels_per_frame_'+key], 128)
        for k in gate.LIMITS:
            self.assertEqual(bad['misses'][k], interval if k in ('bodies', 'gap_px', 'neck_px') else [])
            self.assertEqual(pair['longtip']['misses'][k], [152] if k == 'gap_px' else [])
        self.assertEqual(bad['thread']['area_px2'], bad['original']['area_px2'])
        self.assertEqual(bad['thread']['neck_px'], [8]*6+[0])
        self.assertEqual(bad['original']['gap_px'], [0]+[16]*6)
        self.assertEqual(pair['longtip']['gap_px'], 10)
        self.assertEqual(pair['longtip']['bodies'], 2)
        for k in ('sliver', 'veil', 'glint'):
            self.assertEqual(pair[k]['status'], 'unknown')
            self.assertEqual(pair[k]['changed_frames'], [152])
            self.assertEqual(pair[k]['unknown_frames'], [152])
