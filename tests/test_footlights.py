"""Two wrong lengths do not add up to a pass."""
from copy import deepcopy
import json
import re
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import footlights as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.footlights import draw
from tools.footlights_pair import TESTS


class Footlights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('footlights')
        cls.tour = checked(dict(cls.b,rig='tour'))
        cls.p = [list(gate.measure(f,cls.b,np.asarray(draw(f,cls.b)))) for f in range(240)]
        cls.mid = np.asarray(draw(120,cls.b))

    def test_brief_and_dependencies(self):
        for opt in (False,None,[],{},0,'approximate',''):
            with self.assertRaisesRegex(ValueError,'rig must'):
                checked(dict(self.b,rig=opt))
        self.addCleanup(gate.backend.cache_clear)
        for args in (dict(side_effect=ImportError),dict(return_value='4.9.0.80')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**args):
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.backend()

    def test_travel_pause_and_seek(self):
        m = gate.summarize(self.b,self.p)
        self.assertEqual(m['straight_bands'],1440)
        self.assertEqual(m['visible_half_turns'],960)
        self.assertEqual(m['observed_mounts'],1920)
        self.assertEqual(self.p,self.p[::-1])
        self.assertEqual(self.p[67][0],(50,537,776,353,369,570,597))
        for f in range(95,145):
            self.assertEqual(self.p[f][1],(50,476,922,292,308,716,536))
        np.testing.assert_array_equal(self.mid,draw(120,self.b))

    def test_layout_is_a_contract(self):
        for f in (0,67,103,189,239):
            tour = gate.measure(f,self.tour,np.asarray(draw(f,self.tour)))
            self.assertEqual([x[0] for x in tour],[58,42])
            self.assertEqual([sum(x[3:6]) for x in tour],[1340,1268])
            self.assertEqual([x[6] for x in tour],[x[6] for x in self.p[f]])
        with self.assertRaisesRegex(ValueError,'unknown: rig copper F0'):
            gate.summarize(self.tour,self.p)

    def test_no_averaging_and_no_immunity_on_return(self):
        p = deepcopy(self.p)
        for f,dy in [(65,32),(66,32),(67,32),(68,32),(69,32),(189,-24)]:
            rgb = np.asarray(draw(f,self.b))
            over = rgb.copy()
            for x,delta in [(48,dy),(1744,-dy)]:
                over[340+delta:900+delta,x:x+128] = rgb[340:900,x:x+128]
            p[f] = gate.measure(f,self.b,over)
            self.assertEqual(sum(sum(s[3:6]) for s in p[f]),2608)
            self.assertTrue(np.array_equal(rgb[:,176:1744],over[:,176:1744]))
        errors = gate.inspect(self.b,p)
        self.assertEqual(errors,[(f,k,(32,-32)[k]) for f in range(65,70) for k in (0,1)]
                         +[(189,0,-24),(189,1,24)])
        with self.assertRaisesRegex(ValueError,r'copper_route F65: \+32 px'):
            gate.summarize(self.b,p)

    def test_individual_single_pixel_at_first_or_last(self):
        for f in (0,100,239):
            p = deepcopy(self.p)
            r,t,w,a,b,c,h = p[f][1]
            p[f][1] = r,t,w+1,a,b,c+1,h
            self.assertEqual(gate.inspect(self.b,p),[(f,1,1)])
            with self.assertRaisesRegex(ValueError,'jade_route F'+str(f)):
                gate.summarize(self.b,p)

    def test_visibility_controls(self):
        for mode,(reason,_) in TESTS.items():
            if not reason.startswith("unknown:"):
                continue
            rgb = self.mid.copy()
            spec = gate.mutate(self.b,mode)[1].split(':')
            x,y,w,h = map(int,[spec[0].split('=')[1],*spec[1:4]])
            rgb[y:y+h,x:x+w] = 0 if spec[4]=='black' else 255
            with self.assertRaisesRegex(ValueError,re.escape(reason)):
                gate.measure(120,self.b,rgb)

    def test_same_centres_do_not_prove_a_visible_band(self):
        for x,y,why in [(112,331,'straight band'),(212,400,'straight band'),(332,408,'straight band'),
                        (162,118,'turn coverage'),(272,536,'turn coverage')]:
            rgb = self.mid.copy()
            rgb[y,x] = 0
            with self.assertRaisesRegex(ValueError,'unknown: '+why):
                gate.measure(120,self.b,rgb)

    def test_branch_and_torn_end(self):
        for x,y,why in [(216,321,'extra branch'),(116,420,'extra branch')]:
            rgb = self.mid.copy()
            rgb[y,x] = 255
            with self.assertRaisesRegex(ValueError,'unknown: '+why):
                gate.measure(120,self.b,rgb)
        rgb = self.mid.copy()
        rgb[857:860,108:116] = 0
        with self.assertRaisesRegex(ValueError,'unknown: disconnected end'):
            gate.measure(120,self.b,rgb)

    def test_duplicate_core_wrong_colour_or_same_area_turn(self):
        rgb = self.mid.copy()
        rgb[400:420,120:140] = self.mid[158:178,152:172]
        with self.assertRaisesRegex(ValueError,'unknown: guide'):
            gate.measure(120,self.b,rgb)
        rgb = self.mid.copy()
        rgb[:1000,32:416] = rgb[:1000,1887:1503:-1]
        with self.assertRaisesRegex(ValueError,'unknown: setting'):
            gate.measure(120,self.b,rgb)
        rgb = self.mid.copy()
        rgb[536,272] = 0
        rgb[531,272] = 255
        with self.assertRaisesRegex(ValueError,'unknown: turn geometry'):
            gate.measure(120,self.b,rgb)

    def test_wrong_hem_and_travel(self):
        p = deepcopy(self.p)
        p[69][0] = (*p[69][0][:-1],590)
        with self.assertRaisesRegex(ValueError,'hem registration copper F69'):
            gate.summarize(self.b,p)
        p = deepcopy(self.p)
        p[189][1] = p[190][1]
        with self.assertRaisesRegex(ValueError,'curtain symmetry F189'):
            gate.summarize(self.b,p)
        p = deepcopy(self.p)
        p[120] = p[67]
        with self.assertRaisesRegex(ValueError,'travel limits F120'):
            gate.summarize(self.b,p)
        p = deepcopy(self.p)
        p[166] = p[178]
        with self.assertRaisesRegex(ValueError,'curtain motion F166'):
            gate.summarize(self.b,p)

    def test_incomplete_and_relabelled_observations(self):
        for bad in (self.p[:-1],[[]]*240,[[None,None]]*240,[[self.p[0][0],(0,)*6]]*240):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,bad)
        p = deepcopy(self.p)
        r,t,w,a,b,c,h = p[66][0]
        p[66][0] = r,t,w,a-3,b+3,c,h
        with self.assertRaisesRegex(ValueError,'unknown: inconsistent spans'):
            gate.summarize(self.b,p)
        with self.assertRaisesRegex(ValueError,'unknown: RGB raster'):
            gate.measure(120,self.b,self.mid[:500])

    def test_visible_spokes_and_phase(self):
        rgb = np.array(draw(67,self.b))
        rgb[132:204,126:198] = rgb[132:204,197:125:-1].copy()
        with self.assertRaisesRegex(ValueError,'spoke phase guide copper F67'):
            gate.measure(67,self.b,rgb)
        blank = np.zeros((150,150,3),np.uint8)
        with self.assertRaisesRegex(ValueError,'unknown: spoke contrast'):
            gate.spokes(blank,75,75,60,0,'fixture')
        # A full printed pitch is indistinguishable; half a pitch is not.
        wing = self.mid[:1000,32:416]
        angle = (780-476)/60
        self.assertLess(gate.spokes(wing,240,476,60,angle+np.pi/4,'fixture'),2)
        with self.assertRaisesRegex(ValueError,'spoke phase'):
            gate.spokes(wing,240,476,60,angle+np.pi/8,'fixture')

    def test_receipts(self):
        root = ROOT/'evidence/footlights'
        proof,pair,review = [json.loads((root/(p+'.json')).read_text()) for p in ('proof','paired','review')]
        self.assertEqual(bindings('footlights'),proof['inputs_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        self.assertEqual(proof['picture']['measurements'],pair['original']['measurements'])
        self.assertEqual(proof['negative_control']['reason'],pair['balance']['reason'])
        self.assertEqual(pair['alternate']['negative_control']['reason'],pair['balance']['reason'])
        self.assertEqual(pair['alternate']['blocked_under_house'],'unknown: rig copper F0')
        self.assertEqual(pair['trace'],json.loads(json.dumps(self.p)))
        for key in ('proof','paired'):
            self.assertEqual(review[key+'_sha256'],sha(root/(key+'.json')))
        for key,file in [('comparison','comparison.jpg'),('alternate_sheet','alternate.jpg')]:
            self.assertEqual(pair[key+'_sha256'],sha(root/file))
        for key in ('original','alternate',*TESTS):
            self.assertEqual(pair[key]['exact_pts'],240)
            self.assertEqual(pair[key]['unique_rgb_frames'],240)
        for mode,(reason,frames) in TESTS.items():
            row = pair[mode]
            self.assertEqual(row['reason'],reason)
            self.assertEqual(row['changed_frames'],frames)
            if mode in ('balance','reversal'):
                self.assertEqual(row['independent_Y_pairs'],480)
                self.assertEqual(row['identical_hems'],480)
                self.assertEqual(row['unchanged_combined_routes'],240)
                self.assertTrue(row['exact_rgb_translation'])
                self.assertEqual(len(row['errors']),2*len(frames))
                for change in row['changes']:
                    self.assertEqual(sum(change['straight_px']),2608)
            elif mode=='mirror':
                self.assertEqual(row['phase_frames'],[67])
                self.assertEqual(row['status'],'reject')
                self.assertTrue(row['exact_rgb_reflection'])
            else:
                self.assertEqual(row['status'],'unknown')
                self.assertEqual(row['unreadable_frames'],frames)
