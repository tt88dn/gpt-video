"""A parallel pair of outside stripes is not a proof of correct refraction."""
import json
from math import asin, cos, degrees, radians, sin, tau
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import mothglass as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.mothglass import draw, path
from tools.mothglass_pair import COVERS, direct


class Mothglass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('mothglass')
        cls.other=checked(dict(cls.b,index_ratio=1.25))
        cls.raw=np.asarray(draw(60,cls.b))
        cls.r=gate.measure(60,cls.b,cls.raw)
        cls.flat=np.asarray(draw(0,cls.b))

    def result(self,r,b=None):
        rows=[None]*240
        rows[60]=r
        flags=gate.assess(b or self.b,rows)
        self.assertEqual(len(flags.pop('missing')),239)
        return {k:v for k,v in flags.items() if v}

    def test_parameters(self):
        for name,value in [('swing_deg',36.),('swing_deg',34),('thickness_px',False),
                           ('view','tilted'),('index_ratio',1.333),('index_ratio',float('nan')),
                           ('index_ratio','1.5'),('index_ratio',True),('target',0)]:
            with self.subTest(field=name),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{name:value}))
        for name in self.b:
            partial=self.b.copy()
            del partial[name]
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(60,partial,self.raw)

    def test_hash_all_moving_parts(self):
        deps=bindings('mothglass')
        for name in ('lab/motion/requirements.txt','tools/mothglass_pair.py',
                     'skills/mothglass/SKILL.md','lab/scenes/mothglass.py','lab/cases/mothglass.py'):
            self.assertEqual(deps[name],sha(ROOT/name))

    def test_missing_backend(self):
        self.addCleanup(gate.backend.cache_clear)
        for mode in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**mode),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_finite_intersections(self):
        for b in (self.b,self.other):
            for f in range(240):
                theta,lamp,p,q,target=path(f,b)
                n=np.array([cos(theta),sin(theta)])
                self.assertAlmostEqual((np.array(p)-[960,540])@n,-176)
                self.assertAlmostEqual((np.array(q)-[960,540])@n,176)
                self.assertEqual(target[1],q[1])
                self.assertEqual(lamp[1],p[1])
                a=asin(sin(theta)/b['index_ratio'])
                self.assertAlmostEqual(q[1]-p[1],352*sin(theta-a)/cos(a))
                _,same,start,end,finish=path(f,b,True)
                self.assertEqual((lamp,p),(same,start))
                self.assertAlmostEqual((np.array(end)-[960,540])@n,176)
                self.assertAlmostEqual(q[1]-540,540-finish[1])

    def test_normal_views_are_not_identifying(self):
        for f in (0,120):
            same=np.asarray(draw(f,self.b))
            self.assertTrue(np.array_equal(same,np.asarray(draw(f,self.other))))
            self.assertTrue(np.array_equal(same,np.asarray(draw(f,self.b,True))))
            for b in (self.b,self.other):
                q=gate.measure(f,b,same)
                self.assertLess(abs(q.offset),.85)
                with self.assertRaisesRegex(ValueError,'unknown: insufficient views'):
                    gate.summarize(b,[q._replace(frame=k) for k in range(240)])

    def test_each_bend_both_tilts(self):
        for b in (self.b,self.other):
            for f in (180,17,60,239):
                rgb=np.asarray(draw(f,b))
                r=gate.measure(f,b,rgb)
                self.assertAlmostEqual(r.front,36*sin(tau*f/240),delta=.13)
                self.assertAlmostEqual(r.middle,r.front-degrees(asin(sin(radians(r.front))/
                                                                    b['index_ratio'])),delta=.12)
                self.assertAlmostEqual(r.offset,r.predicted,delta=.85)
                self.assertLess(max(map(abs,gate.residuals(r))),.004)
                self.assertLess(abs(r.entry),.85)
                self.assertLess(abs(r.exit),.85)
        self.assertTrue(np.array_equal(np.asarray(draw(60,self.b)),self.raw))

    def test_parallel_shortcut(self):
        r=gate.measure(60,self.b,np.asarray(draw(60,self.b,True)))
        self.assertAlmostEqual(r.incident,r.emergent,delta=.12)
        self.assertAlmostEqual(self.r.offset,-r.offset,delta=.85)
        self.assertGreater(abs(r.offset-r.predicted),170)
        self.assertEqual(self.result(r),dict(bend_in=[60],bend_out=[60],offset=[60]))

    def test_wrong_material(self):
        for actual,declared in [(self.b,self.other),(self.other,self.b)]:
            rgb=np.asarray(draw(60,actual))
            good=gate.measure(60,actual,rgb)
            bad=gate.measure(60,declared,rgb)
            self.assertEqual(self.result(good,actual),{})
            self.assertEqual(self.result(bad,declared),dict(bend_in=[60],bend_out=[60],offset=[60]))
            self.assertAlmostEqual(good.offset,bad.offset)
            self.assertGreater(abs(good.predicted-bad.predicted),29)
            with self.assertRaisesRegex(ValueError,'unknown:'):
                self.result(good,declared)

    def test_second_estimator(self):
        for image in (self.raw,self.flat,np.asarray(draw(180,self.b,True))):
            r=gate.measure(60,self.b,image)
            observed=direct(image,1.5)
            for key in ('front','back','middle','offset','predicted'):
                self.assertAlmostEqual(observed[key],getattr(r,key),delta=1.)

    def test_missing_surfaces_and_guides(self):
        for name,(x,y,w,h) in COVERS.items():
            img=self.raw.copy()
            img[y:y+h,x:x+w]=[16,14,38]
            with self.subTest(missing=name),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(60,self.b,img)
        cut=self.flat.copy()
        cut[534:547,775:776]=0
        with self.assertRaisesRegex(ValueError,'unknown:'):
            gate.measure(0,self.b,cut)

    def test_ambiguous_ink(self):
        for colour in [(57,255,233),(255,207,35),(255,251,224),(255,68,124)]:
            img=self.raw.copy()
            img[411:425,590:715]=colour
            with self.subTest(ink=colour),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(60,self.b,img)

    def test_one_contact_or_phase(self):
        for name in ('entry','exit','spark'):
            q=self.r._replace(**{name:-4})
            self.assertEqual(self.result(q),{name:[60]})
        q=gate.measure(60,self.b,np.asarray(draw(180,self.b)))
        self.assertEqual(self.result(q),dict(phase=[60]))
        self.assertEqual(self.result(self.r),{})

    def test_guard_band(self):
        for sign in (1,-1):
            for value,why in ((.84,None),(.85,'boundary'),(1.49,'boundary'),
                              (1.5,'boundary'),(1.51,'exit')):
                r=self.r._replace(exit=sign*value)
                self.assertEqual(self.result(r),{why:[60]} if why else {})
                r=self.r._replace(predicted=0.,offset=sign*value)
                if why=='exit':
                    why='offset'
                self.assertEqual(self.result(r),{why:[60]} if why else {})

    def test_degenerate_view_and_raster(self):
        for frame in (-1,True,60.,240):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(frame,self.b,self.raw)
        for img in (None,self.raw[:,::2],self.raw.astype(float),np.zeros_like(self.raw)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(60,self.b,img)
        first,_=gate.strips(self.raw,'face')
        with self.assertRaisesRegex(ValueError,'unknown: grazing'):
            gate.hit(first,first)

    def test_no_missing_or_corrupt_ledger(self):
        for rows in ([],[None]*240,[self.r]*240):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,rows)
        for name,value in (('front',float('nan')),('back',float('inf')),('centre',-1),
                           ('frame',59),('predicted',False),('length_error',-1),('thickness',99)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                self.result(self.r._replace(**{name:value}))

    def test_review(self):
        root=ROOT/'evidence/mothglass'
        review=json.loads((root/'review.json').read_text())
        data=json.loads((root/'paired.json').read_text())
        self.assertEqual(review['paired_sha256'],sha(root/'paired.json'))
        self.assertEqual(data['proof_sha256'],sha(root/'proof.json'))
        self.assertEqual(data['comparison_sha256'],sha(root/'comparison.jpg'))
        self.assertEqual(data['independent_scans'],960)
        self.assertEqual(data['changed_rgb_frames'],[120])
        self.assertEqual(data['straight_frames'],[0,120])
        cases=data['deliveries']
        for label in ('dense','haze'):
            self.assertFalse(any(cases[label]['faults'].values()))
            self.assertLess(cases[label]['max_offset_error_px'],.85)
            self.assertGreaterEqual(cases[label]['under_other_brief']['offset'],225)
        for name in ('offset','bend_in','bend_out'):
            self.assertEqual(cases['reverse']['faults'][name],[f for f in range(240) if f%120])
        self.assertEqual(cases['drop']['faults']['exit'],[120])
        self.assertEqual(len(data['isolated']['results']),28)
        self.assertTrue(data['isolated']['normal_only_ledger'].startswith('unknown:'))
        self.assertNotEqual(data['crf24']['reverse']['outcome'],'pass')
