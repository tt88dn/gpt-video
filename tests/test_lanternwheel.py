"""A matching revolution count cannot rescue a wrong local drive."""
from math import cos,pi
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import lanternwheel as gate
from lab.core import bindings, checked, load
from lab.scenes.lanternwheel import draw
from tools.lanternwheel_pair import exposures


def ideal(brief):
    """An analytic test ledger, not used to measure any delivery."""
    r=[250+66*cos(pi*min(70,max(0,min(f,239-f)-24))/70) for f in range(240)]
    w=[1/(28800+a*a+z*z) if brief['drive']=='free' else 1 for a,z in zip(r,r[1:])]
    a=np.r_[0.,np.cumsum(w)]*360*brief['turns_clockwise']/sum(w)
    u=((a+150)%360-180).tolist()
    return [gate.Reading(f,960,540,0,r[f],r[f],0,0,t,t,t,0,0) for f,t in enumerate(u)]


class Lanternwheel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('lanternwheel')
        cls.motor=checked(dict(cls.b,drive='motor'))
        cls.rows=ideal(cls.b)
        cls.img=np.asarray(draw(120,cls.b))

    def test_declarations(self):
        for key in self.b:
            b=self.b.copy()
            del b[key]
            with self.subTest(field=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.validate(b)
        for key,value in [('drive','auto'),('drive',None),('step_bound_deg',180),
                          ('turns_clockwise',True),('turns_clockwise',2.),('view','perspective'),
                          ('hub_inertia_per_mass_px2',0),('mass_ratio',True),('mass_ratio',2),
                          ('spin_rate',2)]:
            with self.subTest(field=key),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{key:value}))

    def test_dependencies(self):
        self.assertTrue({'lab/scenes/lanternwheel.py','lab/cases/lanternwheel.py',
                         'tools/lanternwheel_pair.py','lab/motion/requirements.txt',
                         'skills/lanternwheel/SKILL.md'}<=bindings('lanternwheel').keys())

    def test_native_backend(self):
        self.addCleanup(gate.backend.cache_clear)
        for mock in [dict(side_effect=ImportError),dict(return_value='0.1')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**mock),self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.measure(120,self.b,self.img)

    def test_analytic_profiles(self):
        for b in (self.b,self.motor):
            for n in (2,-2):
                plan=dict(b,turns_clockwise=n)
                summary=gate.summarize(plan,ideal(plan))
                self.assertLess(summary['worst']['phase_deg']['value'],1e-8)
                self.assertEqual(summary['steps'],239)
                self.assertAlmostEqual(summary['total_turn_deg'][2],360*n)

    def test_winding_and_alias(self):
        r=self.rows[120]
        for t in (-15.,15.,179.,180.):
            rows=self.rows.copy()
            rows[120]=r._replace(arm=t,violet=t,lime=t)
            with self.assertRaisesRegex(ValueError,'angular alias'):
                gate.summarize(self.b,rows)
        self.assertGreater(max(abs(np.diff([r.arm for r in self.rows]))),350)
        self.assertLess(max(gate.assess(self.b,self.rows)['signed_steps_deg']),5)

    def test_bad_ledger(self):
        for rows in (self.rows[:-1],[None]*240,list(reversed(self.rows)),
                     [self.rows[0]._replace(frame=i) for i in range(240)]):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,rows)
        for k,v in [('arm',float('nan')),('violet',None),('lime',22),('hub_x',961),
                    ('ice',False),('tip_error',1),('registration',-1)]:
            rows=self.rows.copy()
            rows[100]=rows[100]._replace(**{k:v})
            with self.subTest(key=k),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,rows)

    def test_motor_not_free(self):
        for b,rows in [(self.b,ideal(self.motor)),(self.motor,self.rows)]:
            report=gate.assess(b,rows)
            self.assertGreaterEqual(len(report['errors']['step_deg']),228)
            self.assertEqual(report['errors']['phase_deg'],list(range(1,239)))
            for k in ('position_px','lateral_px','turn_error_deg'):
                self.assertFalse(report['errors'][k])
            with self.assertRaisesRegex(ValueError,'step_deg F1'):
                gate.summarize(b,rows)

    def test_swap_conserves_endpoints(self):
        rows=self.rows.copy()
        rows[121],rows[122]=rows[122]._replace(frame=121),rows[121]._replace(frame=122)
        info=gate.assess(self.b,rows)
        self.assertEqual(info['errors']['step_deg'],[121,122,123])
        self.assertEqual(info['errors']['phase_deg'],[121,122])
        self.assertLess(info['signed_steps_deg'][121],0)
        self.assertAlmostEqual(sum(info['signed_steps_deg']),720)

    def test_use_both_measured_radii_for_inertia(self):
        for k in ('scarlet','ice'):
            rows=self.rows.copy()
            rows[120]=rows[120]._replace(**{k:191})
            report=gate.assess(self.b,rows)
            self.assertEqual(report['errors']['position_px'],[120])
            self.assertAlmostEqual(report['inertia_px2'][120],28800+191**2+184**2)

    def test_guard_band(self):
        rows=self.rows.copy()
        rows[120]=rows[120]._replace(ice=184.75)
        with self.assertRaisesRegex(ValueError,'unknown: position_px near limit'):
            gate.summarize(self.b,rows)
        rows[120]=rows[120]._replace(ice=184,ice_offset=.95)
        with self.assertRaisesRegex(ValueError,'unknown: lateral_px near limit'):
            gate.summarize(self.b,rows)

    def test_isolated_readings(self):
        for label,want,rgb in exposures(self.b):
            rows=self.rows.copy()
            with self.subTest(label=label):
                try:
                    rows[120]=gate.measure(120,self.b,rgb)
                    gate.summarize(self.b,rows)
                except ValueError as exc:
                    self.assertTrue(str(exc).startswith(want),str(exc))
                else:
                    self.assertEqual(want,'pass')

    def test_unchanged_ends_and_seek(self):
        for i in (0,239):
            self.assertEqual(draw(i,self.b).tobytes(),draw(i,self.motor).tobytes())
        self.assertNotEqual(draw(64,self.b).tobytes(),draw(64,self.motor).tobytes())
        self.assertTrue(np.array_equal(self.img,np.asarray(draw(120,self.b))))
