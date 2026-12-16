"""Reversing readout, reversing travel and losing evidence are different events."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import slipstream as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.slipstream import draw
from tools.slipstream_pair import invariants,exact_flip


class Slipstream(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('slipstream')
        cls.alt = checked(dict(cls.b,readout='bottom-first'))
        cls.art = np.asarray(draw(150,cls.b))
        cls.p = np.array([gate.measure(f,cls.b,np.asarray(draw(f,cls.b))) for f in range(300)])
        cls.folder = ROOT/'evidence/slipstream'
        cls.proof,cls.pair,cls.review = [json.loads((cls.folder/(n+'.json')).read_text())
                                       for n in ('proof','paired','review')]

    def test_brief_and_backend(self):
        for option in (None,True,{},[],'auto','bottom',4):
            with self.assertRaisesRegex(ValueError,'readout must'):
                checked(dict(self.b,readout=option))
        self.addCleanup(gate.backend.cache_clear)
        for error in [dict(side_effect=ImportError),dict(return_value='4.12.0.88')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**error), self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_tracks_and_seek(self):
        np.testing.assert_array_equal(draw(150,self.b),self.art)
        rows = self.p[:,:,:4].reshape(300,8).tolist()
        self.assertEqual(rows,self.pair['trace']['rows'])
        self.assertEqual(rows[150],[960,-16,0,16,960,16,0,-16])
        self.assertEqual(gate.summarize(self.b,self.p),self.proof['picture']['measurements'])
        self.assertEqual(self.proof['negative_control']['reason'],self.pair['reverse']['reason'])

    def test_direction_comes_from_motion_not_lane_or_position(self):
        # The crossing looks identical, but the same row slope now means the other order.
        other = self.p.copy()
        other[:,:,0] = 1920-other[:,:,0]
        np.testing.assert_array_equal(other[150],self.p[150])
        self.assertTrue(gate.inspect(self.b,other)[3].all())
        self.assertFalse(gate.inspect(self.alt,other)[3].any())
        m = gate.summarize(self.alt,other)
        self.assertEqual(m['tracks']['upper']['velocity_px_per_frame'],-4)
        self.assertEqual(m['tracks']['lower']['velocity_px_per_frame'],4)

    def test_one_shot_and_five_frame_reversals(self):
        for name,k,frames in [('reverse',0,list(range(148,153))),('blink',1,[185])]:
            p = self.p.copy()
            before,after = {},{}
            x,y = gate.PATCH[name]
            for f in frames:
                before[f] = np.asarray(draw(f,self.b))
                after[f] = before[f].copy()
                after[f][y:y+128,x:x+96] = before[f][y:y+128,x:x+96][::-1]
                p[f] = gate.measure(f,self.b,after[f])
            self.assertTrue(exact_flip(before,after,name,frames)['outside_crop_bit_identical'])
            bad = [[],[]]
            bad[k] = frames
            invariants(self.p,p,bad)
            with self.assertRaisesRegex(ValueError,f'{gate.LANES[k]}_readout F{frames[0]}:'):
                gate.summarize(self.b,p)
            item = self.pair[name]
            self.assertEqual(item['wrong_order'],dict(zip(gate.LANES,bad)))
            self.assertEqual(item['changed_frames'],frames)
            self.assertTrue(item['outside_crop_bit_identical'])
            self.assertEqual(item['same_width_rows'],76800)
            self.assertTrue(all(item[key]==600 for key in ('same_absolute_slopes','same_centre_tracks',
                                'same_areas','same_top_bottom_absolute_offsets','same_midpoints')))

    def test_no_guess_at_a_stop_or_jump(self):
        for f in (0,18,298):
            p = self.p.copy()
            p[f+1,0,0] = p[f,0,0]
            with self.assertRaisesRegex(ValueError,'unknown: motion'):
                gate.summarize(self.b,p)
        p = self.p.copy()
        p[133:137,0] = p[132,0]
        vel = gate.velocity(p[:,:,0])
        self.assertEqual(np.flatnonzero(np.isnan(vel[:,0])).tolist(),list(range(132,138)))
        self.assertTrue(np.all(vel[:,1]==-4))
        stop = self.pair['stop']
        self.assertEqual(stop['unresolved_velocity'],{'upper':list(range(132,138)),'lower':[]})
        self.assertEqual(stop['changed_frames'],[133,134,135,136])
        self.assertEqual(stop['status'],'unknown')

    def test_visibility_and_fixed_camera(self):
        for x,y,reason in [(64,556,'station'),(854,388,'lamp'),(960,388,'stripe')]:
            art = self.art.copy()
            art[y-16:y+16,x-16:x+16] = 0
            with self.assertRaisesRegex(ValueError,'unknown: .*'+reason):
                gate.measure(150,self.b,art)
        for dx in (-8,1,4):
            with self.assertRaisesRegex(ValueError,'unknown: fixed station'):
                gate.measure(150,self.b,np.roll(self.art,dx,axis=1))
        for name in ('cover','lamp','station'):
            self.assertEqual(self.pair[name]['unreadable_frames'],[150])
            self.assertEqual(self.pair[name]['status'],'unknown')
            self.assertNotIn('wrong_order',self.pair[name])

    def test_individual_rows_survive_the_fit(self):
        # Two equal and opposite local kinks leave area, ends, centre and mean untouched.
        art = self.art.copy()
        for y,d in [(359,3),(416,-3)]:
            art[y,912:1008] = np.roll(art[y,912:1008],d,axis=0)
        with self.assertRaisesRegex(ValueError,'unknown: nonlinear stripe'):
            gate.measure(150,self.b,art)
        art = self.art.copy()
        art[388,960] = 0
        with self.assertRaisesRegex(ValueError,'unknown: incomplete stripe rows'):
            gate.measure(150,self.b,art)

    def test_unusable_input(self):
        for rgb in (None,self.art[:100],self.art.astype(float),self.art[:,:,0]):
            with self.assertRaisesRegex(ValueError,'unknown: RGB'):
                gate.measure(150,self.b,rgb)
        for probes in (self.p[:-1],self.p[:,0],['missing'],np.full(self.p.shape,np.nan)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,probes)
        for j,value in ((0,360.5),(2,1),(5,.51),(6,4095),(7,31),(8,33)):
            p = self.p.copy()
            p[12,0,j] = value
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,p)

    def test_alternate_and_receipts(self):
        item = self.pair['alternate']
        self.assertEqual(item['wrong_panels_under_original'],600)
        self.assertEqual(item['status'],'pass')
        self.assertEqual(item['negative_control']['reason'],'upper_readout F148: +0.250151 px/row at +4 px/frame')
        self.assertEqual(self.proof['inputs_sha256'],bindings('slipstream'))
        for name in ('proof','paired'):
            self.assertEqual(self.review[name+'_sha256'],sha(self.folder/(name+'.json')))
        self.assertEqual(self.proof['media_sha256'],self.pair['original']['media_sha256'])
        self.assertEqual(self.pair['comparison_sha256'],sha(self.folder/'comparison.jpg'))
        self.assertEqual(self.pair['alternate_sheet_sha256'],sha(self.folder/'alternate.jpg'))
        for key in ('original','alternate','reverse','blink','stop','cover','lamp','station'):
            self.assertEqual(self.pair[key]['unique_rgb_frames'],300)
            self.assertEqual(self.pair[key]['exact_pts'],300)
