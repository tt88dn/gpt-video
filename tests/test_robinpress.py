"""The face is part of the brief. A negative area by itself is not a defect."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import robinpress as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.robinpress import draw
from tools.robinpress_pair import COPIES, COVERS, ERRORS, FRAMES


class Robinpress(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('robinpress')
        cls.back=checked(dict(cls.b,faces=['front','front','back']))
        cls.rgb=np.asarray(draw(225,cls.b))
        cls.row=gate.measure(225,cls.b,cls.rgb)

    def test_no_guessed_face_order_or_time(self):
        for k,v in [('faces',['front']*2),('faces',['back']*3),('faces',['front','front',None]),
                    ('labels',['tail','breast','eye']),('transfers',[[64.,70,77],[160,166,173]]),
                    ('transfers',[[64,70,77],[75,166,173]]),('cuts',[180])]:
            with self.subTest(k=k,v=v),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{k:v}))
        with self.assertRaisesRegex(ValueError,'unknown:'):
            gate.measure(225,{k:v for k,v in self.b.items() if k!='faces'},self.rgb)

    def test_backend_is_not_optional_for_measurement(self):
        self.addCleanup(gate.backend.cache_clear)
        for stub in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**stub),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(225,self.b,self.rgb)

    def test_independent_seek(self):
        draw(64,self.back)
        self.assertEqual(self.rgb.tobytes(),draw(225,self.b).tobytes())

    def test_contact_and_first_ink_are_not_synonyms(self):
        for k,(start,cue,end) in enumerate(self.b['transfers']):
            for f in (start-1,start,cue-1,cue,end,end+1):
                r=gate.reading(f,self.b,gate.measure(f,self.b,np.asarray(draw(f,self.b))))
                self.assertEqual(r['gaps'][k]==0,start<=f<=end)
                self.assertEqual(bool(r['marks'][k+1]),f>=cue)
                self.assertFalse(any(r[a] for a in ('contact','chronology','parity','geometry')))

    def test_early_ink_while_plates_already_touch(self):
        for cue in (70,166):
            f=cue-1
            r=gate.reading(f,self.b,gate.measure(f,self.b,np.asarray(draw(cue,self.b))))
            self.assertTrue(r['chronology'])
            self.assertFalse(r['parity'] or r['contact'] or r['geometry'])

    def test_mirror_keeps_all_pairwise_distances(self):
        a=self.rgb.copy()
        frame=a[390:690,1428:1740]
        frame[:]=frame[:,::-1].copy()
        good=gate.reading(225,self.b,self.row)
        bad=gate.reading(225,self.b,gate.measure(225,self.b,a))
        self.assertEqual(good['peaks'],bad['peaks'])
        self.assertEqual(bad['marks'][2]['area'],-good['marks'][2]['area'])
        self.assertEqual(bad['parity'],[2])
        self.assertFalse(bad['contact'] or bad['chronology'] or bad['geometry'])

    def test_back_must_be_declared_and_visible(self):
        other=np.asarray(draw(225,self.back))
        r=gate.reading(225,self.back,gate.measure(225,self.back,other))
        self.assertEqual(r['marks'][2]['sign'],-1)
        self.assertEqual(r['front_signs'],[1,-1,1])
        self.assertFalse(r['parity'])
        for b,rgb in ((self.b,other),(self.back,self.rgb)):
            with self.assertRaisesRegex(ValueError,'unknown: viewing side'):
                gate.measure(225,b,rgb)

    def test_missing_feature_blocks(self):
        for key,(x,y,w,h) in COVERS.items():
            f=FRAMES.get(key,[225])[0]
            a=np.array(draw(f,self.b))
            a[y:y+h,x:x+w]=(255,240,197)
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(f,self.b,a)

    def test_ambiguous_marks(self):
        for key in ('double_eye','double_tab','double_pin'):
            crop,to=COPIES[key]
            w,h,x,y=map(int,crop.split(':'))
            u,v=map(int,to.split(':'))
            a=self.rgb.copy()
            a[v:v+h,u:u+w]=a[y:y+h,x:x+w].copy()
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(225,self.b,a)

    def test_near_line_or_fused_features_block_both_signs(self):
        for z in (0.,1.,-1.,10.,-10.):
            with self.assertRaisesRegex(ValueError,'ill-conditioned'):
                gate.triangle(225,[-80,0,0,z,80,0])
        with self.assertRaisesRegex(ValueError,'ill-conditioned'):
            gate.triangle(225,[0,0,10,20,0,80])

    def test_wrong_master_and_right_number_of_flips(self):
        row=deepcopy(self.row)
        for ink in row[-1]:
            ink[::2]=[-v for v in ink[::2]]
        r=gate.reading(225,self.b,row)
        self.assertEqual(r['parity'],[0])
        self.assertFalse(r['geometry'])

    def test_proper_rotation_does_not_excuse_misregistration(self):
        row=deepcopy(self.row)
        row[-1][2]=[-v for v in row[-1][2]]
        r=gate.reading(225,self.b,row)
        self.assertEqual(r['parity'],[])
        self.assertTrue(r['geometry'])
        self.assertLess(max(r['peaks']['size'],r['peaks']['centre']),1.)

    def test_incomplete_and_invalid_measurements(self):
        for flat in ([],[True]*6,[float('nan')]*6,[float('inf')]*6,[1,4,5,8]):
            row=deepcopy(self.row)
            row[-1][2]=flat
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.reading(225,self.b,row)
        for raster in (self.rgb[:1050],self.rgb.astype(float),self.rgb[:,:,0]):
            with self.assertRaisesRegex(ValueError,'unknown: raster'):
                gate.measure(225,self.b,raster)
        for samples in ([self.row]*240,[None]*240,[None]*239):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,samples)

    def test_receipt_bindings(self):
        p=ROOT/'evidence/robinpress'
        d,proof,review=[json.loads((p/(name+'.json')).read_text())
                        for name in ('paired','proof','review')]
        self.assertEqual(proof['inputs_sha256'],bindings('robinpress'))
        self.assertEqual(sha(p/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(p/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(p/'comparison.jpg'),d['comparison_sha256'])
        self.assertEqual(sha(p/'alternate.jpg'),d['alternate_sheet_sha256'])
        self.assertEqual(d['original']['sha256'],proof['media_sha256'])
        self.assertEqual(gate.summarize(self.b,d['observations']),proof['picture']['measurements'])
        self.assertEqual(d['mirror']['reason'],proof['negative_control']['reason'])

    def test_every_edit_replays(self):
        d=json.loads((ROOT/'evidence/robinpress/paired.json').read_text())
        for key in ('original','alternate'):
            r=d[key]
            self.assertEqual(r['status'],'pass')
            self.assertEqual(r['native']['triangles'],484)
            self.assertEqual(r['native']['wrong_sign'],[])
            self.assertEqual(r['readings']['prints'],[240,170,74])
            self.assertEqual(r['readings']['zero_gaps'],[list(range(64,78)),list(range(160,174))])
            self.assertEqual(r['negative_control']['reason'] if key=='alternate'
                             else d['mirror']['reason'],'parity F225')
        self.assertEqual(d['alternate']['wrong_brief'],'unknown: hardware or view F0')
        for key in ('mirror','first','open','line','other_side',*COVERS,*COPIES):
            trial=d[key]
            self.assertEqual(trial['exact_pts'],240)
            self.assertEqual(trial['unique_rgb_frames'],240)
            trace=d['observations'].copy()
            self.assertEqual(trial['changed_rgb_frames'],FRAMES.get(key,[225]))
            for f,row in zip(trial['changed_rgb_frames'],trial['changes'],strict=True):
                trace[f]=row
            r=gate.assess(self.b,trace)
            self.assertEqual(r,trial['readings'])
            why=ERRORS.get(key,'missing')
            self.assertEqual(trial['status'],'unknown' if why=='missing' else 'reject')
            self.assertEqual(r[why],trial['changed_rgb_frames'])
            self.assertFalse(any(r[k] for k in ('missing','contact','chronology','geometry','parity') if k!=why))
        self.assertEqual(d['mirror']['native']['wrong_sign'],[[225,2]])
        self.assertEqual(d['first']['native']['wrong_sign'],[[93,1],[94,1],[95,1]])
        self.assertIn('ill-conditioned',d['line']['absent']['225'])
        self.assertEqual(d['other_side']['absent']['225'],'unknown: viewing side F225')
        self.assertEqual(d['original']['compressed']['status'],'unknown')
        self.assertEqual(d['mirror']['compressed']['status'],'reject')
        self.assertEqual(d['mirror']['compressed']['readings']['parity'],[225])
        for key in ('original','mirror'):
            self.assertEqual(d[key]['compressed']['readings']['missing'],[203,207,209,211])
