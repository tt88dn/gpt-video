"""A familiar dial reading does not identify which event most recently happened."""
from itertools import product
from math import cos, nan, pi
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import sunlatch as gate
from lab.core import bindings, checked, load
from lab.scenes.sunlatch import draw
from tools.sunlatch_pair import exposures


def analytic(start):
    out = []
    # Two equal 72-frame holds; a rising triangular step integrates to 126.
    levels = [3, 9, 18, 30, 45, 63, 81, 96, 108, 117, 123, 126]
    for f in range(288):
        t = (f-start) % 144
        height = levels[min(11, t % 72)]
        if t >= 72:
            height = 126-height
        a = 60*cos(pi*(f-43.5)/72)
        out.append(gate.Reading(f, (466, 612), a, -30, 30, t < 72, height, (1330, 281-height)))
    return out


class Sunlatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('sunlatch')
        cls.single = checked(dict(cls.b, controller='midpoint'))
        cls.normal, cls.switch = analytic(20), analytic(8)

    def test_require_initial_condition_and_law(self):
        for key in self.b:
            small = self.b.copy()
            del small[key]
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, '^unknown:'):
                gate.validate(small)
        for k, v in [('initial', 'open'), ('initial', None), ('initial', 'from roof'),
                     ('stops_deg', [30, -30]), ('stops_deg', [-30.0, 30]), ('stops_deg', [0]),
                     ('period_frames', 144.), ('controller', 'fit'), ('travel_px', True),
                     ('travel_frames', 11), ('view', 'side'), ('mode', 'auto')]:
            with self.subTest(key=k), self.assertRaisesRegex(ValueError, '^unknown:'):
                checked(dict(self.b, **{k: v}))

    def test_record_sources(self):
        self.assertTrue({'lab/motion/requirements.txt', 'tools/sunlatch_pair.py',
                         'lab/cases/sunlatch.py', 'lab/scenes/sunlatch.py',
                         'skills/sunlatch/SKILL.md'} <= bindings('sunlatch').keys())

    def test_installation_not_optional_for_approval(self):
        self.addCleanup(gate.backend.cache_clear)
        photo = np.asarray(draw(19, self.b))
        for kw in [dict(side_effect=ImportError), dict(return_value='old')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata, 'version', **kw), self.assertRaisesRegex(
                    ValueError, '^unknown:'):
                gate.measure(19, self.b, photo)

    def test_two_valid_histories(self):
        for b, rows, start in [(self.b, self.normal, 20), (self.single, self.switch, 8)]:
            result = gate.summarize(b, rows)
            self.assertEqual(result['observed_latch'], [(start, start+71), (start+144, start+215)])
            self.assertEqual(result['open_frames'], 144)
            self.assertEqual(result['integrated_height_px_frames'], 18144)
            self.assertEqual(sum(q.opening == 126 for q in rows), 122)
        self.assertEqual(self.normal[0], self.switch[0])
        self.assertEqual(self.normal[-1], self.switch[-1])
        self.assertEqual(sorted(r.opening for r in self.normal), sorted(r.opening for r in self.switch))

    def test_bidirectional_substitution(self):
        for b, rows in [(self.b, self.switch), (self.single, self.normal)]:
            result = gate.assess(b, rows)
            self.assertFalse(any(result['unknown'].values()))
            self.assertEqual(result['errors']['latch'], [f for f in range(288) if 8 <= f % 72 < 20])
            self.assertEqual(result['errors']['opening_px'], [f for f in range(288) if 8 <= f % 72 < 31])
            self.assertFalse(result['errors']['local_drive'])
            with self.assertRaisesRegex(ValueError, '^opening_px F8'):
                gate.summarize(b, rows)

    def test_same_angle_different_state(self):
        for a, z in [(19, 68), (7, 80), (151, 224), (163, 212)]:
            self.assertAlmostEqual(self.normal[a].needle, self.normal[z].needle)
            self.assertFalse(self.normal[a].latch)
            self.assertTrue(self.normal[z].latch)

    def test_exhaustive_partial_history(self):
        # An exact set of all possible final bits for every six-sample partial input.
        for seq in product([-50, 10, 50, None], repeat=6):
            original = {False}
            for x in seq:
                possible = (-50, 10, 50) if x is None else (x,)
                original = {v > 30 or (v > -30 and st) for st in original for v in possible}
            states, heights = gate.history('two-stop', [(x, -30, 30) for x in seq])
            self.assertEqual(states[-1], next(iter(original)) if len(original) == 1 else None)
            self.assertEqual(heights[-1] is None, None in seq)

    def test_guard_belongs_to_neither_side(self):
        for s in (-30, 30):
            for offset in (-.60, 0., .60):
                for before in (None, False, True):
                    self.assertIsNone(gate.advance('two-stop', before, s+offset, -30, 30))
        self.assertIsNone(gate.advance('midpoint', True, .6, -30, 30))
        self.assertFalse(gate.advance('midpoint', None, -.61, -30, 30))
        self.assertTrue(gate.advance('two-stop', None, 30.61, -30, 30))
        self.assertFalse(gate.advance('two-stop', None, -30.61, -30, 30))

    def test_hidden_excursion_not_reconstructed_from_outputs(self):
        for rows in [self.normal, self.switch]:
            trial = rows.copy()
            for f in range(20, 68):
                trial[f] = rows[f]._replace(needle=None)
            unknown = gate.assess(self.b, trial)['unknown']
            self.assertEqual(unknown['history'], list(range(20, 92)))
            self.assertEqual(unknown['travel'], list(range(20, 103)))
            self.assertEqual(unknown['needle'], list(range(20, 68)))
            with self.assertRaisesRegex(ValueError, '^unknown: needle F20'):
                gate.summarize(self.b, trial)

    def test_read_the_input_not_the_licence_to_open(self):
        for change in [dict(needle=33), dict(upper=26)]:
            trial = self.normal.copy()
            trial[19] = trial[19]._replace(**change)
            result = gate.assess(self.b, trial)
            self.assertEqual(result['errors']['latch'], [19])
            self.assertEqual(result['errors']['opening_px'], list(range(19, 31)))
            self.assertFalse(result['errors']['local_drive'])

    def test_one_frame_latch_and_travel_are_different(self):
        trial = self.normal.copy()
        trial[52] = trial[52]._replace(latch=False)
        metrics = gate.assess(self.b, trial)['errors']
        self.assertEqual(metrics['latch'], [52])
        self.assertEqual(metrics['local_drive'], list(range(52, 64)))
        self.assertFalse(metrics['opening_px'])
        trial = self.normal.copy()
        trial[26] = trial[26]._replace(opening=63, crown=(1330, 218))
        metrics = gate.assess(self.b, trial)['errors']
        self.assertEqual(metrics['opening_px'], [26])
        self.assertEqual(metrics['local_drive'], [26])
        self.assertFalse(metrics['latch'] or metrics['crown_px'])

    def test_cover_one_output_not_the_input(self):
        for field in ['latch', 'opening', 'crown']:
            trial = self.normal.copy()
            trial[68] = trial[68]._replace(**{field: None})
            result = gate.assess(self.b, trial)
            self.assertEqual(result['unknown'][field], [68])
            self.assertFalse(result['unknown']['history'] or result['unknown']['travel'])
            with self.assertRaisesRegex(ValueError, '^unknown: '+field):
                gate.summarize(self.b, trial)

    def test_no_approval_for_malformed_observations(self):
        for change in [dict(frame=13), dict(needle=nan), dict(lower=True), dict(upper='30'),
                       dict(axis=(None, 612)), dict(latch=1), dict(opening=False), dict(crown=(1,))]:
            trial = self.normal.copy()
            trial[12] = trial[12]._replace(**change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, '^unknown:'):
                gate.summarize(self.b, trial)
        with self.assertRaisesRegex(ValueError, '^unknown:'):
            gate.summarize(self.b, self.normal[:-1])

    def test_local_view_interventions(self):
        for tag, f, want, img in exposures(self.b):
            with self.subTest(tag=tag):
                trial = self.normal.copy()
                trial[f] = gate.measure(f, self.b, np.asarray(img))
                if want == 'pass':
                    gate.summarize(self.b, trial)
                else:
                    with self.assertRaisesRegex(ValueError, '^'+want):
                        gate.summarize(self.b, trial)

    def test_seek_does_not_retrain_the_latch(self):
        a = draw(19, self.b).tobytes()
        self.assertNotEqual(a, draw(19, self.single).tobytes())
        draw(68, self.b)
        self.assertEqual(a, draw(19, self.b).tobytes())
        self.assertEqual(draw(0, self.single).tobytes(), draw(0, self.b).tobytes())
