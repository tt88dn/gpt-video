"""The identity of an illuminated hole survives a change of lamp distance."""
from itertools import product
import json
from math import dist
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import glowplay as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.glowplay import draw
from tools.glowplay_pair import COVERS, MOVES, WINDOW


class Glowplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('glowplay')
        cls.raw=np.asarray(draw(120,cls.b))

    def test_calibration_contract(self):
        changes=(('setup','unregistered'),('source','two points'),('moon_ear','neither'),
                 ('lamp_to_mask',180.),('lamp_to_mask',0),('mask_to_paper',-1),
                 ('mask_to_paper',True),('flare','amber'))
        for key,v in changes:
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{key:v}))
            if key in self.b:
                other=self.b.copy()
                del other[key]
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    checked(other)

    def test_backend_required(self):
        self.addCleanup(gate.backend.cache_clear)
        for params in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**params),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_rays_independent(self):
        # Divide the line back into depth fractions. No renderer coordinates.
        for z,x,y,u,v in product((180,360),(-70,0,70),(-110,35,130),(-90,0,90),(-25,230)):
            q=gate.project((370+u,465+v),(370+x,465+y),z)
            image=np.subtract(q,(1296,664))
            point=(np.array((u,v))*180+image*z)/(180+z)
            self.assertTrue(np.allclose(point,(x,y),rtol=0,atol=1e-12))

    def test_just_a_silhouette_has_no_depth(self):
        f=120
        near=gate.measure(f,self.b,self.raw)
        far=gate.inspect(f,dict(self.b,lamp_to_mask=360),near)
        self.assertGreater(far['errors']['moon'],140)
        self.assertGreater(far['errors']['wrist'],48)

    def test_both_sides_and_lamp_distances(self):
        for z,ear in product((180,360),('left','right')):
            b=checked(dict(self.b,lamp_to_mask=z,moon_ear=ear))
            for f in (180,60,120):
                im=np.asarray(draw(f,b))
                row=gate.measure(f,b,im)
                obs=gate.inspect(f,b,row)
                self.assertFalse(obs['wrong_ear'])
                self.assertLess(max(obs['errors'].values()),1.5)
        self.assertTrue(np.array_equal(self.raw,np.asarray(draw(120,self.b))))

    def test_one_unseen_cap_or_extra_source(self):
        for mode,(x,y,w,h) in COVERS.items():
            a=self.raw.copy()
            a[y:y+h,x:x+w]=[55,32,71]
            with self.subTest(mode=mode),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(120,self.b,a)
        for mode,(src,to) in MOVES.items():
            a=self.raw.copy()
            w,h,x,y=map(int,src.split(':'))
            i,j=map(int,to.split(':'))
            a[j:j+h,i:i+w]=self.raw[y:y+h,x:x+w]
            if mode=='wrist':
                obs=gate.inspect(120,self.b,gate.measure(120,self.b,a))
                self.assertGreater(obs['errors']['wrist'],11)
                self.assertLess(obs['unordered'],1)
            else:
                with self.subTest(mode=mode),self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.measure(120,self.b,a)

    def test_misregistered_board(self):
        for side in (0,1):
            a=self.raw.copy()
            cut=slice(742,None) if side else slice(None,710)
            a[:,cut]=np.roll(a[:,cut],3,axis=1)
            with self.assertRaisesRegex(ValueError,'unknown: registration'):
                gate.measure(120,self.b,a)

    def test_swap_preserves_wrist_area_and_pose(self):
        a=self.raw.copy()
        for x,u in ((1088,1392),(1392,1088)):
            a[194:306,x:x+112]=self.raw[194:306,u:u+112]
        ref=gate.measure(120,self.b,self.raw)
        wrong=gate.measure(120,self.b,a)
        self.assertEqual(ref[:2],wrong[:2])
        self.assertEqual(ref[3],wrong[3])
        self.assertEqual(ref[2][2],wrong[2][2])
        obs=gate.inspect(120,self.b,wrong)
        self.assertLess(obs['unordered'],1)
        for k in ('moon','star'):
            self.assertGreater(obs['errors'][k],300)

    def test_invalid_raster_and_readings(self):
        for a in (None,self.raw[:30],self.raw.astype('i2')):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(120,self.b,a)
        for row in ((),[],1,(1,2,3,4),([],[0]*3,[0]*3,1),
                    ([0,0],[[0,0]]*3,[[0,float('nan')]]*3,1)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.inspect(120,self.b,row)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,[])
        with self.assertRaisesRegex(ValueError,'unknown: missing'):
            gate.summarize(self.b,[None]*240)

    def test_tolerance_and_one_frame(self):
        row=gate.measure(120,self.b,self.raw)
        expected=gate.project(row[0],row[1][0],180)
        for n in (1.99,2.01):
            trace=[None]*240
            trace[120]=(row[0],row[1],[(expected[0]+n,expected[1]),*row[2][1:]],row[3])
            reading=gate.assess(self.b,trace)
            self.assertEqual(reading['failures']['moon'],[120] if n>2 else [])
            self.assertEqual(len(reading['missing']),239)
            with self.assertRaisesRegex(ValueError,'moon projection F120' if n>2 else 'unknown:'):
                gate.summarize(self.b,trace)

    def test_static_glove_is_not_a_wave(self):
        sample=gate.measure(120,self.b,self.raw)
        rows=[sample]*240
        self.assertEqual(gate.assess(self.b,rows)['failures']['pose'],[0,30,60,90,150,180,210])

    def test_public_measurements(self):
        folder=ROOT/'evidence/glowplay'
        data,proof,review=[json.loads((folder/(n+'.json')).read_text())
                           for n in ('paired','proof','review')]
        self.assertEqual(bindings('glowplay'),proof['inputs_sha256'])
        self.assertEqual(sha(folder/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(folder/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),data['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),data['alternate_sheet_sha256'])
        self.assertEqual(proof['picture']['measurements'],gate.summarize(self.b,data['observations']))
        for k in ('original','alternate'):
            self.assertEqual(data[k]['status'],'pass')
        self.assertEqual(data['original']['sha256'],proof['media_sha256'])
        self.assertEqual(data['alternate']['wrong_ear_order'],240)
        self.assertEqual(data['swap']['reason'],proof['negative_control']['reason'])
        trace=data['observations'].copy()
        trace[118:123]=data['swap']['changed_readings']
        self.assertEqual(gate.assess(self.b,trace),data['swap']['readings'])
        for i in WINDOW:
            old,new=data['observations'][i],trace[i]
            self.assertEqual(old[:2],new[:2])
            self.assertEqual(old[2][2],new[2][2])
            self.assertEqual(old[3],new[3])
            self.assertTrue(all(dist(a,b)<2 for a,b in
                                zip(sorted(old[2][:2]),sorted(new[2][:2]))))
        self.assertEqual(data['swap']['readings']['failures']['moon'],WINDOW)
        self.assertEqual(data['swap']['native_luma_samples'],10368000)
        clean=data['original']['compressed']
        self.assertEqual(clean['status'],'unknown')
        self.assertEqual(clean['readings']['missing'],[148,184,238])
        self.assertFalse(any(clean['readings']['failures'].values()))
        broken=data['swap']['compressed']
        self.assertEqual(broken['status'],'reject')
        for tip in ('moon','star'):
            self.assertEqual(broken['readings']['failures'][tip],WINDOW)
        self.assertEqual(data['wrist']['readings']['failures']['wrist'],[120])
        for name in (*COVERS,*MOVES,'swap'):
            self.assertEqual(data[name]['exact_pts'],240)
            self.assertEqual(data[name]['unique_rgb_frames'],240)
            self.assertEqual(data[name]['changed_rgb_frames'],WINDOW if name=='swap' else [120])
            if name not in ('wrist','swap'):
                self.assertEqual(data[name]['status'],'unknown')
                self.assertEqual(data[name]['readings']['missing'],[120])
