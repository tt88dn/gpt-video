"""Regression tests for a labelled load and the support it really has."""
from fractions import Fraction
from math import inf, nan
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import oakstep as gate
from lab.core import ROOT, bindings, checked, load
from lab.scenes.oakstep import draw, pose
from tools.oakstep_pair import moment, strip, verdict


def analytic(b):
    # Construction-space controls only. The delivery verifier reads none of these.
    marks = ('ruby', 'iris') if b['manifest'] == 'west' else ('iris', 'ruby')
    rows = []
    for f in range(240):
        pts = pose(f, b)
        pins = (pts['cap'],)+pts['l']+pts['r']
        hands = [pins[3], pins[9]]
        feet = [pins[6], pins[12]]
        boxes = tuple((x, y+142) for x, y in hands)
        grips = tuple((x+s*43, y+10) for x, y in hands for s in (-1, 1))
        soles = tuple((x-71.5, x+71.5, y+53) for x, y in feet)
        rows.append(gate.Read(f, pins, boxes, grips, soles, 950, marks))
    return rows


def displaced(pts, i, dx, dy):
    x, y = pts[i]
    return pts[:i]+((x+dx, y+dy),)+pts[i+1:]


class Oakstep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('oakstep')
        cls.alt = checked(dict(cls.b, manifest='east'))
        cls.rows, cls.east = analytic(cls.b), analytic(cls.alt)

    def test_fixed_contract(self):
        for key in self.b:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.validate({k: v for k, v in self.b.items() if k != key})
        for k, v in [('fps', 60.), ('audio', 0), ('manifest', 'automatic'), ('manifest', []),
                     ('units', {'ruby': 5, 'iris': True}), ('units', {'ruby': 1, 'iris': 5}),
                     ('static_holds', [[0, 23], [82, 149.], [211, 239]]),
                     ('static_holds', [[0, 23], [82, 110], [211, 239]]),
                     ('camera', 'moving'), ('world', True), ('id', None)]:
            with self.subTest(key=k), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.validate(dict(self.b, **{k: v}))

    def test_backend_is_required(self):
        self.addCleanup(gate.backend.cache_clear)
        rgb = np.zeros((1080, 1920, 3), np.uint8)
        for how in [dict(side_effect=ImportError), dict(return_value='4.8')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata, 'version', **how), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.measure(0, self.b, rgb)
        with self.assertRaisesRegex(ValueError, 'unknown:'):
            gate.measure(0, self.b, rgb[:720])
        self.assertTrue({'lab/motion/requirements.txt', 'tools/oakstep_pair.py',
                         'lab/scenes/oakstep.py', 'lab/cases/oakstep.py'} <= bindings('oakstep').keys())

    def test_only_the_declared_holds(self):
        for b, rows in [(self.b, self.rows), (self.alt, self.east)]:
            info = gate.summarize(b, rows)
            self.assertEqual([r['count'] for r in info['holds']], [24, 68, 29])
            self.assertEqual((info['static_frames'], info['transition_frames_excluded']), (121, 119))
            self.assertTrue(info['transition_small_gaps'])
            self.assertEqual(info['pivots'], 3120)
        self.assertEqual(verdict(self.b, self.east), 'wrong stance F82 (count: 68)')
        self.assertEqual(verdict(self.alt, self.rows), 'wrong stance F82 (count: 68)')

    def test_reflection_is_not_a_shift(self):
        for r, z in zip(self.rows, self.east):
            self.assertAlmostEqual(gate.centre(r, self.b)+gate.centre(z, self.alt), 1920)
        self.assertNotEqual(self.rows[115].pins[0], self.east[115].pins[0])
        self.assertEqual(self.rows[115].marks, tuple(reversed(self.east[115].marks)))

    def test_every_load_exchange(self):
        for b, seq in [(self.b, self.rows), (self.alt, self.east)]:
            altered = [r._replace(marks=r.marks[::-1]) for r in seq]
            info = gate.assess(b, altered)
            self.assertEqual(info['wrong_seal'], list(range(240)))
            self.assertEqual(info['outside'], list(range(82, 150)))
            self.assertEqual(info['wrong_foot'], [])
            for before, after in zip(seq, altered):
                self.assertAlmostEqual(abs(gate.centre(before, b)-gate.centre(after, b)),
                                       float(Fraction(4*712, 20)))
                if 82 <= before.frame <= 149:
                    self.assertLess(gate.projection(after, b)[3], -70)
                    self.assertLess(after.soles[0][0], gate.centre(after, b))
                    self.assertGreater(after.soles[1][1], gate.centre(after, b))

    def test_off_cue_edits(self):
        for f, expected in [(11, 'wrong load'), (53, 'wrong load'), (115, 'outside support')]:
            trial = self.rows.copy()
            trial[f] = trial[f]._replace(marks=trial[f].marks[::-1])
            self.assertEqual(verdict(self.b, trial), f'{expected} F{f} (count: 1)')

    def test_all_body_terms_and_free_shoe(self):
        row = self.rows[115]
        prior = gate.centre(row, self.b)
        for i, quarter_units in enumerate((8, 5, 2, 1, 6, 4, 2, 5, 2, 1, 6, 4, 2)):
            shifted = row._replace(pins=displaced(row.pins, i, 1, 0))
            self.assertAlmostEqual(gate.centre(shifted, self.b)-prior, quarter_units/80)
        left, (x, z, y) = row.soles
        for offset in (-100, 100):
            moved = row._replace(soles=(left, (x+offset, z+offset, y)))
            self.assertAlmostEqual(gate.centre(moved, self.b)-prior, offset/20)
            self.assertEqual(gate.projection(moved, self.b)[1:3], left[:2])

    def test_independent_moments(self):
        for b, seq in [(self.b, self.rows), (self.alt, self.east)]:
            for lo, hi in gate.HOLDS:
                for r in seq[lo:hi+1]:
                    for marks in (r.marks, r.marks[::-1]):
                        trial = r._replace(marks=marks)
                        target = gate.projection(trial, b)[3]
                        self.assertAlmostEqual(moment(trial, [b['units'][k] for k in marks]), target)

    def test_gap_guard(self):
        row = self.rows[115]
        left, (x, z, _) = row.soles
        for gap in range(-4, 13):
            moved = row._replace(soles=(left, (x, z, 949-gap)))
            if gap == 0:
                self.assertEqual(gate.projection(moved, self.b)[2], z)
            elif gap >= 8:
                self.assertEqual(gate.projection(moved, self.b)[2], left[1])
            else:
                with self.assertRaisesRegex(ValueError, 'unknown: contact'):
                    gate.projection(moved, self.b)
        with self.assertRaisesRegex(ValueError, 'unknown: no support'):
            gate.projection(row._replace(soles=(left[:2]+(824,), row.soles[1])), self.b)

    def test_inclusive_margin_guard(self):
        for i in range(-1000, 1001):
            result = 'unknown' if abs(i) <= 500 else ('outside' if i < 0 else 'inside')
            self.assertEqual(gate.margin_class(i/100), result)
        for v in (inf, -inf, nan):
            with self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.margin_class(v)

    def test_one_bad_observation(self):
        for f in (0, 44, 82, 115, 149, 191, 239):
            r = self.rows[f]
            for change in [dict(frame=-1), dict(pins=r.pins[:-1]), dict(missing='wrist'),
                           dict(pins=displaced(r.pins, 4, nan, 0)), dict(floor=949),
                           dict(grips=None), dict(cases=()), dict(marks=('iris', 'iris')),
                           dict(soles=((0, 0, 0),)*2)]:
                trial = self.rows.copy()
                trial[f] = r._replace(**change)
                self.assertTrue(verdict(self.b, trial).startswith('unknown:'))
        for rows in [self.rows[:-1], [None]*240, self.rows[::-1]]:
            self.assertTrue(verdict(self.b, rows).startswith('unknown:'))

    def test_aligned_feet_do_not_clear_a_limb(self):
        r = self.rows[115]
        for key, index, reason in [('pins', 2, 'limb'), ('pins', 11, 'limb'),
                                   ('pins', 0, 'body'), ('grips', 1, 'grip'), ('cases', 1, 'grip')]:
            trial = self.rows.copy()
            trial[115] = r._replace(**{key: displaced(getattr(r, key), index, 0, 9)})
            self.assertEqual(verdict(self.b, trial), f'{reason} geometry F115 (count: 1)')
            self.assertEqual(r.soles, trial[115].soles)

    def test_slow_creep_cannot_claim_stillness(self):
        trial = self.rows.copy()
        for f in range(82, 150):
            trial[f] = trial[f]._replace(pins=displaced(trial[f].pins, 0, (f-82)/16, 0))
        self.assertTrue(verdict(self.b, trial).startswith('unknown: unsteady'))

    def test_abrupt_motion_outside_holds(self):
        trial = self.rows.copy()
        trial[61] = trial[47]._replace(frame=61)
        self.assertTrue(verdict(self.b, trial).startswith('unknown: abrupt motion'))

    def test_encoded_substitutions(self):
        with TemporaryDirectory(dir=ROOT) as tmp:
            tests = strip(self.b, self.rows, Path(tmp))['checks']
        self.assertEqual(len(tests), 27)
        self.assertEqual(tests['untouched'], 'pass')
        self.assertEqual(tests['stance_unknown']['result'], 'unknown')
        self.assertEqual(tests['stance_outside']['result'], 'outside')
        self.assertTrue(tests['mask_spur'].startswith('unknown:'))

    def test_independent_seeks(self):
        first = draw(115, self.b)
        self.assertNotEqual(first.tobytes(), draw(115, self.alt).tobytes())
        self.assertNotEqual(first.tobytes(), draw(116, self.b).tobytes())
        self.assertEqual(first.tobytes(), draw(115, self.b).tobytes())
