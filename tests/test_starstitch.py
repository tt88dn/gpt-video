"""Changing the lens must neither fake nor conceal a puppet step."""
from copy import deepcopy
from math import radians, cos, sin
import unittest

import numpy as np

from lab.core import load,checked
from lab.cases.starstitch import measure, summarize
from lab.scenes.starstitch import draw


class StarstitchTests(unittest.TestCase):
    def setUp(self):
        self.b = load('starstitch')

    def read(self,f,b=None):
        b = self.b if b is None else b
        return measure(f,b,np.asarray(draw(f,b)))

    def sequence(self):
        # Idealised board measurements allow isolated timing mutations.
        rows = []
        for i in range(self.b['frames']):
            a = self.b['angles_deg'][(i//self.b['hold'])%30]
            u = radians(a)
            rows.append(dict(axis=410-i*.4,span=290+i*.1,drift=0,
                             local=196*complex(cos(u),-sin(u)), angle=a,radius=196))
        return rows

    def test_bad_sheet_or_untrackable_camera(self):
        for k,v in [('hold',True),('hold',2),('sweep_px',80),('push_percent',81),
                    ('angles_deg',self.b['angles_deg'][:-1])]:
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):
                checked(dict(self.b,**{k:v}))
        for k,v in [(0,-4),(1,-12.5),(7,70),(10,32)]:
            b = deepcopy(self.b)
            b['angles_deg'][k] = v
            with self.subTest(k=k),self.assertRaises(ValueError):
                checked(b)

    def test_registered_cuff_survives_camera_edit(self):
        b = checked(dict(self.b, sweep_px=110, push_percent=10))
        for f in (0,160,359):
            a,d = self.read(f),self.read(f,b)
            self.assertLess(abs(a['local']-d['local']),1)
        self.assertGreater(abs(a['span']-d['span']),4)
        # Feeding a separately moved camera to the wrong brief is not a pass.
        with self.assertRaisesRegex(ValueError,'camera mark'):
            measure(0,self.b,np.asarray(draw(0,b)))

    def test_intentional_hold_and_seek(self):
        f = 40*self.b['hold']
        before = np.asarray(draw(f,self.b))
        self.read(0)
        self.assertTrue(np.array_equal(before,np.asarray(draw(f,self.b))))
        p = self.read(f)
        q = self.read(f+self.b['hold']-1)
        self.assertLess(abs(p['local']-q['local']),1.5)
        self.assertGreater(abs(p['local']-self.read(f-1)['local']),20)
        self.assertGreater(p['axis']-q['axis'],.6)

    def test_lens_freeze_not_a_pose_failure(self):
        rows = self.sequence()
        for j in range(68,73):
            rows[j]['axis'] = rows[68]['axis']
        with self.assertRaisesRegex(ValueError,'camera stalled'):
            summarize(self.b,rows)

    def test_single_early_change_and_one_skipped_exposure(self):
        h = self.b['hold']
        rows = self.sequence()
        self.assertEqual(summarize(self.b,rows)['measured_pose_boundaries'],360//h-1)
        def steal(i,j):
            rows[i].update({k:rows[j][k] for k in ('local','angle')})
        f = 40*h
        steal(f-1,f)
        with self.assertRaisesRegex(ValueError,'off-sheet movement.*early=\\['+str(f-1)):
            summarize(self.b,rows)
        rows = self.sequence()
        for i in range(f,f+h):
            steal(i,f-1)
        with self.assertRaisesRegex(ValueError,'one skipped exposure'):
            summarize(self.b,rows)

    def test_lost_cuff_and_blink_order(self):
        pic = np.asarray(draw(0,self.b)).copy()
        pic[906:1340,680:937] = 0
        with self.assertRaisesRegex(ValueError,'cuff button lost'):
            measure(0,self.b,pic)
        # Both eyes must be open after painting the moving sleeve's source crop.
        a = np.asarray(draw(0,self.b))
        for x in [356,585]:
            self.assertGreater(float(np.mean(a[843:887,x-18:x+18,0]<90)),.7)
