"""The topology check, declared order and exposure clock are independent questions."""
from itertools import permutations, product
from math import cos, isclose, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import silverloop as gate
from lab.core import ROOT, bindings, checked, load
from lab.scenes.silverloop import draw
from tools.silverloop_pair import EDITS, outcome, strip


def analytic(tokens):
    rows = []
    for letter in tokens:
        x = 620 if letter.upper() == 'A' else 1300
        for i in range(73):
            k = i/73
            a = 2*pi*k*k*(3-2*k)*(1 if letter.isupper() else -1)
            tip = (x+(960-x)*cos(a), 540+(960-x)*sin(a))
            rows.append(gate.Read(len(rows), (620, 540), (1300, 540), tip))
    rows.append(rows[0]._replace(frame=len(rows)))
    return rows


class Silverloop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('silverloop')
        cls.undo = checked(dict(cls.b, route='undo'))
        cls.rows, cls.alternate = analytic('ABab'), analytic('AaBb')

    def test_supported_assumptions(self):
        for k in self.b:
            with self.subTest(key=k), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.validate({m: v for m, v in self.b.items() if m != k})
        for k, v in [('route', 'auto'), ('route', []), ('route', 'AABB'),
                     ('steps_per_visit', 73.), ('steps_per_visit', True), ('steps_per_visit', 72),
                     ('camera', 'moving'), ('id', 'custom'), ('path_bound_px_per_second', 2881),
                     ('path_bound_px_per_second', None), ('audio', 0), ('automatic', True)]:
            with self.subTest(key=k), self.assertRaisesRegex(ValueError, 'unknown:'):
                gate.validate(dict(self.b, **{k: v}))

    def test_dependencies(self):
        self.assertTrue({'lab/scenes/silverloop.py', 'lab/cases/silverloop.py',
                         'tools/silverloop_pair.py', 'lab/motion/requirements.txt',
                         'skills/silverloop/SKILL.md'} <= bindings('silverloop').keys())

    def test_pinned_backend(self):
        self.addCleanup(gate.backend.cache_clear)
        rgb = np.zeros((1080, 1920, 3), 'uint8')
        for kwargs in [dict(side_effect=ImportError), dict(return_value='4.9.0')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata, 'version', **kwargs), self.assertRaisesRegex(
                    ValueError, 'unknown:'):
                gate.measure(0, self.b, rgb)

    def test_cascaded_free_reduction(self):
        for n in range(7):
            for letters in product('ABab', repeat=n):
                s = ''.join(letters)
                while True:
                    shortened = s.replace('Aa', '').replace('Bb', '').replace('aA', '').replace('bB', '')
                    if shortened == s:
                        break
                    s = shortened
                self.assertEqual(gate.reduce_word(letters), s)
        self.assertEqual(gate.reduce_word('ABa'), 'ABa')
        self.assertEqual(gate.reduce_word('ABba'), '')
        self.assertEqual(gate.reduce_word('ABab'), 'ABab')
        with self.assertRaisesRegex(ValueError, 'unknown:'):
            gate.reduce_word('AXa')

    def test_all_balanced_visit_permutations(self):
        acceptable, empty = [], []
        for tokens in permutations('ABab'):
            seq = analytic(tokens)
            report = gate.assess(self.b, seq)
            self.assertEqual(report['letters'], ''.join(tokens))
            self.assertEqual(report['net_turns'], [0, 0])
            self.assertFalse(report['phase_errors'] or report['cue_errors'])
            self.assertEqual([m[0] for m in report['crossings']], [36, 109, 182, 255])
            if not report['reduced']:
                empty.append(tokens)
            for b in [self.b, self.undo]:
                if outcome(b, seq) == 'pass':
                    acceptable.append((b['route'], ''.join(tokens)))
        self.assertEqual(len(empty), 16)
        self.assertCountEqual(acceptable, [('interleave', 'ABab'), ('undo', 'AaBb')])

    def test_closed_routes_same_endpoints(self):
        self.assertEqual((self.rows[0], self.rows[-1]), (self.alternate[0], self.alternate[-1]))
        self.assertEqual(outcome(self.b, self.alternate), 'pattern empty not ABab')
        self.assertEqual(outcome(self.undo, self.rows), 'pattern ABab not empty')
        self.assertEqual(outcome(self.undo, analytic('ABba')), 'visits ABba not AaBb')

    def test_permutation_controls(self):
        for k, parts in EDITS.items():
            idx = [f for i, j in parts for f in range(i, j)]
            self.assertEqual(sorted(idx), list(range(293)))
            trial = [self.rows[f]._replace(frame=i) for i, f in enumerate(idx)]
            report = gate.assess(self.b, trial)
            self.assertEqual(report['letters'], dict(exchange='AaBb', nested='ABba', slip='ABab')[k])
            self.assertEqual(report['phase_errors'], [79, 80] if k == 'slip' else [])
            self.assertFalse(report['cue_errors'])

    def test_stops_and_endpoint(self):
        for rows in [self.rows, self.alternate]:
            for f in (0, 73, 146, 219, 292):
                self.assertEqual(rows[f].tip, (960, 540))
        trial = self.rows.copy()
        trial[-1] = trial[-1]._replace(tip=(958, 540))
        self.assertEqual(outcome(self.b, trial), 'unknown: open path')
        trial = [r._replace(tip=(960, 540)) for r in self.rows]
        self.assertTrue(outcome(self.undo, trial).startswith('expected one'))

    def test_missing_every_single_observation(self):
        for b, orig in [(self.b, self.rows), (self.undo, self.alternate)]:
            for f, r in enumerate(orig):
                for key in ('rose', 'jade', 'tip'):
                    trial = orig.copy()
                    trial[f] = r._replace(**{key: None})
                    self.assertEqual(outcome(b, trial), f'unknown: {key} F{f}')

    def test_bad_samples(self):
        for trial in [self.rows[:-1], list(reversed(self.rows)), [None]*293]:
            self.assertTrue(outcome(self.b, trial).startswith('unknown:'))
        for change in [dict(rose=(620, float('nan'))), dict(jade=(1300, float('inf'))),
                       dict(tip=(True, 540)), dict(tip=(960,)), dict(tip=[960, 540]),
                       dict(frame=79), dict(rose=(621, 540)), dict(tip=(-1, 1))]:
            trial = self.rows.copy()
            trial[12] = trial[12]._replace(**change)
            self.assertTrue(outcome(self.b, trial).startswith('unknown:'))

    def test_ray_direction_and_confidence(self):
        pins = np.array([[620, 540], [1300, 540]])
        for x, y, expected in [(280, 518, 'A'), (280, 562, 'a'), (1640, 562, 'B'),
                                (1640, 518, 'b'), (850, 562, '')]:
            path = np.array([[x, 1080-y], [x, y]])
            self.assertEqual(''.join(e[-1] for e in gate.crossings(path, pins)), expected)
        for y in (536, 540, 544):
            with self.assertRaisesRegex(ValueError, 'unknown: uncertain ray'):
                gate.crossings(np.array([[280, 561], [280, y]]), pins)

    def test_clearance_and_sampling(self):
        for point, expected in [((415, 540), 'near button'), ((1250, 540), 'near button'),
                                ((1006, 540), 'sampling bound')]:
            trial = self.rows.copy()
            trial[1] = trial[1]._replace(tip=point)
            self.assertTrue(outcome(self.b, trial).startswith('unknown: '+expected))
        self.assertLess(340*3*pi/73, 2880/60)

    def test_phase_guard(self):
        for px, prefix in [(1, 'pass'), (1.5, 'unknown:'), (2.5, 'unknown:'), (3, 'phase_errors')]:
            trial = self.rows.copy()
            trial[73] = trial[73]._replace(tip=(960+px, 540))
            self.assertTrue(outcome(self.b, trial).startswith(prefix))

    def test_one_offset_cue(self):
        # Retiming a small interval keeps the same order but delays a cut.
        trial = self.rows.copy()
        for f in range(29, 45):
            x, y = trial[f].tip
            trial[f] = trial[f]._replace(tip=(x, y+max(0, 5.5-1.4*(abs(36.5-f)-.5))))
        info = gate.assess(self.b, trial)
        self.assertEqual(info['cue_errors'], [37])
        self.assertEqual(info['reduced'], 'ABab')
        self.assertTrue(isclose(info['crossings'][0][2], 36.625, abs_tol=.002))

    def test_single_frame_interventions(self):
        # The calibrated marker profile expects delivery pixels, not pre-codec artwork.
        with TemporaryDirectory(dir=ROOT) as tmp:
            info = strip(self.b, self.rows, Path(tmp))
        self.assertEqual(len(info['results']), 17)
        self.assertEqual(info['results']['original'], 'pass')
        self.assertEqual(info['results']['loose_white_glint'], 'pass')

    def test_seek_and_reversal(self):
        start = draw(0, self.b).tobytes()
        self.assertEqual(start, draw(292, self.b).tobytes())
        for f in (79, 110, 132):
            self.assertEqual(draw(f, self.b).tobytes(), draw(f+73, self.undo).tobytes())
        self.assertEqual(start, draw(0, self.b).tobytes())
