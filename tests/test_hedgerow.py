"""A moving reel cannot stand in for a moving print."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import hedgerow as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes import hedgerow as art


def ideal(b):
    f=np.arange(300)
    t=np.minimum(np.minimum(f/120,1),(299-f)/146)
    s=b['travel']*(1-np.cos(np.pi*t))*.5
    l=np.sqrt(240**2-104*s)
    r=np.sqrt(176**2+104*s)
    return np.column_stack([l,-2.26+(240-l)/52,r,-1.92+(r-176)/52,
                            733.75+s,589.75+0*s,929.75+s,589.75+0*s,
                            np.tile([498.25,498.25,681.25,681.25],(300,1))])


class Hedgerow(unittest.TestCase):
    def setUp(self):
        self.b=load('hedgerow')

    def test_brief_and_dependency(self):
        for travel in [None,False,0,257,208.0,'208',float('nan')]:
            with self.assertRaisesRegex(ValueError,'travel'):
                checked(dict(self.b,travel=travel))
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in [{'return_value':'4.12.0.88'},{'side_effect':ImportError}]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_reverse_seek_and_real_hold(self):
        for travel in [208,256]:
            b=checked(dict(self.b,travel=travel))
            p=ideal(b)
            start=art.draw(120,b)
            for f in reversed(gate.keyframes(b)):
                p[f]=gate.measure(f,b,np.asarray(art.draw(f,b)))
            self.assertEqual(start.tobytes(),art.draw(120,b).tobytes())
            self.assertNotEqual(start.tobytes(),art.draw(147,b).tobytes())
            self.assertTrue(np.array_equal(p[120],p[147]))
            self.assertEqual(gate.summarize(b,p)['signed_pairs'],1196)
            with self.assertRaisesRegex(ValueError,'radius_px F'):
                gate.summarize(dict(b,travel=464-travel),p)

    def test_one_print_can_slip_in_reverse(self):
        for column in [4,6]:
            p=ideal(self.b)
            p[226,column]=p[225,column]
            with self.assertRaisesRegex(ValueError,'paint_px F226:'):
                gate.summarize(self.b,p)
            e=gate.errors(self.b,p)
            self.assertEqual(np.flatnonzero(e['slip_px']>2.05).tolist(),[226,227])
            self.assertLess(e['rim_step_px'].max(),1e-9)
        p=ideal(self.b)
        p[148,4]+=2
        p[148,6]-=2
        with self.assertRaisesRegex(ValueError,'paint_px F148:'):
            gate.summarize(self.b,p)

    def test_right_speed_wrong_direction(self):
        p=ideal(self.b)
        step=p[226,6]-p[225,6]
        p[226,6]=p[225,6]-step
        self.assertAlmostEqual(abs(p[226,6]-p[225,6]),abs(step))
        e=gate.errors(self.b,p)
        self.assertAlmostEqual(e['slip_px'][226],abs(step)*2)
        self.assertGreater(e['slip_px'][226],gate.LIMITS['slip_px'])

    def test_interactions_fail_while_parts_pass(self):
        p=ideal(self.b)
        p[30,[0,2]]+=.5
        with self.assertRaisesRegex(ValueError,'area_px2 F30:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[20,1]-=.0058
        p[20,6]+=.9
        with self.assertRaisesRegex(ValueError,'registration_px F20:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[200:202,3]+=[.0028,-.0028]
        p[200:202,4]+=[-.55,.55]
        with self.assertRaisesRegex(ValueError,'slip_px F201:'):
            gate.summarize(self.b,p)

    def test_missing_and_ambiguous(self):
        rgb=np.asarray(art.draw(72,self.b))
        for x,y,key in [(350,393,'left rim'),(1570,375,'right rim'),
                        (359,473,'left index'),(1626,487,'right index'),
                        (900,590,'swallow'),(1097,590,'rose'),(900,498,'border')]:
            q=rgb.copy()
            q[y-18:y+18,x-20:x+20]=0
            with self.assertRaisesRegex(ValueError,'unknown: '+key):
                gate.measure(72,self.b,q)
        q=rgb.copy()
        q[527:653,664:790]=rgb[527:653,1034:1160]
        with self.assertRaisesRegex(ValueError,'unknown: rose'):
            gate.measure(72,self.b,q)
        # A second rim segment, not a larger legitimate radius.
        q=rgb.copy()
        q[357:364,340:361]=[54,239,222]
        with self.assertRaisesRegex(ValueError,'unknown: left rim'):
            gate.measure(72,self.b,q)

    def test_correspondence_is_not_just_a_colour_count(self):
        q=np.array(art.draw(72,self.b))
        # A blue rectangle with the right area is not a recognisable swallow.
        q[530:650,836:966]=[255,230,163]
        q[555:625,870:925]=[40,58,204]
        with self.assertRaisesRegex(ValueError,'unknown: swallow'):
            gate.measure(72,self.b,q)
        q=np.array(art.draw(72,self.b))
        q[685:705,340:360]=[214,41,235]
        with self.assertRaisesRegex(ValueError,'unknown: left index'):
            gate.measure(72,self.b,q)

    def test_bad_tracks(self):
        p=ideal(self.b)
        for broken in (p[:-1],p[:,:10],p.tolist()[:-1]+[None],np.full_like(p,np.nan),
                       np.zeros_like(p)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,broken)


class Evidence(unittest.TestCase):
    def test_two_holds_and_the_frame_after(self):
        folder=ROOT/'evidence/hedgerow'
        def read(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('hedgerow'))
        self.assertEqual(sha(folder/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(folder/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        span=list(range(68,73))
        for mode in ['print','coil']:
            row=pair[mode]
            self.assertEqual(row['status'],'reject')
            self.assertEqual(row['changed_frames'],span)
            self.assertEqual(row['identical_angles'],600)
            self.assertEqual(row['changed_pixels_outside_target'],0)
        ink=pair['print']
        self.assertEqual(ink['identical_radii'],600)
        self.assertEqual(ink['misses']['paint_px'],span)
        self.assertEqual(ink['misses']['slip_px'],span+[73])
        self.assertLess(max(ink['signed_print_lag_px'][-1]),-15)
        self.assertEqual(pair['coil']['identical_prints'],600)
        self.assertEqual(pair['coil']['misses']['radius_px'],span)
        for name in ['rim','rose']:
            self.assertEqual(pair[name]['unknown_frames'],[72])
            self.assertEqual(pair[name]['status'],'unknown')
        alt=pair['alternate']
        self.assertTrue(alt['rejected_under_original'].startswith('radius_px F'))
        self.assertTrue(alt['negative_control']['rejected'])
        for travel,stats in [(256,proof['picture']['measurements']),(208,alt['measurements'])]:
            self.assertEqual(stats['travel'],travel)
            self.assertEqual(stats['prints'],600)
            self.assertEqual(stats['radii'],600)
            self.assertLess(max(stats['hold_range_px']),.5)
            for k,limit in gate.LIMITS.items():
                self.assertLessEqual(stats['maxima'][k],limit)
