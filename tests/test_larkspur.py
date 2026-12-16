"""A visible crossing is not a fresh stroke; a moving pen is not proof of deposition."""
import json
import re
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import larkspur as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.larkspur import draw
from tools.larkspur_pair import TESTS


class Larkspur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('larkspur')
        cls.low = checked(dict(cls.b,bar='low'))
        cls.probes = [gate.measure(f,cls.b,np.asarray(draw(f,cls.b))) for f in range(300)]
        cls.at = np.array(draw(254,cls.b))

    def test_brief_and_dependency(self):
        for v in (False,[],{},None,'auto',1,'lower'):
            with self.assertRaisesRegex(ValueError,'bar must'):
                checked(dict(self.b,bar=v))
        self.addCleanup(gate.backend.cache_clear)
        for args in (dict(side_effect=ImportError),dict(return_value='4.9.0.80')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**args):
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.backend()

    def test_free_lift_and_existing_ink(self):
        errors,trace,first,report = gate.inspect(self.b,self.probes)
        self.assertFalse(errors)
        self.assertEqual(report['old_ink_under_bar_px'],2736)
        self.assertEqual(report['tip_across_existing_ink'],[253,254,255,256,267,268,269,270])
        self.assertEqual(sum(t[4] for t in trace),100521)
        self.assertEqual(sum(t[5] for t in trace),52169)
        self.assertEqual(trace[216][2:],(False,83476,0,0))
        self.assertFalse(trace[285][2])
        self.assertEqual(first.max(),285)
        self.assertTrue((first[456:466,598:606]<=105).all())
        self.assertEqual(trace[254][4:],(126,191))
        self.assertEqual(gate.measure(254,self.b,self.at),self.probes[254])

    def test_recut_changes_timing_and_height(self):
        old = self.probes[:207]
        alt = old+[gate.measure(f,self.low,np.asarray(draw(f,self.low))) for f in range(207,300)]
        self.assertEqual(gate.summarize(self.low,alt)['bar_contact_frames'],[222,276])
        with self.assertRaisesRegex(ValueError,'contact F222'):
            gate.summarize(self.b,alt)
        with self.assertRaisesRegex(ValueError,'contact F222'):
            gate.summarize(self.low,self.probes)

    def test_equal_area_and_no_erasure_immunity(self):
        test = list(self.probes)
        edited = {}
        for mode in ('swap','old'):
            for f,x,y,u,v,w,h in gate.swaps(self.b,mode):
                if f not in edited:
                    edited[f] = np.array(draw(f,self.b))
                pic = edited[f]
                a,c = pic[y:y+h,x:x+w],pic[v:v+h,u:u+w]
                a[:],c[:] = c.copy(),a.copy()
        for f,rgb in edited.items():
            test[f] = gate.measure(f,self.b,rgb)
            self.assertEqual(test[f][:3],self.probes[f][:3])
            self.assertEqual(sum(v.bit_count() for v in self.probes[f][3]),
                             sum(v.bit_count() for v in test[f][3]))
        self.assertEqual(gate.inspect(self.b,test)[0],[(f,136,136,0) for f in range(245,250)]
                         +[(254,80,0,80)])
        self.assertEqual(test[-1],self.probes[-1])

    def test_single_ink_pixel_while_lifted(self):
        p = self.probes.copy()
        rgb = np.array(draw(216,self.b))
        rgb[600,1344] = (14,16,22)
        p[216] = gate.measure(216,self.b,rgb)
        self.assertEqual(gate.inspect(self.b,p)[0],[(216,1,0,0)])

    def test_unknown_does_not_pass(self):
        for mode,(message,indices) in TESTS.items():
            if not message.startswith('unknown:'):
                continue
            rgb = self.at.copy()
            spec = gate.mutate(self.b,mode)[1].split(':')
            x,y,w,h = map(int,[spec[0].split('=')[1],*spec[1:4]])
            rgb[y:y+h,x:x+w] = 255 if spec[4]=='white' else list(bytes.fromhex(spec[4][2:]))
            with self.assertRaisesRegex(ValueError,re.escape(message)):
                gate.measure(indices[0],self.b,rgb)
        for raster in (None,self.at[::2],self.at.astype(float)):
            with self.assertRaisesRegex(ValueError,'unknown: RGB'):
                gate.measure(254,self.b,raster)

    def test_duplicate_tip_and_displaced_piston(self):
        m = self.at.copy()
        m[300:316,622:638] = self.at[552:568,936:952]
        with self.assertRaisesRegex(ValueError,'unknown: tip'):
            gate.measure(254,self.b,m)
        m = self.at.copy()
        m[520:544,972:996] = 239
        m[520:544,978:1002] = self.at[520:544,974:998]
        with self.assertRaisesRegex(ValueError,'unknown: piston spacing'):
            gate.measure(254,self.b,m)

    def test_timing_and_track(self):
        for f,row,why in [(5,self.probes[4],'tip speed'),(5,self.probes[6],'tip acceleration'),
                          (16,self.probes[17],'loop guide'),(249,self.probes[250],'bar position')]:
            test = self.probes.copy()
            test[f] = row
            with self.assertRaisesRegex(ValueError,why):
                gate.summarize(self.b,test)

    def test_truncated_observations(self):
        for broken in (None,self.probes[:-1],[None]*300,[(352,702,False,b'')]*300,
                       [(352,702,0,self.probes[0][3])]*300):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,broken)

    def test_receipts(self):
        root = ROOT/'evidence/larkspur'
        proof,pair,review = [json.loads((root/(n+'.json')).read_text()) for n in ('proof','paired','review')]
        self.assertEqual(bindings('larkspur'),proof['inputs_sha256'])
        self.assertEqual(pair['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(pair['original']['result'],proof['picture']['measurements'])
        self.assertEqual(pair['swap']['reason'],proof['negative_control']['reason'])
        self.assertEqual(pair['trace'],[list(row) for row in gate.inspect(self.b,self.probes)[1]])
        for key in ('proof','paired'):
            self.assertEqual(review[key+'_sha256'],sha(root/(key+'.json')))
        for key,file in [('comparison','comparison.jpg'),('alternate_sheet','alternate.jpg')]:
            self.assertEqual(pair[key+'_sha256'],sha(root/file))
        for key in ('original','alternate',*TESTS):
            self.assertEqual(pair[key]['exact_pts'],300)
            self.assertEqual(pair[key]['unique_rgb_frames'],300)
        for mode,(reason,frames) in TESTS.items():
            row = pair[mode]
            self.assertEqual(row['changed_frames'],frames)
            self.assertEqual(row['reason'],reason)
            if mode in ('swap','old'):
                self.assertEqual(row['unchanged_nib_and_area'],300)
                self.assertTrue(row['identical_final_frame'])
                self.assertEqual(row['native_area_matches'],300)
            elif mode!='dry':
                self.assertEqual(row['missing'],[254])
                self.assertEqual(row['status'],'unknown')
