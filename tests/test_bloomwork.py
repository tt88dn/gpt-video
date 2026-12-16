"""Shot-level motion tests. The encoded controls run in tools.bloomwork_pair."""
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import bloomwork as gate
from lab.core import checked,load
from lab.scenes import bloomwork as scene


def ideal(b):
    return [dict(angles=angles,orbit=.1,phases=gate.wrap(angles*[24,18]/360),
                 weakest=.3,individual=.005,contact=(2.1,6,38))
            for angles in gate.design(b)]


class Timing(unittest.TestCase):
    def setUp(self):
        self.b=load('bloomwork')

    def test_direction_and_turn_contract(self):
        for t in (199,281,259.0,False,None):
            with self.assertRaisesRegex(ValueError,'turn_frame'):
                checked(dict(self.b,turn_frame=t))
        with self.assertRaisesRegex(ValueError,'first direction'):
            checked(dict(self.b,first_direction='right'))
        for direction in ('clockwise','counterclockwise'):
            b=checked(dict(self.b,first_direction=direction,turn_frame=255))
            result=gate.summarize(b,ideal(b))
            self.assertEqual(result['turn_frame'],255)
            self.assertEqual(result['winding_deg'],
                             [450,-600] if direction=='clockwise' else [-450,600])

    def test_complete_tooth_slip_matches_repeating_teeth_not_petals(self):
        rows=ideal(self.b)
        for p in rows:
            p['angles'][1]+=20
        data=gate.diagnostics(self.b,rows)
        self.assertLess(data['mesh_pitch'].max(),1e-10)
        self.assertLess(data['step_deg'].max(),1e-10)
        self.assertLess(data['registration_pitch'].max(),1e-10)
        with self.assertRaisesRegex(ValueError,'ruby angle F0:'):
            gate.summarize(self.b,rows)

    def test_one_frame_rim_error_despite_correct_body(self):
        rows=ideal(self.b)
        rows[240]['phases'][1]+=.04
        with self.assertRaisesRegex(ValueError,'tooth phase F240:'):
            gate.summarize(self.b,rows)

    def test_one_contact_miss_or_unknown_blade(self):
        for key,bad,why in [('contact',(8.1,5,41),'contact profile F5:'),
                            ('contact',(2.5,1,41),'mesh overlap F5'),
                            ('weakest',.15,'unknown: incomplete tooth F5'),
                            ('individual',.05,'individual tooth phase F5:'),
                            ('individual',np.nan,'unknown: non-finite')]:
            rows=ideal(self.b)
            rows[5][key]=bad
            with self.assertRaisesRegex(ValueError,why):
                gate.summarize(self.b,rows)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,ideal(self.b)[:-1])

    def test_no_unpinned_cv_fallback(self):
        gate.backend.cache_clear()
        with patch.object(gate.metadata,'version',return_value='0.0.0'):
            with self.assertRaisesRegex(ValueError,'unknown:.*lab/motion|unknown:.*requires'):
                gate.backend()
        gate.backend.cache_clear()


class DecodedFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Optical tests must run with the documented dependency, never quietly
        # fall back to the artist's poses when OpenCV cannot load.
        cls.b=load('bloomwork')
        cls.at_zero=np.asarray(scene.draw(0,cls.b))

    def test_read_full_turn_despite_out_of_order_seek(self):
        b=checked(dict(self.b,first_direction='counterclockwise',turn_frame=262))
        design=gate.design(b)
        for f in (0,262,129,263,359,261,0):
            probe=gate.measure(f,b,np.asarray(scene.draw(f,b)))
            self.assertLess(np.max(np.abs(gate.wrap(probe['angles']-design[f],360))),gate.RUBY_DEG)
            self.assertLess(abs(gate.wrap(sum(probe['phases'])-.5)),gate.MESH_PITCH)
            self.assertLess(probe['contact'][0],gate.CONTACT_PX)

    def test_hidden_or_duplicated_ruby_never_gets_an_angle(self):
        for duplicate in (False,True):
            rgb=self.at_zero.copy()
            if duplicate:
                rgb[730:780,647:697]=rgb[309:359,647:697]
            else:
                rgb[309:359,647:697]=0
            with self.assertRaisesRegex(ValueError,'unknown: ruby 1'):
                gate.measure(0,self.b,rgb)

    def test_contact_covered_even_when_free_arcs_survive(self):
        rgb=self.at_zero.copy()
        rgb[532:543,1014:1098]=0
        with self.assertRaisesRegex(ValueError,'unknown: mesh edge'):
            gate.measure(0,self.b,rgb)

    def test_blocked_tooth_ring_is_not_a_pass(self):
        rgb=self.at_zero.copy()
        rgb[222:851,1550:1700]=0
        rgb[221:360,1050:1660]=0
        with self.assertRaisesRegex(ValueError,'unknown: tooth ring 2'):
            gate.measure(0,self.b,rgb)
