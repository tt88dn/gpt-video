"""An emitter, the previous tap and the two current reed responses are separate clocks."""
from math import asin, cos, pi, sin
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import reedcall as gate
from lab.core import bindings, checked, load
from lab.scenes.reedcall import draw
from tools.reedcall_pair import exposures


def ideal(east=0,follow=False):
    """Analytic observations with explicit onset labels; never used by a delivery check."""
    when={0:((57,191),(71,177)),1:((68,205),(62,170)),2:((84,172),(52,204))}
    rows=[]
    for f in range(240):
        a=(f-14)*pi/120
        xy=(960+102*sin(a-asin(35/102)),540-36*cos(a))
        second=f>=134
        age=f-(134 if second else 14)
        pin=('blue' if second else 'violet') if 0<=age<4 else 'lime'
        h=None
        if 0<=age<=88:
            x,y=xy if follow else ((995 if second else 925)+age*east,576 if second else 504)
            h=gate.Ring(x,y,30+age*5,6.3)
        lamps=tuple(any(0<=f-t<24 for t in times) for times in when[2 if follow else east])
        rows.append(gate.Reading(f,pin,xy,h,(684,540),(1236,540),lamps))
    return rows


class Reedcall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('reedcall')
        cls.east=checked(dict(cls.b,east_px_per_frame=1))
        cls.base=ideal()

    def test_declared_clock(self):
        for field in self.b:
            b=self.b.copy()
            del b[field]
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.validate(b)
        for field,value in [('view','side'),('east_px_per_frame',True),
                            ('east_px_per_frame','auto'),('east_px_per_frame',None),
                            ('east_px_per_frame',1.),('east_px_per_frame',-1),
                            ('front_px_per_frame',0),('initial_radius_px',31),
                            ('light_frames',1),('current','fit')]:
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{field:value}))

    def test_receipt_inputs(self):
        self.assertTrue({'lab/scenes/reedcall.py','lab/cases/reedcall.py',
                         'tools/reedcall_pair.py','lab/motion/requirements.txt',
                         'skills/reedcall/SKILL.md'}<=bindings('reedcall').keys())

    def test_no_backend_no_pass(self):
        self.addCleanup(gate.backend.cache_clear)
        rgb=np.asarray(draw(14,self.b))
        for mock in [dict(side_effect=ImportError),dict(return_value='0.1')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**mock),self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.measure(14,self.b,rgb)

    def test_analytic_clocks(self):
        for i,b in enumerate([self.b,self.east]):
            result=gate.summarize(b,ideal(i))
            self.assertEqual(result['growth_steps'],176)
            self.assertEqual(result['light_checks'],480)
            self.assertEqual(result['events'][0]['observed_order'][0],'gold' if i else 'rose')
            self.assertEqual(result['events'][1]['observed_order'][0],'gold')
            self.assertLess(result['worst']['origin_px']['value'],1e-8)

    def test_do_not_fit_a_current(self):
        for plan,rows in [(self.east,self.base),(self.b,ideal(1))]:
            info=gate.assess(plan,rows)
            self.assertEqual(len(info['errors']['origin_px']),174)
            self.assertEqual(info['errors']['order'],[14])
            for k in ('radius_px','growth_px','rose_response','gold_response'):
                self.assertEqual(info['errors'][k],[])
            with self.assertRaisesRegex(ValueError,'origin_px'):
                gate.summarize(plan,rows)

    def test_growth_is_not_causality(self):
        rows=ideal(follow=True)
        errors=gate.assess(self.b,rows)['errors']
        self.assertEqual(errors['order'],[14,134])
        self.assertEqual(errors['rose_contact'],[84,172])
        self.assertEqual(errors['gold_contact'],[52,204])
        self.assertEqual(len(errors['origin_px']),176)
        for k in ('rose','gold'):
            self.assertFalse(errors[k+'_response'])
            self.assertEqual(len(errors[k+'_brief']),86)
        self.assertFalse(errors['growth_px'] or errors['radius_px'])

    def test_crossings_require_observed_sides(self):
        self.assertEqual(gate.crossing(np.array([3.,-2.,-7.]),14)['frame'],15)
        for values in [[-.9,-4],[10,5],[1.2,-.60],[.60,-1.2],[4,0,-5],
                       [2,-3,4,-2],[3,float('nan'),-2],[1]]:
            with self.subTest(gaps=values),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.crossing(np.array(values),14)

    def test_second_frame_and_release(self):
        for f,k,tip in [(58,0,'rose'),(71,1,'gold'),(80,0,'rose'),(81,0,'rose'),
                        (178,1,'gold'),(205,0,'rose'),(214,0,'rose'),(239,1,'gold')]:
            rows=self.base.copy()
            bits=list(rows[f].lights)
            bits[k]=not bits[k]
            rows[f]=rows[f]._replace(lights=tuple(bits))
            errors=gate.assess(self.b,rows)['errors']
            self.assertEqual(errors[tip+'_response'],[f])
            self.assertEqual(errors[tip+'_brief'],[f])
            self.assertFalse(errors[tip+'_contact'])

    def test_missing_or_duplicate_evidence(self):
        for f,change in [(14,dict(pin='blue')),(15,dict(pin='lime')),(132,dict(pin='blue')),
                         (103,dict(front=self.base[102].front)),(80,dict(front=None)),
                         (134,dict(emitter=None)),(0,dict(gold=(np.nan,540))),
                         (24,dict(frame=23)),(90,dict(lights=(1,0))),
                         (14,dict(front=self.base[14].front._replace(radius=float('inf'))))]:
            rows=self.base.copy()
            rows[f]=rows[f]._replace(**change)
            with self.subTest(frame=f),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,rows)
        with self.assertRaisesRegex(ValueError,'unknown:'):
            gate.summarize(self.b,self.base[1:])

    def test_observed_tap_not_the_script(self):
        rows=self.base.copy()
        rows[14]=rows[14]._replace(emitter=(925,507))
        info=gate.assess(self.b,rows)
        self.assertEqual(info['errors']['skater_px'],[14])
        self.assertEqual(info['errors']['origin_px'],list(range(14,103)))
        self.assertFalse(info['errors']['radius_px'])

    def test_borderline_origin(self):
        rows=self.base.copy()
        rows[34]=rows[34]._replace(front=rows[34].front._replace(y=505))
        with self.assertRaisesRegex(ValueError,'unknown: origin_px'):
            gate.summarize(self.b,rows)

    def test_isolated_images(self):
        for label,f,want,img in exposures(self.b):
            rows=self.base.copy()
            with self.subTest(label=label):
                try:
                    rows[f]=gate.measure(f,self.b,np.asarray(img))
                    gate.summarize(self.b,rows)
                except ValueError as exc:
                    self.assertTrue(str(exc).startswith(want),str(exc))
                else:
                    self.assertEqual(want,'pass')

    def test_seeking(self):
        first=draw(62,self.b)
        self.assertNotEqual(first.tobytes(),draw(62,self.east).tobytes())
        self.assertEqual(first.tobytes(),draw(62,self.b).tobytes())
        self.assertEqual(draw(14,self.b).tobytes(),draw(14,self.east).tobytes())
