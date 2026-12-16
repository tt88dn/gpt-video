"""A crossing can fall between two perfectly separated samples."""
from itertools import product
import json
from math import dist, hypot
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import frostline as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.frostline import draw, paint, ribbon
from tools.frostline_pair import BOXES, independent


class Frostline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('frostline')
        cls.rgb = np.asarray(draw(120,cls.b))
        cls.path = [tuple(ribbon(f,k,88) for k in (1,-1)) for f in range(240)]

    def test_source_contract(self):
        for field,value in (('interpolation','cubic'),('cuts',[120]),('plane',None),
                            ('identity',['mint-iris','coral-gold']),('radius_px',True),
                            ('radius_px',35.),('stagger_px',True),('stagger_px',96),
                            ('stagger_px',88.),('lens','pan')):
            with self.subTest(field=field),self.assertRaises(ValueError):
                checked(dict(self.b,**{field:value}))
        for field in ('interpolation','identity','plane','radius_px','cuts','stagger_px'):
            b = self.b.copy()
            del b[field]
            with self.assertRaises(ValueError):
                gate.assess(b,self.path)

    def test_backend_pinned(self):
        self.addCleanup(gate.backend.cache_clear)
        for kw in (dict(side_effect=ImportError),dict(return_value='4.13.0')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kw),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_raster_and_seek(self):
        for bad in (None,self.rgb[:60],self.rgb.astype(float)):
            with self.assertRaisesRegex(ValueError,'unknown: raster'):
                gate.measure(120,self.b,bad)
        for gap in (112,88):
            b = dict(self.b,stagger_px=gap)
            for f in (239,119,121,14,60,182,120):
                im = np.asarray(draw(f,b))
                self.assertEqual(gate.measure(f,b,im), tuple(ribbon(f,k,gap) for k in (1,-1)))
        self.assertTrue(np.array_equal(im,self.rgb))

    def test_non_displayed_minimum(self):
        mirrored = self.rgb.copy()
        mirrored[440:660,860:1060] = self.rgb[440:660,860:1060][::-1]
        path = self.path.copy()
        path[120] = gate.measure(120,self.b,mirrored)
        self.assertTrue(all(dist(*a)==dist(*z) for a,z in zip(self.path,path)))
        self.assertTrue(all((np.add(*a)==np.add(*z)).all() for a,z in zip(self.path,path)))
        data = gate.assess(self.b,path)
        self.assertTrue(data['every_sample_clear'])
        self.assertEqual((data['interval'],data['fraction'],data['minimum_px']),([119,120],.5,0))
        self.assertEqual(data['overlapping_intervals'],[119])
        with self.assertRaisesRegex(ValueError,'swept overlap F119 to F120'):
            gate.summarize(self.b,path)

    def test_checking_halfway_also_fails(self):
        path = self.path.copy()
        for shift,state in ((13,'clear'),(15,'unknown'),(16,'overlap')):
            path[120] = gate.measure(120,self.b,np.asarray(paint(120,self.b,shift)))
            measured = gate.assess(self.b,path)
            self.assertTrue(measured['every_sample_clear'])
            self.assertGreater(dist(*np.mean(path[119:121],axis=0)),71)
            self.assertEqual(gate.verdict(measured['minimum_px']),state)
        self.assertEqual(measured['fraction'],.725)
        self.assertEqual(measured['minimum_px'],68.305197)
        self.assertEqual(len(independent(path)),1)
        self.assertGreater(independent(path)[0][1],.5)

    def test_analytic_against_geometry(self):
        # Distance to the line is twice the triangle area divided by its base.
        vectors = list(product((-120,-70,-8,0,8,70,120),repeat=2))
        for p,q in product(vectors,repeat=2):
            u,v = q[0]-p[0],q[1]-p[1]
            if p[0]*u+p[1]*v>=0:
                expect = hypot(*p)
            elif q[0]*u+q[1]*v<=0:
                expect = hypot(*q)
            else:
                expect = abs(p[0]*q[1]-p[1]*q[0])/hypot(u,v)
            t,d = gate.closest(p,q)
            self.assertAlmostEqual(d,expect)
            self.assertAlmostEqual(gate.closest(q,p)[1],d)
            self.assertTrue(0<=t<=1)
            self.assertAlmostEqual(hypot(p[0]+u*t,p[1]+v*t),d)

    def test_common_clock_not_a_union_of_paths(self):
        # Both skaters cross the same point, one at .2, the other at .8.
        self.assertEqual(gate.closest((-40,160),(160,-40))[0],.5)
        self.assertEqual(gate.verdict(gate.closest((-40,160),(160,-40))[1]),'clear')
        self.assertEqual(gate.closest((80,1),(80,1)),(0.,hypot(80,1)))
        self.assertEqual(gate.closest((80,0),(81,0)),(0.,80.))
        self.assertEqual(gate.closest((80,0),(79,0)),(1.,79.))

    def test_tangency_is_not_clear(self):
        for d in (69,70,71):
            t,z = gate.closest((-200,d),(200,d))
            self.assertEqual((t,gate.verdict(z)),(.5,'unknown'))
        self.assertEqual(gate.verdict(68.99),'overlap')
        self.assertEqual(gate.verdict(71.01),'clear')

    def test_coverage(self):
        for name,(x,y,w,h) in BOXES.items():
            a = self.rgb.copy()
            a[y:y+h,x:x+w] = [20,32,58]
            with self.subTest(case=name),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(120,self.b,a)
        # Move the rink reference without covering it.
        with self.assertRaisesRegex(ValueError,'unknown: rink'):
            gate.measure(120,self.b,np.roll(self.rgb,3,axis=0))

    def test_contradictory_identity(self):
        a = self.rgb.copy()
        a[582:606,924:948] = self.rgb[494:518,972:996]
        with self.assertRaisesRegex(ValueError,'unknown: mint hat'):
            gate.measure(120,self.b,a)
        b = self.rgb.copy()
        b[420:500,1150:1230] = self.rgb[466:546,944:1024]
        with self.assertRaisesRegex(ValueError,'unknown: coral ring'):
            gate.measure(120,self.b,b)

    def test_missing_does_not_clear_or_erase(self):
        for f in range(240):
            path = self.path.copy()
            path[f] = None
            result = gate.assess(self.b,path)
            self.assertEqual(result['unknown_intervals'],[k for k in (f-1,f) if 0<=k<=238])
            self.assertFalse(result['every_sample_clear'])
        path[120] = ((984,594),(936,506))
        self.assertEqual(gate.assess(self.b,path)['overlapping_intervals'],[119])
        with self.assertRaisesRegex(ValueError,'swept overlap'):
            gate.summarize(self.b,path)
        with self.assertRaisesRegex(ValueError,'unknown: interval'):
            gate.summarize(self.b,[None]*240)

    def test_incomplete_invalid_and_wrong_brief(self):
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.assess(self.b,self.path[:-1])
        for reading in ((),17,((True,120),(322,600)),((1,2),(3,4,5)),((512,0),(0,1080)),
                        ((1,2),(float('nan'),7))):
            rows = self.path.copy()
            rows[100] = reading
            with self.assertRaisesRegex(ValueError,'unknown: malformed'):
                gate.assess(self.b,rows)
        with self.assertRaisesRegex(ValueError,'stagger'):
            gate.summarize(dict(self.b,stagger_px=112),self.path)

    def test_receipts(self):
        root = ROOT/'evidence/frostline'
        proof,pair,review = [json.loads((root/(k+'.json')).read_text()) for k in ('proof','paired','review')]
        self.assertEqual(bindings('frostline'),proof['inputs_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        self.assertEqual(proof['picture']['measurements'],pair['original']['verified'])
        self.assertEqual(pair['original']['verified'],gate.summarize(self.b,pair['trace']))
        self.assertTrue(np.array_equal(self.path,pair['trace']))
        self.assertEqual(pair['alternate']['verified']['gap_px'],42)
        self.assertEqual(pair['alternate']['wrong_brief_frames'],[119])
        self.assertEqual(pair['mirror']['reason'],proof['negative_control']['reason'])
        self.assertTrue(pair['mirror']['exact_rgb_mirror'])
        self.assertEqual(pair['mirror']['sample_distances_unchanged'],240)
        self.assertNotEqual(pair['mirror']['transfer']['status'],'clear')
        self.assertEqual(pair['close']['status'],'clear')
        self.assertEqual(pair['border']['status'],'unknown')
        for key in ('mirror','graze'):
            self.assertEqual(pair[key]['measurements']['overlapping_intervals'],[119])
            self.assertEqual(pair[key]['nominal_overlap_windows'][0][0],119)
        for key in (*BOXES,'duplicate','wrong_hat'):
            self.assertEqual(pair[key]['status'],'unknown')
            self.assertEqual(pair[key]['measurements']['unknown_intervals'],[119,120])
        for key in (*BOXES,'duplicate','wrong_hat','close','border','graze','mirror'):
            self.assertEqual(pair[key]['changed_frames'],[120])
            self.assertEqual(pair[key]['exact_pts'],240)
            self.assertEqual(pair[key]['unique_rgb_frames'],240)
        for key in ('proof','paired'):
            self.assertEqual(review[key+'_sha256'],sha(root/(key+'.json')))
        self.assertEqual(sha(root/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(root/'alternate.jpg'),pair['alternate_sheet_sha256'])
