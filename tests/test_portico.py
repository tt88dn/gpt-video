"""Guard the distinction between camera travel, relative travel and visibility."""
import json
import unittest

import numpy as np

from lab.cases.portico import measure, summarize
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.portico import draw


class Portico(unittest.TestCase):
    def setUp(self):
        self.loggia = checked(dict(load('portico'), depth_ratio=4))
        self.mural = checked(dict(self.loggia, depth_ratio=1))
        self.flat = [(1110-2*f, 1380-2*f, 40, 875-2*f) for f in range(300)]

    def test_edit_and_deterministic_seek(self):
        for value in (0, 2, True, 4.0, '4', None):
            with self.assertRaisesRegex(ValueError, 'painted facade'):
                checked(dict(self.loggia, depth_ratio=value))
        first = draw(157, self.loggia)
        flat = draw(157, self.mural)
        self.assertEqual(measure(157, self.loggia, np.asarray(first))[2], 0)
        self.assertGreater(measure(157, self.mural, np.asarray(flat))[2], 37)
        draw(2, self.loggia)
        self.assertEqual(first.tobytes(), draw(157, self.loggia).tobytes())

    def test_unchanged_camera_path_needs_the_brief(self):
        metrics = summarize(self.mural, self.flat)
        self.assertEqual(metrics['relative_travel_px'], 0)
        self.assertEqual(metrics['fully_hidden_frames'], 0)
        with self.assertRaisesRegex(ValueError, 'depth mismatch'):
            summarize(self.loggia, self.flat)
        with self.assertRaisesRegex(ValueError, 'incomplete camera'):
            summarize(self.loggia, self.flat[:-1])

    def test_correct_endpoints_do_not_hide_a_one_frame_freeze(self):
        for i, reason in [(0, 'foreground track'), (1, 'clock trajectory')]:
            rows = list(map(list, self.flat))
            rows[100][i] = rows[99][i]
            with self.assertRaisesRegex(ValueError, reason):
                summarize(self.mural, rows)

    def test_a_visible_lens_must_be_in_the_right_place(self):
        rows = list(map(list, self.flat))
        rows[193][3] += 31
        with self.assertRaisesRegex(ValueError, 'wrong side of pier at F193'):
            summarize(self.mural, rows)
        rows[193][2:] = [0, None]
        with self.assertRaisesRegex(ValueError, 'occlusion mismatch at F193'):
            summarize(self.mural, rows)

    def test_missing_or_duplicated_rim_fails_closed(self):
        image = np.asarray(draw(0, self.loggia))
        for x, y, label in [(1110, 634, 'medallion'), (1380, 560, 'clock')]:
            invalid = image.copy()
            invalid[y-35:y+36, x-35:x+36] = 0
            duplicate = image.copy()
            duplicate[y-35:y+36, x-135:x-64] = image[y-35:y+36, x-35:x+36]
            for frame in (invalid, duplicate):
                with self.assertRaisesRegex(ValueError, label):
                    measure(0, self.loggia, frame)

    def test_citrus_leaves_clear_the_clock_bezel(self):
        # Check all locations swept by the outer clock, not just its hands.
        from lab.scenes.portico import plates
        layer = np.asarray(plates()[1].getchannel('A'))
        self.assertFalse(layer[520:601, 1340:1870].any())

    def test_retained_pair_matches_reviewed_proof(self):
        folder = ROOT/'evidence/portico'
        proof, pair, review = [json.loads((folder/(name+'.json')).read_text())
                               for name in ['proof', 'paired', 'review']]
        self.assertIn('tools/portico_pair.py', bindings('portico'))
        self.assertEqual(review['paired_sha256'], sha(folder/'paired.json'))
        self.assertEqual(pair['original_sha256'], proof['media_sha256'])
        self.assertEqual(pair['original'], proof['picture'])
        self.assertEqual(pair['flat_as_loggia'], proof['negative_control']['reason'])
        self.assertEqual(pair['flat_as_mural']['adjacent_crc_matches'], 0)
        self.assertEqual(pair['flat_as_mural']['measurements']['observed_ratio'], 1)
        self.assertEqual(pair['cyclic_shift_yuv_samples_matched'], 300*1920*1080*3//2)
        self.assertIn('occlusion mismatch at F157', pair['occlusion_leak_rejected'])
