"""The observed history decides age, not component order, colour or artwork."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import starwake as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.starwake import draw
from tools.starwake_pair import TESTS,exchange


class Starwake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('starwake')
        cls.alt = checked(dict(cls.b,afterglow='long'))
        cls.p = [list(gate.measure(f,cls.b,np.asarray(draw(f,cls.b)))) for f in range(240)]
        cls.obs = gate.inspect(cls.b,cls.p)
        cls.art = np.asarray(draw(120,cls.b))

    def test_brief_and_backend(self):
        for option in (True,0,None,[],{},'12','auto'):
            with self.assertRaisesRegex(ValueError,'afterglow'):
                checked(dict(self.b,afterglow=option))
        self.addCleanup(gate.backend.cache_clear)
        for err in [dict(side_effect=ImportError),dict(return_value='4.12.0.88')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**err),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_site_warmup_and_seek(self):
        np.testing.assert_array_equal(self.art,draw(120,self.b))
        for f in range(240):
            for k in (0,1):
                self.assertEqual([r[0] for r in self.obs[f][k]],[t for t in (12,24,36) if f>=t])
        m = gate.summarize(self.b,self.p)
        self.assertEqual(m['unavailable_pre_start_slots'],144)
        self.assertEqual(m['checked_echoes'],1296)
        self.assertEqual(m['sites_per_dial'],[228,216,204])
        with self.assertRaisesRegex(ValueError,'unknown: echo count sun F12'):
            gate.summarize(self.alt,self.p)

    def test_observation_order_and_own_history(self):
        reverse = [[(h,stamps[::-1]) for h,stamps in pair] for pair in self.p]
        self.assertEqual(gate.inspect(self.b,reverse),self.obs)
        p = deepcopy(self.p)
        # Maps a moon stamp to the other dial's coordinate system.
        (x,y,z) = p[120][1][1][0]
        h,stamps = p[120][0]
        p[120][0] = h,((x-920,y,z),*stamps[1:])
        with self.assertRaisesRegex(ValueError,'unknown: no observed site sun F120'):
            gate.inspect(self.b,p)

    def test_wrong_lag_even_when_brightness_is_monotone(self):
        p = deepcopy(self.p)
        h,stamps = p[120][0]
        p[120][0] = h,((*p[95][0][0],154),stamps[0],stamps[2])
        with self.assertRaisesRegex(ValueError,'sun_age F120: observed 25 frames, brightness calls for 24'):
            gate.summarize(self.b,p)

    def test_signed_swaps(self):
        for mode,k in [('swap',0),('blink',1)]:
            p = deepcopy(self.p)
            windows = gate.windows(self.b,mode)
            for f,rect in windows.items():
                img = np.asarray(draw(f,self.b))
                bad = exchange(img,rect)
                self.assertEqual(img.sum(),bad.sum())
                np.testing.assert_array_equal(exchange(bad,rect),img)
                p[f] = gate.measure(f,self.b,bad)
            errors = gate.faults(self.b,gate.inspect(self.b,p))
            self.assertEqual(errors,[(f,k,i,48-i) for f in windows for i in (12,36)])
            with self.assertRaisesRegex(ValueError,f'{gate.SIDES[k]}_age F{min(windows)}:'):
                gate.summarize(self.b,p)

    def test_missing_duplicate_and_premature(self):
        h,s = self.p[120][0]
        for f,stamps in [(11,s[:1]),(12,()),(120,s[1:]),(120,s+s[:1])]:
            p = deepcopy(self.p)
            p[f][0] = p[f][0][0],stamps
            with self.assertRaisesRegex(ValueError,f'unknown: echo count sun F{f}'):
                gate.inspect(self.b,p)
        for stamps,why in [(s[:2]+s[:1],'repeated site'),
                           ((s[0][:2]+(154,),*s[1:]),'repeated brightness'),
                           ((s[0][:2]+(185,),*s[1:]),'brightness')]:
            p = deepcopy(self.p)
            p[120][0] = h,stamps
            with self.assertRaisesRegex(ValueError,'unknown: '+why):
                gate.inspect(self.b,p)

    def test_no_unique_age_or_resolved_turn(self):
        h = [pair[0][0] for pair in self.p[:121]]
        h[109] = h[108]
        with self.assertRaisesRegex(ValueError,'unknown: nonunique history'):
            gate.resolve(h,self.p[120][0][1],(12,24,36),'fixture')
        line = [(j*8,0) for j in range(49)]
        stamps = [(line[-1-age][0],0,tone) for age,tone in zip((12,24,36),gate.TONES)]
        with self.assertRaisesRegex(ValueError,'unknown: unresolved arc'):
            gate.resolve(line,stamps,(12,24,36),'fixture')

    def test_local_hold_and_visibility(self):
        p = deepcopy(self.p)
        p[74][1] = p[73][1]
        with self.assertRaisesRegex(ValueError,'unknown: head motion moon F74'):
            gate.inspect(self.b,p)
        for x,y,why in [(500,224,'head'),(314,284,'echo')]:
            img = self.art.copy()
            img[y-5:y+5,x-2:x+2] = 0
            with self.assertRaisesRegex(ValueError,'unknown: '+why):
                gate.measure(120,self.b,img)
        img = self.art.copy()
        img[183:265,535:617] = img[183:265,459:541].copy()
        with self.assertRaisesRegex(ValueError,'unknown: head count sun'):
            gate.measure(120,self.b,img)

    def test_malformed(self):
        for rgb in (None,self.art[:100],self.art.astype(float),self.art[:,:,0]):
            with self.assertRaisesRegex(ValueError,'unknown: RGB'):
                gate.measure(120,self.b,rgb)
        for obs in (None,self.p[:-1],[None]*240,[[(),()]]*240):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.inspect(self.b,obs)

    def test_receipts(self):
        folder = ROOT/'evidence/starwake'
        proof,pair,review = [json.loads((folder/(n+'.json')).read_text()) for n in ('proof','paired','review')]
        self.assertEqual(proof['inputs_sha256'],bindings('starwake'))
        self.assertEqual(pair['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(pair['original']['measurements'],proof['picture']['measurements'])
        self.assertEqual(pair['swap']['reason'],proof['negative_control']['reason'])
        self.assertEqual(pair['alternate']['measurements']['checked_echoes'],1248)
        self.assertEqual(pair['alternate']['measurements']['unavailable_pre_start_slots'],192)
        self.assertEqual(pair['alternate']['negative_control']['reason'],'sun_age F118: observed 16 frames, brightness calls for 48')
        for name in ('proof','paired'):
            self.assertEqual(review[name+'_sha256'],sha(folder/(name+'.json')))
        for img,field in [('comparison','comparison'),('alternate','alternate_sheet')]:
            self.assertEqual(pair[field+'_sha256'],sha(folder/(img+'.jpg')))
        for name in (*TESTS,'original','alternate'):
            self.assertEqual(pair[name]['unique_rgb_frames'],240)
            self.assertEqual(pair[name]['exact_pts'],240)
        for name,(reason,indices) in TESTS.items():
            item = pair[name]
            self.assertEqual(item['changed_frames'],indices)
            self.assertTrue(item['reason'].startswith(reason))
            if name in ('swap','blink'):
                self.assertEqual(item['unchanged_echo_positions'],1296)
                self.assertTrue(item['exact_RGB_and_Y_patch_exchange'])
                self.assertEqual(len(item['age_errors']),2*len(indices))
                for frame in item['frame_luma']:
                    self.assertEqual(frame['original_Y'],frame['altered_Y'])
            else:
                self.assertEqual(item['unreadable_frames'],indices)
                self.assertEqual(item['status'],'unknown')
