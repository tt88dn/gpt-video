"""No endpoint, axle, slider or global high point alone proves this contact."""
import json
from math import cos, pi, sin, tau
import unittest
from unittest.mock import patch

import numpy as np

from lab.core import ROOT, bindings, checked, load, sha
from lab.cases import wrenlift as gate
from lab.scenes.wrenlift import draw, placement
from tools.wrenlift_pair import COVERS, direct


class Wrenlift(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('wrenlift')
        cls.probe=checked(dict(cls.b,follower='probe'))
        cls.raw=np.asarray(draw(32,cls.b))
        cls.r=gate.measure(32,cls.b,cls.raw)

    def test_brief(self):
        for key,value in [('view','oblique'),('follower','roller'),('follower',None),
                          ('turn','anticlockwise'),('semiaxes',[240,132.]),('semiaxes',[132,240]),
                          ('semiaxes',None),('easing','smooth')]:
            with self.subTest(key=key,value=value),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{key:value}))
            if key in self.b:
                small=self.b.copy()
                del small[key]
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.measure(32,small,self.raw)

    def test_binding(self):
        hashes=bindings('wrenlift')
        for path in ('lab/motion/requirements.txt','tools/wrenlift_pair.py','skills/wrenlift/SKILL.md'):
            self.assertEqual(hashes[path],sha(ROOT/path))

    def test_pinned_opencv(self):
        self.addCleanup(gate.backend.cache_clear)
        for settings in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**settings),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_support_against_dense_arc(self):
        # Different method: enumerate 100k points, including both branches.
        t=np.linspace(0,tau,100001)
        u,v=240*np.cos(t),132*np.sin(t)
        for a in np.arange(-pi,pi,.14):
            e=gate.Oval(0,0,240,132,a)
            x,y=u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)
            for left,right in ((-12,12),(-136,136),(-54,18),(2,31)):
                sx,sy=e.support(left,right)
                valid=(x>=left)&(x<=right)
                self.assertAlmostEqual(y[valid].min(),sy,delta=.02)
                self.assertLessEqual(left,sx)
                self.assertLessEqual(sx,right)
        with self.assertRaisesRegex(ValueError,'unknown:'):
            e.support(480,510)

    def test_intermediate_heights(self):
        for f in (0,60,120,180):
            self.assertAlmostEqual(placement(f,self.b)[3],placement(f,self.b,True)[3])
        for f in (24,32,90,152,216):
            wide,pin,bad=(placement(f,*args) for args in ((self.b,),(self.probe,),(self.b,True)))
            self.assertGreater(wide[3],pin[3]+15)
            self.assertGreater(pin[3],bad[3]+4)
            self.assertEqual(abs(pin[2]),12)
            self.assertEqual(wide[2],bad[2])

    def test_seek_and_both_edges(self):
        for b,w in ((self.b,272),(self.probe,24)):
            for f in (239,180,0,24,59,60,61,90,151,32):
                rgb=np.asarray(draw(f,b))
                r=gate.measure(f,b,rgb)
                self.assertEqual(r.width,w)
                self.assertLess(abs(r.depth),.6)
                self.assertLess(abs(placement(f,b)[2]-r.contact_x),.5)
                self.assertLess(abs(r.pointer_x-r.contact_x),1)
        self.assertTrue(np.array_equal(np.asarray(draw(32,self.b)),self.raw))

    def test_scan_without_fit(self):
        good,mid,seat=direct(self.raw,272)
        self.assertAlmostEqual(good,seat,delta=1)
        self.assertGreater(mid-good,29)
        bad,centre,height=direct(np.asarray(draw(32,self.b,centre_only=True)),272)
        self.assertAlmostEqual(centre,height,delta=1)
        self.assertGreater(height-bad,29)

    def test_covered_surfaces(self):
        for key,(x,y,w,h) in COVERS.items():
            image=self.raw.copy()
            image[y:y+h,x:x+w]=[14,39,48]
            with self.subTest(cover=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(32,self.b,image)
        narrow=np.asarray(draw(32,self.probe)).copy()
        narrow[525:548,948:954]=0
        with self.assertRaisesRegex(ValueError,'unknown:'):
            gate.measure(32,self.probe,narrow)

    def test_unreadable_is_not_clean(self):
        for image in (None,self.raw[:,::-2],self.raw.astype('f'),np.zeros_like(self.raw)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(32,self.b,image)
        for frame in (True,-1,240,32.):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(frame,self.b,self.raw)
        for rows in ([],[None]*240,[self.r]*240):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,rows)
        for key,value in [('phase',float('nan')),('tie',float('inf')),('axis',-1),
                          ('contour',4),('width',0),('stage',2),('frame',31)]:
            with self.assertRaisesRegex(ValueError,'unknown:'):
                self.result(self.r._replace(**{key:value}))

    def result(self,r,b=None):
        out=gate.assess(b or self.b,[None]*32+[r]+[None]*207)
        self.assertEqual(len(out.pop('missing')),239)
        return {k:v for k,v in out.items() if v}

    def test_one_error_at_a_time(self):
        self.assertEqual(self.result(self.r),{})
        self.assertEqual(self.result(self.r,self.probe),{'width':[32]})
        for f in (31,152):
            r=gate.measure(32,self.b,np.asarray(draw(f,self.b)))
            self.assertEqual(self.result(r),{'phase':[32]})
        r=gate.measure(32,self.b,np.asarray(draw(32,self.b,centre_only=True)))
        self.assertEqual(self.result(r),{'overlap':[32]})
        self.assertGreater(r.depth,30)
        slip=self.r._replace(pointer_x=self.r.pointer_x+8)
        self.assertEqual(self.result(slip),{'index':[32]})

    def test_depth_guard(self):
        # Whole-pixel base to make the outer binary-exact boundary reproducible.
        for sign,name in ((-1,'separation'),(1,'overlap')):
            for d,expected in ((.59,None),(.60,'boundary'),(.61,'boundary'),(1.25,'boundary'),(1.26,name)):
                r=self.r._replace(rim_y=521.,floor=521.+sign*d)
                self.assertEqual(self.result(r),{expected:[32]} if expected else {})

    def test_review(self):
        e=ROOT/'evidence/wrenlift'
        review=json.loads((e/'review.json').read_text())
        report=json.loads((e/'paired.json').read_text())
        self.assertEqual(review['paired_sha256'],sha(e/'paired.json'))
        self.assertEqual(report['proof_sha256'],sha(e/'proof.json'))
        self.assertEqual(report['comparison_sha256'],sha(e/'comparison.jpg'))
        self.assertEqual(report['changed_rgb_frames'],[60])
        self.assertEqual(report['direct_cross_checks'],960)
        self.assertEqual(report['wrong_brief_width_errors_each'],240)
        self.assertEqual(len(report['isolated']['results']),27)
        versions=report['deliveries']
        self.assertEqual(versions['raised']['faults']['separation'],[60])
        for k in ('flat','probe'):
            self.assertFalse(any(versions[k]['faults'].values()))
        bad=versions['centre']
        self.assertGreaterEqual(len(bad['faults']['overlap']),200)
        self.assertLess(bad['cross_check_max_abs_px']['centre_to_face'],1.6)
        self.assertGreater(bad['max_depth_px'],30)
        for f in (0,60,120,180):
            self.assertNotIn(f,bad['faults']['overlap'])
