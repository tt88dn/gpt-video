"""Projected inventory, letter-by-letter transfer, and insufficient evidence."""
from math import cos, nan, pi, sqrt
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import honeyfall as gate
from lab.core import bindings, checked, load
from lab.scenes.honeyfall import draw
from tools.honeyfall_pair import interventions, outcome


def analytic(duration):
    result = []
    cues = [(20, 26), (41, 14), (63, 38), (94, 14), (118, 38),
            (141, 26), (170, 38), (193, 26), (216, 14)]
    high, low = 110400, 17600
    for f in range(288):
        air = []
        for j, (a, s) in enumerate(cues):
            amt = s*400
            if f == a:
                high -= amt
            if f == a+duration:
                low += amt
            if a <= f < a+duration:
                t = (f-a)/(duration-1)
                r = sqrt(amt/pi)
                air.insert(0, gate.Drop(s, amt, round(540+48*cos(pi*(t-.5+j))),
                                        round(648+r+(624-2*r)*t*(.76+.24*t))))
        result.append(gate.Read(f, high, low, tuple(air), True))
    return result


class Honeyfall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('honeyfall')
        cls.fast = checked(dict(cls.b, flight_frames=32))
        cls.normal, cls.quick = analytic(48), analytic(32)

    def test_declared_clock_and_projection(self):
        for k in self.b:
            with self.subTest(key=k), self.assertRaisesRegex(ValueError, '^unknown:'):
                gate.validate({m: v for m, v in self.b.items() if k != m})
        for k, v in [('flight_frames', 35), ('flight_frames', 48.), ('view', 'perspective'),
                     ('initial_rows', [276., 44]), ('initial_rows', [44, 276]),
                     ('drop_rows', [26]*9), ('release_frames', [41, 20, 63, 94, 118, 141, 170, 193, 216]),
                     ('drop_rows', None), ('hint', 'automatic')]:
            with self.subTest(key=k), self.assertRaisesRegex(ValueError, '^unknown:'):
                gate.validate(dict(self.b, **{k: v}))

    def test_dependencies(self):
        self.assertTrue({'lab/motion/requirements.txt', 'lab/cases/honeyfall.py',
                         'lab/scenes/honeyfall.py', 'tools/honeyfall_pair.py',
                         'skills/honeyfall/SKILL.md'} <= bindings('honeyfall').keys())

    def test_wrong_or_missing_backend(self):
        self.addCleanup(gate.backend.cache_clear)
        photo = np.asarray(draw(65, self.b))
        for kw in [dict(side_effect=ImportError), dict(return_value='unknown')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata, 'version', **kw), self.assertRaisesRegex(
                    ValueError, '^unknown:'):
                gate.measure(65, self.b, photo)

    def test_distinct_clocks(self):
        for b, trial in [(self.b, self.normal), (self.fast, self.quick)]:
            info = gate.summarize(b, trial)
            self.assertEqual(info['observed_drop_frames'], b['flight_frames']*9)
            self.assertEqual([p[0] for p in info['releases_landings_rows']], b['release_frames'])
            self.assertEqual([p[1] for p in info['releases_landings_rows']],
                             [f+b['flight_frames'] for f in b['release_frames']])
            self.assertEqual(info['worst']['inventory_px2']['value'], 0)
        self.assertEqual(self.normal[0], self.quick[0])
        self.assertEqual(self.normal[-1], self.quick[-1])
        self.assertEqual(len(self.normal[65].flight), 3)
        self.assertEqual(len(self.quick[65].flight), 2)
        self.assertEqual(sum(d.area for d in self.normal[65].flight), 31200)

    def test_duration_not_inferred_from_candidate(self):
        for plan, wrong in [(self.b, self.quick), (self.fast, self.normal)]:
            self.assertEqual(outcome(plan, wrong), 'duration F20 (count: 9)')
            report = gate.assess(plan, wrong)
            self.assertEqual(report['errors']['duration'], self.b['release_frames'])
            self.assertFalse(report['errors']['inventory_px2'])

    def test_early_credit_same_paths_and_endpoints(self):
        for b, seq in [(self.b, self.normal), (self.fast, self.quick)]:
            trial = [r._replace(receiver=128000-r.donor) for r in seq]
            self.assertEqual((seq[0], seq[-1]), (trial[0], trial[-1]))
            self.assertEqual([r.flight for r in trial], [r.flight for r in seq])
            errors = gate.assess(b, trial)['errors']
            self.assertEqual(errors['receiver_px2'], list(range(20, 216+b['flight_frames'])))
            self.assertEqual(errors['inventory_px2'], errors['receiver_px2'])
            self.assertFalse(errors['donor_px2'] or errors['release_px2'] or errors['path_px'])

    def test_one_late_credit_two_bad_transitions(self):
        trial = self.normal.copy()
        trial[89] = trial[89]._replace(receiver=trial[88].receiver)
        errors = gate.assess(self.b, trial)['errors']
        self.assertEqual(errors['inventory_px2'], [89])
        self.assertEqual(errors['landing_px2'], [89, 90])
        self.assertFalse(errors['donor_px2'] or errors['release_px2'])

    def test_compensating_faults(self):
        trial = self.normal.copy()
        trial[65] = trial[65]._replace(donor=73600, receiver=23200)
        errors = gate.assess(self.b, trial)['errors']
        self.assertFalse(errors['inventory_px2'])
        for k in ('donor_px2', 'receiver_px2'):
            self.assertEqual(errors[k], [65])
        for k in ('release_px2', 'landing_px2'):
            self.assertEqual(errors[k], [65, 66])

    def test_guard_not_an_acceptance_band(self):
        for diff, tag in [(23, 'pass'), (24, 'unknown:'), (60, 'unknown:'), (61, 'donor_px2')]:
            trial = self.normal.copy()
            trial[0] = trial[0]._replace(donor=110400-diff)
            self.assertTrue(outcome(self.b, trial).startswith(tag))

    def test_measured_areas_not_snapped(self):
        trial = self.normal.copy()
        trial[65] = trial[65]._replace(flight=tuple(d._replace(area=d.area+60)
                                                   for d in trial[65].flight))
        info = gate.assess(self.b, trial)
        self.assertEqual(info['unknown']['inventory_px2'], [65])
        self.assertEqual(info['worst']['inventory_px2'], dict(frame=65, value=180))

    def test_remove_every_single_flight_observation(self):
        count = 0
        for b, seq in [(self.b, self.normal), (self.fast, self.quick)]:
            for f, r in enumerate(seq):
                for d in r.flight:
                    trial = seq.copy()
                    trial[f] = r._replace(flight=tuple(p for p in r.flight if p != d))
                    self.assertEqual(outcome(b, trial), f'unknown: track F{f} (count: 1)')
                    count += 1
        self.assertEqual(count, 720)

    def test_whole_event_hidden(self):
        trial = self.normal.copy()
        for f in range(20, 68):
            trial[f] = trial[f]._replace(flight=tuple(p for p in trial[f].flight if p.size != 26))
        self.assertEqual(outcome(self.b, trial), 'unknown: track F20 (count: 1)')

    def test_missing_measurements(self):
        for attr, missing in [('donor', None), ('receiver', None), ('lips', False), ('flight', None)]:
            trial = self.normal.copy()
            trial[65] = trial[65]._replace(**{attr: missing})
            self.assertTrue(outcome(self.b, trial).startswith('unknown:'))

    def test_corrupt_input(self):
        first = self.normal[65].flight[0]
        for change in (dict(frame=63), dict(donor=True), dict(receiver=-1), dict(lips=1),
                       dict(flight=[first]), dict(flight=(first, first)), dict(flight=(nan,)),
                       dict(flight=(first._replace(x=nan),)), dict(flight=(first._replace(size=22),)),
                       dict(flight=(first._replace(area=first.area-75),))):
            trial = self.normal.copy()
            trial[65] = trial[65]._replace(**change)
            self.assertTrue(outcome(self.b, trial).startswith('unknown:'))
        self.assertTrue(outcome(self.b, self.normal[:-1]).startswith('unknown:'))

    def test_local_interventions(self):
        for name, expected, pic in interventions(self.b):
            trial = self.normal.copy()
            trial[65] = gate.measure(65, self.b, np.asarray(pic))
            with self.subTest(case=name):
                actual = outcome(self.b, trial)
                self.assertTrue(actual.startswith(expected), actual)

    def test_renderer_seek_is_pure(self):
        first = draw(65, self.b).tobytes()
        self.assertNotEqual(first, draw(65, self.fast).tobytes())
        draw(287, self.b)
        self.assertEqual(first, draw(65, self.b).tobytes())
