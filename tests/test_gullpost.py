"""Endpoints and cadence alone cannot settle how an illustrated route should move."""
import json
import unittest

import numpy as np

from lab.cases.gullpost import measure, project, summarize
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.gullpost import draw, locate, position, sea_lane


class Gullpost(unittest.TestCase):
    def setUp(self):
        self.cruise = checked(dict(load('gullpost'), timing='distance'))
        self.bells = checked(dict(self.cruise, timing='bells'))
        self.lane = sea_lane(tuple(self.cruise['buoys_x']))

    def track(self, b):
        return [locate(self.lane, position(f, b, self.lane)) for f in range(b['frames'])]

    def test_reject_invalid_clocks_and_buoys(self):
        for value in ['auto', None, 1, False]:
            with self.assertRaisesRegex(ValueError, 'distance or bells'):
                checked(dict(self.cruise, timing=value))
        for xs in [[210, 1710], [210, 319.0, 431, 558, 1220, 1434, 1710],
                   [210, 318, 431, 431, 1220, 1434, 1710],
                   [210, 318, 431, 558, 1220, 1434, 1700],
                   [210, 318, 431, 558, 1220, 1299, 1710]]:
            with self.assertRaisesRegex(ValueError, 'ordered buoys'):
                checked(dict(self.cruise, buoys_x=xs))

    def test_retime_changes_the_interior_only(self):
        a, b = self.track(self.cruise), self.track(self.bells)
        np.testing.assert_allclose([a[0], a[-1]], [b[0], b[-1]], atol=1e-8)
        self.assertGreater(project(a[180])[0]-project(b[180])[0], 460)
        for brief, correct, wrong in [(self.cruise, a, b), (self.bells, b, a)]:
            result = summarize(brief, correct)
            self.assertLess(result['max_phase_error_px'], .01)
            if brief['timing'] == 'bells':
                self.assertEqual(result['intended_buoy_frames'][3], 179.5)
            with self.assertRaisesRegex(ValueError, 'route phase mismatch'):
                summarize(brief, wrong)

    def test_unequal_buoy_edit_does_not_retime_distance_mode(self):
        changed = dict(self.cruise, buoys_x=[210, 305, 431, 770, 1220, 1434, 1710])
        lane = sea_lane(tuple(checked(changed)['buoys_x']))
        for frame in (60, 120, 180, 240, 300):
            self.assertEqual(position(frame, changed, lane), position(frame, self.cruise, self.lane))
        self.assertGreater(position(180, dict(changed, timing='bells'), lane)
                           - position(180, self.bells, self.lane), 200)

    def test_uniform_horizontal_steps_do_not_preserve_distance(self):
        curve = self.lane[0]
        wrong = [curve[round(u*(len(curve)-1))] for u in np.linspace(0, 1, 360)]
        self.assertEqual(wrong[0], curve[0])
        self.assertEqual(wrong[-1], curve[-1])
        self.assertLess(max(project(pt)[1] for pt in wrong), .01)
        with self.assertRaisesRegex(ValueError, 'route phase mismatch'):
            summarize(self.cruise, wrong)

    def test_projection_separates_phase_from_lateral_drift(self):
        route = self.track(self.cruise)
        for damaged, expected in [(route[:-1], 'incomplete crossing'),
                                  (route[:180]+[route[179]]+route[181:], 'phase mismatch at F180')]:
            with self.assertRaisesRegex(ValueError, expected):
                summarize(self.cruise, damaged)
        x, y = route[180]
        route[180] = (x+6, y-6)
        with self.assertRaisesRegex(ValueError, 'off route at F180'):
            summarize(self.cruise, route)

    def test_speed_change_within_the_positional_tolerance(self):
        positions = self.track(self.cruise)
        for frame, shift in ((120, -.96), (132, .96)):
            positions[frame] = locate(self.lane, position(frame, self.cruise, self.lane)+shift)
        with self.assertRaisesRegex(ValueError, 'pace mismatch at F132'):
            summarize(self.cruise, positions)

    def test_seek_and_find_seal_without_a_timing_hint(self):
        frame = np.asarray(draw(180, self.bells))
        x, y = measure(180, self.cruise, frame)
        np.testing.assert_allclose([x, y], self.track(self.bells)[180], atol=.75)
        draw(0, self.cruise)
        np.testing.assert_array_equal(np.asarray(draw(180, self.bells)), frame)

    def test_missing_duplicated_or_empty_seal(self):
        frame = np.asarray(draw(0, self.cruise))
        missing = frame.copy()
        missing[685:795, 155:265] = 0
        duplicate = frame.copy()
        duplicate[685:795, 385:495] = frame[685:795, 155:265]
        empty = frame.copy()
        empty[724:757, 186:235] = 0
        for image, error in [(missing, 'missing or multiple'), (duplicate, 'missing or multiple'),
                             (empty, 'missing envelope')]:
            with self.assertRaisesRegex(ValueError, error):
                measure(0, self.cruise, image)

    def test_retained_pair(self):
        folder = ROOT/'evidence/gullpost'
        proof, pair, review = [json.loads((folder/(key+'.json')).read_text())
                               for key in ['proof', 'paired', 'review']]
        self.assertIn('tools/gullpost_pair.py', bindings('gullpost'))
        self.assertEqual(review['paired_sha256'], sha(folder/'paired.json'))
        self.assertEqual(pair['original_sha256'], proof['media_sha256'])
        self.assertEqual(pair['comparison_frame'], 180)
        self.assertGreater(pair['comparison_gap_px'], 460)
        self.assertLess(max(pair['observed_endpoint_difference_px']), 1)
        self.assertIn('route phase mismatch', pair['bells_as_distance'])
        self.assertIn('off route at F180', pair['lateral_control']['rejected'])
        self.assertLess(pair['lateral_control']['phase_error_px'], 1.2)
        self.assertGreater(pair['lateral_control']['lateral_error_px'], 8)
        self.assertEqual(pair['bells_as_bells']['adjacent_crc_matches'], 0)
        self.assertEqual(pair['bells_as_bells']['measurements']['timing'], 'bells')
        self.assertEqual(pair['bells_as_bells']['frames_tested'], proof['picture']['frames_tested'])
