"""A correct grip and a correct string are independent observations."""
import json
from math import dist
import unittest
from unittest.mock import patch

import numpy as np

from lab.core import ROOT,bindings,checked,load,sha
from lab.cases import cadenza as gate
from lab.scenes.cadenza import draw
from tools.cadenza_pair import COVERS,STEPS


class Cadenza(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('cadenza')
        cls.image=np.asarray(draw(120,cls.b))
        cls.row=gate.measure(120,cls.b,cls.image)

    def test_brief(self):
        for v in (True,None,0,59,61,119,121,179,181,'120',120.,[],{}):
            with self.assertRaisesRegex(ValueError,'reversal'):
                checked(dict(self.b,change=v))
        for v in (60,120,180):
            self.assertEqual(checked(dict(self.b,change=v))['change'],v)

    def test_missing_backend(self):
        self.addCleanup(gate.backend.cache_clear)
        for kw in (dict(side_effect=ImportError),dict(return_value='4.13.0.91')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kw):
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.backend()

    def test_seek_and_score(self):
        for t in (60,120,180):
            b=checked(dict(self.b,change=t))
            for f in (t,t-1,t+1,t-7):
                row=gate.measure(f,b,np.asarray(draw(f,b)))
                self.assertEqual(row[8],int(f>=t))
                self.assertEqual(gate.grade(f,b,row)[0],[])
        self.assertTrue(np.array_equal(self.image,np.asarray(draw(120,self.b))))

    def test_identical_histogram(self):
        rgb=self.image.copy()
        a,z=rgb[558:582,1032:1056],rgb[558:582,1064:1088]
        a[:],z[:]=z.copy(),a.copy()
        row=gate.measure(120,self.b,rgb)
        self.assertEqual(row[:-1],self.row[:-1])
        self.assertEqual(gate.grade(120,self.b,row)[0],['string'])
        self.assertEqual(gate.grade(120,dict(self.b,change=180),row)[0],[])
        for ch in range(3):
            self.assertTrue(np.array_equal(np.bincount(rgb[:,:,ch].ravel()),
                                           np.bincount(self.image[:,:,ch].ravel())))

    def test_only_one_crossing(self):
        for x,y in ((1032,1064),(1064,1032)):
            rgb=self.image.copy()
            rgb[558:582,x:x+24]=rgb[558:582,y:y+24]
            with self.assertRaisesRegex(ValueError,'unknown: ambiguous crossing'):
                gate.measure(120,self.b,rgb)

    def test_missing_and_duplicate(self):
        for mode,(x,y,w,h,why) in COVERS.items():
            with self.subTest(loss=mode):
                rgb=self.image.copy()
                rgb[y:y+h,x:x+w]=[44,39,73]
                with self.assertRaisesRegex(ValueError,'unknown: '+why):
                    gate.measure(120,self.b,rgb)
        for label,dst,src in [('inlay',(932,742),(960,700)),('ferrule',(1400,520),(1268,561)),
                              ('sleeve or ring',(497,460),(572,498))]:
            rgb=self.image.copy()
            x,y=dst
            u,v=src
            rgb[y-17:y+17,x-17:x+17]=rgb[v-17:v+17,u-17:u+17]
            with self.assertRaisesRegex(ValueError,'unknown: '+label):
                gate.measure(120,self.b,rgb)

    def test_calibration_and_single_broken_strand(self):
        rgb=self.image.copy()
        rgb[681:719,941:979]=self.image[681:719,933:971]
        with self.assertRaisesRegex(ValueError,'unknown: registration'):
            gate.measure(120,self.b,rgb)
        rgb=self.image.copy()
        rgb[562:579,922:925]=[13,12,30]
        with self.assertRaisesRegex(ValueError,'unknown: broken hair'):
            gate.measure(120,self.b,rgb)

    def test_buttons_without_cloth(self):
        rgb=self.image.copy()
        u,v=np.rint(.55*np.array(self.row[0])+.45*np.array(self.row[1])).astype(int)
        rgb[v-6:v+7,u-6:u+7]=[24,16,41]
        with self.assertRaisesRegex(ValueError,'unknown: sleeve cloth'):
            gate.measure(120,self.b,rgb)

    def test_independent_shape_limits(self):
        for i,key in enumerate(('shoulder','upper arm','wrist','grip','travel','bow')):
            p=list(self.row)
            p[i]=(p[i][0]+5,p[i][1])
            self.assertIn(key,gate.grade(120,self.b,p)[0])
        # Reflect the elbow about the shoulder-wrist line: same lengths, wrong direction.
        p=list(self.row)
        a,e,w=np.array(p[:3])
        u=w-a
        p[1]=tuple((2*(a+u*((e-a)@u)/(u@u))-e).tolist())
        self.assertAlmostEqual(dist(p[1],a),dist(e,a))
        self.assertAlmostEqual(dist(p[1],w),dist(e,w))
        self.assertEqual(gate.grade(120,self.b,p)[0],['bend'])

    def test_invalid_samples(self):
        for p in (None,self.row[:-1],(*self.row[:-1],True),(*self.row[:6],float('nan'),*self.row[7:]),
                  ((0,float('nan')),*self.row[1:])):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.grade(120,self.b,p)
        for rgb in (self.image[:100],self.image.astype(float),None):
            with self.assertRaisesRegex(ValueError,'unknown: RGB'):
                gate.measure(120,self.b,rgb)
        with self.assertRaisesRegex(ValueError,'unknown: partial'):
            gate.summarize(self.b,[self.row]*239)

    def test_receipts(self):
        root=ROOT/'evidence/cadenza'
        proof,pair,review=[json.loads((root/(k+'.json')).read_text()) for k in ('proof','paired','review')]
        self.assertEqual(bindings('cadenza'),proof['inputs_sha256'])
        self.assertEqual(pair['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(pair['original']['result'],proof['picture']['measurements'])
        self.assertEqual(pair['original']['result'],gate.summarize(self.b,pair['trace']))
        self.assertEqual(pair['alternate']['wrong_brief_frames'],[120,179])
        self.assertEqual(pair['alternate']['result']['left_visible_hair'],180)
        self.assertEqual(pair['swap']['reason'],proof['negative_control']['reason'])
        self.assertTrue(pair['swap']['exact_rgb_exchange'])
        self.assertEqual(pair['swap']['same_geometry'],240)
        self.assertNotEqual(pair['swap']['transfer']['status'],'pass')
        self.assertEqual(pair['elbow']['same_other_readings'],240)
        self.assertEqual(pair['elbow']['changed_frames'],list(STEPS))
        for key in ('original','alternate','elbow','swap'):
            self.assertEqual(pair[key]['native']['cores'],480)
            self.assertEqual(pair[key]['unique_rgb_frames'],240)
            self.assertEqual(pair[key]['exact_pts'],240)
        for key in ('under','over',*COVERS):
            self.assertEqual(pair[key]['status'],'unknown')
            self.assertEqual(pair[key]['changed_frames'],[120])
            self.assertEqual(list(pair[key]['missing']),['120'])
        for key in ('proof','paired'):
            self.assertEqual(review[key+'_sha256'],sha(root/(key+'.json')))
        for key,file in [('comparison','comparison.jpg'),('alternate_sheet','alternate.jpg')]:
            self.assertEqual(pair[key+'_sha256'],sha(root/file))
