"""Keep the two eyes, pendant, body registration and target identity independent."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import owlight as g
from lab.core import ROOT, checked, load, sha
from lab.scenes.owlight import draw
from tools.owlight_pair import EDITS, NEG


def nominal(b,f):
    # A calibrated front-on example for the residual calculation only.
    t=np.array([[-630.,-120.],[650.,230.]])
    raw=t[None,:,:]-g.CENTRES[:,None,:]
    unit=raw/np.linalg.norm(raw,axis=2)[:,:,None]
    u=np.clip((f-b['turn'])/24,0,1)
    w=u*u*(3-2*u)
    q=g.CENTRES+42*((1-w)*unit[:,0]+w*unit[:,1])
    return g.Reading(f,g.pack(g.CENTRES),g.pack(q),g.pack(t),round(float(w*112)),.3,.4,.5)


def moved(p,change):
    return p._replace(pupils=g.pack(np.asarray(p.pupils)+change))


class Owlight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('owlight')
        cls.later=checked(dict(cls.b,turn=156))
        cls.ideal=[nominal(cls.b,f) for f in range(240)]
        cls.rgb=np.asarray(draw(60,cls.b))

    def test_contract(self):
        for k,v in [('turn',True),('turn',107),('turn',108.0),('blend_frames',24.0),
                    ('targets',['mint','honey']),('view','profile'),('sight','screen'),
                    ('skip','left')]:
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{k:v}))
        for key in ('turn','blend_frames','sight','targets'):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                checked({k:v for k,v in self.b.items() if k!=key})

    def test_version_guard(self):
        try:
            for err in (None,g.metadata.PackageNotFoundError()):
                g.backend.cache_clear()
                with patch.object(g.metadata,'version',return_value='4.12',side_effect=err):
                    with self.assertRaisesRegex(ValueError,'unknown:'):
                        g.measure(60,self.b,self.rgb)
        finally:
            g.backend.cache_clear()

    def test_coordinates_and_seek(self):
        for b in (self.b,self.later):
            for f in (239,131,0,22,93,59,108,109,120,132,144,156,168,179,180,202,60):
                p=g.measure(f,b,np.asarray(draw(f,b)))
                self.assertLess(np.linalg.norm(g.residuals(b,f,p),axis=1).max(),1)
                self.assertLessEqual(abs(p.seam-round(g.blend(f,b)*112)),3)
        self.assertTrue(np.array_equal(self.rgb,np.asarray(draw(60,self.b))))

    def test_handoff(self):
        for b in (self.b,self.later):
            start=b['turn']
            t=[g.blend(f,b) for f in range(240)]
            self.assertEqual(t[:start+1],[0.]*(start+1))
            self.assertEqual(t[start+12],.5)
            self.assertEqual(t[start+24:],[1.]*(216-start))
            self.assertTrue(np.all(np.diff(t[start:start+25])>0))
            self.assertEqual(g.summarize(b,[nominal(b,f) for f in range(240)])['eyes'],480)

    def test_one_eye_wrong_for_one_exposure(self):
        for k,name in enumerate(('left','right')):
            rows=self.ideal.copy()
            delta=np.zeros((2,2))
            delta[k,1]=8
            rows[139]=moved(rows[139],delta)
            flags,errors=g.assess(self.b,rows)
            self.assertEqual(flags[name],[139])
            self.assertEqual(sum(map(len,flags.values())),1)
            with self.assertRaisesRegex(ValueError,name+' mismatch F139'):
                g.summarize(self.b,rows)

    def test_cancellation(self):
        rows=self.ideal.copy()
        for f in range(58,63):
            rows[f]=moved(rows[f],[[0,16],[0,-16]])
        faults,errors=g.assess(self.b,rows)
        self.assertEqual(faults,dict(left=list(range(58,63)),right=list(range(58,63)),pendant=[]))
        self.assertLess(np.linalg.norm(errors.mean(axis=1),axis=1).max(),.00001)

    def test_wrong_colour_with_sound_geometry(self):
        rows=self.ideal.copy()
        rows[144]=rows[144]._replace(seam=0)
        self.assertEqual(g.assess(self.b,rows)[0],dict(left=[],right=[],pendant=[144]))
        rows[144]=nominal(self.later,144)
        self.assertTrue(all(v==[144] for v in g.assess(self.b,rows)[0].values()))

    def test_tolerance_guard(self):
        rows=self.ideal.copy()
        for delta in [2.1,2.5,2.9]:
            rows[60]=moved(self.ideal[60],[[0,delta],[0,0]])
            with self.assertRaisesRegex(ValueError,'unknown: borderline left gaze F60'):
                g.assess(self.b,rows)

    def test_no_mask_inference(self):
        for x,y in [(778,522),(1076,594),(445,197),(960,974)]:
            rgb=self.rgb.copy()
            rgb[y-22:y+22,x-22:x+22]=0
            with self.subTest(x=x),self.assertRaisesRegex(ValueError,'unknown:'):
                g.measure(60,self.b,rgb)
        for x,y in np.rint(g.plan(60)[0]).astype(int):
            rgb=self.rgb.copy()
            rgb[y-20:y+20,x-20:x+20]=0
            with self.assertRaisesRegex(ValueError,'unknown:'):
                g.measure(60,self.b,rgb)

    def test_bad_pose_and_raster(self):
        for img in (self.rgb[:900],np.roll(self.rgb,9,axis=0),self.rgb.astype(float),
                    self.rgb[:,::-1],self.rgb[:,:,0],None):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                g.measure(60,self.b,img)

    def test_observation_domain(self):
        t=self.ideal[60]
        for bad in (None,t._replace(holdout=2),t._replace(pose_px=1.8),
                    t._replace(pupils=((0.,0.),(float('nan'),0.))),t._replace(seam=False),
                    t._replace(frame=63),t._replace(target_px=2),t._replace(sockets=None),
                    t._replace(lanterns=((150.,0.),(150.,2.))),
                    t._replace(lanterns=((700.,0.),(900.,0.)))):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                g.residuals(self.b,60,bad)
        with self.assertRaisesRegex(ValueError,'unknown:'):
            g.assess(self.b,self.ideal[:-1])

    def test_signed_axes(self):
        q=g.measure(60,self.b,self.rgb)
        delta=moved(q,[[0,15],[0,-15]])
        err=g.residuals(self.b,60,delta)
        self.assertGreater(err[0,1],14)
        self.assertLess(err[1,1],-14)
        self.assertLess(abs(g.residuals(self.b,60,q)).max(),1)

    def test_inconsistent_rosette(self):
        rgb=self.rgb.copy()
        rgb[970:990,945:949]=[13,245,196]
        with self.assertRaisesRegex(ValueError,'unknown:.*pendant'):
            g.measure(60,self.b,rgb)

    def test_illustrated_cue(self):
        # Holding the previous pose and its previous badge is wrong after a committed handoff.
        p=g.measure(144,self.later,np.asarray(draw(144,self.later)))
        self.assertEqual(p.seam,0)
        self.assertGreater(np.linalg.norm(g.residuals(self.b,144,p),axis=1).min(),65)
        self.assertLess(np.linalg.norm(g.residuals(self.later,144,p),axis=1).max(),1)

    def test_evidence(self):
        directory=ROOT/'evidence/owlight'
        r=json.loads((directory/'paired.json').read_text())
        review=json.loads((directory/'review.json').read_text())
        self.assertEqual(sha(directory/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(directory/'comparison.jpg'),r['comparison_sha256'])
        self.assertEqual(sha(directory/'alternate.jpg'),r['alternate_sheet_sha256'])
        for k in ('original','alternate'):
            self.assertEqual(r[k]['status'],'pass')
            self.assertEqual(r[k]['native']['over_three'],[[],[]])
            self.assertEqual(len(r[k]['trace']),240)
        self.assertLess(r['opposite']['peak_mean'],g.PASS)
        self.assertEqual(r['opposite']['faults']['left'],list(range(58,63)))
        self.assertEqual(r['opposite']['faults']['right'],list(range(58,63)))
        self.assertNotEqual(r['opposite']['transfer']['status'],'pass')
        self.assertEqual(set(r['local']['isolated']),set(EDITS.values()))
        for k,target in r['local']['isolated'].items():
            self.assertEqual(target['status'],'reject' if k in NEG else 'unknown')

    def test_all_directions_on_every_observation(self):
        for f,row in enumerate(self.ideal):
            for i in range(2):
                for xy in ((5,0),(-5,0),(0,5),(0,-5)):
                    change=np.zeros((2,2))
                    change[i]=xy
                    e=np.linalg.norm(g.residuals(self.b,f,moved(row,change)),axis=1)
                    self.assertGreater(e[i],3)
                    self.assertLess(e[1-i],2)
            for field in g.Reading._fields:
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    g.residuals(self.b,f,row._replace(**{field:None}))

    def test_dark_occlusion_and_lost_glints(self):
        H=g.registration(self.rgb,60,'')[0]
        row=g.measure(60,self.b,self.rgb)
        for j,x in enumerate((-155,155)):
            T=np.array([[1,0,140-x],[0,1,140],[0,0,1.]])@H
            eye=g.backend().warpPerspective(self.rgb,T,(281,281))
            for dx,dy,r,colour in [(0,0,6,(0,0,0)),(-12,-14,4,(29,32,64)),(12,-3,5,(29,32,64))]:
                u,v=np.rint(np.asarray(row.pupils[j])+[140-x+dx,140+dy]).astype(int)
                patch=eye.copy()
                patch[v-r:v+r+1,u-r:u+r+1]=colour
                with self.assertRaisesRegex(ValueError,'unknown: .* pupil'):
                    g.read_eye(patch,j,'')
