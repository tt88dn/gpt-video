"""Paired silhouettes, not the centre of mass or a single projection."""
from itertools import product
import json
from math import pi
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import yolkdrop as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.yolkdrop import draw, motion
from tools.yolkdrop_pair import COVERS, COPIES


class Yolkdrop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('yolkdrop')
        cls.raw=np.asarray(draw(120,cls.b))
        cls.sample=gate.measure(120,cls.b,cls.raw)

    def test_calibration_contract(self):
        for k,v in (('views','perspective'),('shape','rotated ellipsoid'),('scale',2),
                    ('rest_radii',[154.,136,126]),('rest_radii',[154,136,125]),
                    ('squash_height',True),('squash_height',65.),('squash_height',50),
                    ('cuts',[120])):
            with self.subTest(k=k,v=v), self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{k:v}))
            if k in self.b:
                data=self.b.copy()
                del data[k]
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.measure(120,data,self.raw)

    def test_pinned_backend(self):
        self.addCleanup(gate.backend.cache_clear)
        for params in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**params),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_seek_and_squash(self):
        for h in (65,82):
            b=checked(dict(self.b,squash_height=h))
            for f in (239,120,30,39,40,119,121,130,0,200):
                row=gate.measure(f,b,np.asarray(draw(f,b)))
                obs=gate.reading(f,b,row)
                for k in ('centre','height','width','clearance','change_pct'):
                    self.assertLess(abs(obs[k]),.5)
                radii,alt=motion(f,h)
                self.assertAlmostEqual(np.prod(radii),gate.REST)
                self.assertLess(abs(row[1][2]-radii[2]),.25)
                self.assertLess(abs(row[0][1]+row[0][3]+alt-886),.25)
        self.assertTrue(np.array_equal(np.asarray(draw(120,self.b)),self.raw))

    def test_integrate_elliptic_slices(self):
        # Simpson's rule is exact for the quadratic cross-section A(t).
        for a,h,c in product((133,154,209,241),(65,82,136,155),(119,126,153,168,203)):
            area=lambda y: pi*a*c*(1-(y/h)**2)
            integral=h*(area(-h)+4*area(0)+area(h))/3
            v=gate.reading(120,self.b,((0,804,a,h,0),(0,804,c,h,0)))
            self.assertAlmostEqual(v['volume_ratio'],integral/(4*pi*gate.REST/3),places=7)

    def test_border_holds_in_both_directions(self):
        for sign in (-1,1):
            for error,code in ((.749,'in'),(.75,'boundary'),(1,'boundary'),
                               (1.25,'boundary'),(1.251,'over_limit')):
                a,h=154*(136/82)**.61,82
                d=gate.REST/(a*h)*(1+sign*error/100)
                trace=[None]*240
                trace[120]=((0,804,a,h,0),(0,804,d,h,0))
                r=gate.assess(self.b,trace)
                self.assertEqual(len(r['missing']),239)
                for key in ('boundary','over_limit'):
                    self.assertEqual(r[key],[120] if code==key else [])
                with self.assertRaisesRegex(ValueError,'volume F120' if code=='over_limit' else 'unknown:'):
                    gate.summarize(self.b,trace)

    def test_missing_observations(self):
        for im in (None,self.raw.astype('f'),self.raw[:420]):
            with self.assertRaisesRegex(ValueError,'unknown: raster'):
                gate.measure(120,self.b,im)
        for row in ((),None,1,((0,0,0,0,0),)*2,((0,804,155,float('nan'),0),)*2,
                    ((0,804,210,82,0),(0,804,154,83,0))):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.reading(120,self.b,row)
        for trace in ([],[self.sample]*239,[None]*240):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,trace)

    def test_hidden_regions(self):
        for key,(x,y,w,h) in COVERS.items():
            a=self.raw.copy()
            a[y:y+h,x:x+w]=[11,20,47]
            with self.subTest(name=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(120,self.b,a)
        with self.assertRaisesRegex(ValueError,'unknown: registration'):
            gate.measure(120,self.b,np.roll(self.raw,1,axis=0))

    def test_registration_and_view_pairing(self):
        for key,(crop,to) in COPIES.items():
            w,h,x,y=map(int,crop.split(':'))
            a=self.raw.copy()
            u,v=map(int,to.split(':'))
            a[v:v+h,u:u+w]=self.raw[y:y+h,x:x+w]
            if key=='lateral':
                z=gate.reading(120,self.b,gate.measure(120,self.b,a))
                self.assertGreater(z['centre'],5)
                self.assertLess(abs(z['change_pct']),.5)
            else:
                with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.measure(120,self.b,a)

    def test_adjacent_view_even_during_contact(self):
        a=self.raw.copy()
        a[:,960:]=np.asarray(draw(119,self.b))[:,960:]
        with self.assertRaisesRegex(ValueError,'unknown: clock'):
            gate.measure(120,self.b,a)
        # The clock alone cannot bless pictures on inconsistent vertical axes.
        a[:200,:]=self.raw[:200,:]
        with self.assertRaisesRegex(ValueError,'unknown: conflicting'):
            gate.measure(120,self.b,a)

    def test_rotated_profile(self):
        cv=gate.backend()
        tile=self.raw[212:886,1156:1692].copy()
        sample=tile[468:,:].copy()
        a=cv.warpAffine(sample,cv.getRotationMatrix2D((268,124),8,1),
                        (536,206),borderValue=(34,40,70))
        tile[468:,:]=a
        with self.assertRaisesRegex(ValueError,'unknown: side silhouette'):
            gate.silhouette(tile,1,120)

    def test_non_elliptical_silhouette(self):
        # Remove a piece away from all four extrema, leaving the bounding box.
        tile=self.raw[212:886,1156:1692].copy()
        before=gate.backend().boundingRect((tile[:,:,0]>148).astype('uint8'))
        tile[527:563,376:409]=[15,15,15]
        after=gate.backend().boundingRect((tile[:,:,0]>148).astype('uint8'))
        self.assertEqual(before,after)
        with self.assertRaisesRegex(ValueError,'unknown: side silhouette'):
            gate.silhouette(tile,1,120)

    def test_static_pose_with_good_volume(self):
        report=gate.assess(self.b,[self.sample]*240)
        self.assertFalse(report['over_limit'])
        self.assertEqual(len(report['motion']),239)
        with self.assertRaisesRegex(ValueError,'bounce F0'):
            gate.summarize(self.b,[self.sample]*240)

    def test_recorded_pair(self):
        folder=ROOT/'evidence/yolkdrop'
        data,proof,review=[json.loads((folder/(name+'.json')).read_text())
                           for name in ('paired','proof','review')]
        self.assertEqual(proof['inputs_sha256'],bindings('yolkdrop'))
        self.assertEqual(sha(folder/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(folder/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),data['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),data['alternate_sheet_sha256'])
        self.assertEqual(data['original']['sha256'],proof['media_sha256'])
        self.assertEqual(gate.summarize(self.b,data['observations']),proof['picture']['measurements'])
        for key in ('original','alternate'):
            self.assertEqual(data[key]['status'],'pass')
            self.assertFalse(data[key]['readings']['over_limit'])
            self.assertFalse(data[key]['readings']['missing'])
            self.assertEqual(data[key]['exact_pts'],240)
            self.assertEqual(data[key]['unique_rgb_frames'],240)
            self.assertLess(data[key]['readings']['peaks']['change_pct'],.25)
        self.assertIn(120,data['alternate']['wrong_brief']['motion'])
        pop=data['pop']
        self.assertEqual(pop['reason'],proof['negative_control']['reason'])
        self.assertEqual(pop['unchanged_front_frames'],240)
        self.assertEqual(pop['elevations'][0],data['observations'][120][0])
        trace=data['observations'].copy()
        trace[120]=pop['elevations']
        self.assertEqual(gate.assess(self.b,trace),pop['readings'])
        self.assertEqual(pop['readings']['over_limit'],[120])
        self.assertFalse(pop['readings']['motion'])
        self.assertGreater(pop['F120']['change_pct'],19)
        self.assertEqual(pop['F120_chords'],[418,368])
        self.assertEqual(data['original']['F120_chords'],[418,306])
        transfer=data['original']['compressed']
        self.assertEqual(transfer['status'],'unknown')
        self.assertEqual(transfer['readings']['missing'],[110,111,189,211])
        transfer=pop['compressed']
        self.assertEqual(transfer['status'],'reject')
        self.assertEqual(transfer['readings']['missing'],[110,111,113,131,189,211])
        self.assertEqual(transfer['readings']['over_limit'],[120])
        self.assertEqual(data['border']['readings']['boundary'],[120])
        self.assertEqual(data['lateral']['readings']['motion'],[120])
        for k in ('pop','border',*COVERS,*COPIES):
            self.assertEqual(data[k]['exact_pts'],240)
            self.assertEqual(data[k]['unique_rgb_frames'],240)
            self.assertEqual(data[k]['changed_rgb_frames'],[120])
            if k not in ('pop','border','lateral'):
                self.assertEqual(data[k]['status'],'unknown')
                self.assertEqual(data[k]['readings']['missing'],[120])
