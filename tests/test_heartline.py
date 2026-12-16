"""Heartline: verify relative motion and the visible history of each line."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import heartline as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.heartline import draw


def ideal(b):
    hoop,track,contact,events=gate.planned(b)
    thread=np.arange(360)[:,None]>=events
    return np.column_stack((hoop,hoop+track,contact,thread,np.zeros(360),np.full((360,21),49)))


class Heartline(unittest.TestCase):
    def setUp(self):
        self.b=load('heartline')

    def test_brief_and_backend(self):
        for value in [0,184,204,185.,True,'185',None]:
            with self.assertRaisesRegex(ValueError,'return_at'):
                checked(dict(self.b,return_at=value))
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in [dict(return_value='4.12.0.88'),dict(side_effect=ImportError)]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_both_paths_and_reverse_seek(self):
        for r in [185,203]:
            b=checked(dict(self.b,return_at=r))
            p=ideal(b)
            repeat=draw(159,b)
            for f in reversed(gate.keyframes(b)+[32,36,37,136,137,r-1,r+23,r+24]):
                p[f]=gate.measure(f,b,np.asarray(draw(f,b)))
            self.assertEqual(repeat.tobytes(),draw(159,b).tobytes())
            stats=gate.summarize(b,p)
            self.assertEqual(stats['contacts'],list(range(13,134,12))+list(range(r,r+121,12)))
            self.assertEqual(stats['first_thread_frames'],list(range(25,134,12))+list(range(r+12,r+121,12)))
            self.assertEqual(stats['jump_frames'],[137,r-1])
            with self.assertRaisesRegex(ValueError,'needle_px F'):
                gate.summarize(dict(b,return_at=388-r),p)

    def test_one_false_site_on_the_cut(self):
        p=ideal(self.b)
        p[159,25]=1/49
        with self.assertRaisesRegex(ValueError,'bridge_fraction F159:'):
            gate.summarize(self.b,p)
        self.assertFalse(gate.errors(self.b,p)['contact_errors'].any())

    def test_premature_then_missing_then_recovered(self):
        for f in (208,209,347):
            p=ideal(self.b)
            p[f,16]=1-p[f,16]
            with self.assertRaisesRegex(ValueError,f'stitch_fraction F{f}:'):
                gate.summarize(self.b,p)
            self.assertTrue(np.array_equal(p[-1],ideal(self.b)[-1]))

    def test_strokes_require_explicit_contact(self):
        p=ideal(self.b)
        for f in (86,159,185):
            q=p.copy()
            q[f,4]=1-p[f,4]
            with self.assertRaisesRegex(ValueError,f'contact_errors F{f}:'):
                gate.summarize(self.b,q)

    def test_relative_gate_when_each_track_is_within_tolerance(self):
        p=ideal(self.b)
        p[159,0]-=.61
        p[159,2]+=.61
        with self.assertRaisesRegex(ValueError,'relative_px F159:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[158:160,2]+=[.85,-.85]
        with self.assertRaisesRegex(ValueError,'relative_step_px F159:'):
            gate.summarize(self.b,p)

    def test_uncertain_discs_shaft_and_cloth(self):
        original=np.asarray(draw(159,self.b))
        seen=gate.measure(159,self.b,original)
        for (x,y),key in [(seen[:2]+[-419,0],'hoop'),(seen[2:4],'needle'),
                          (seen[2:4]-[0,50],'shaft'),(seen[:2]-[0,42],'dark seam')]:
            x,y=round(x),round(y)
            q=original.copy()
            q[y-12:y+12,x-12:x+12]=0
            with self.assertRaisesRegex(ValueError,'unknown: '+key):
                gate.measure(159,self.b,q)
        for colour,key in [([33,241,223],'hoop'),([237,32,212],'needle')]:
            q=original.copy()
            q[390:404,550:564]=colour
            with self.assertRaisesRegex(ValueError,'unknown: '+key):
                gate.measure(159,self.b,q)

    def test_chart_moves_with_cloth_before_motion_is_judged(self):
        rgb=np.asarray(draw(133,self.b))
        a=gate.measure(133,self.b,rgb)
        b=gate.measure(133,self.b,np.roll(rgb,27,axis=1))
        np.testing.assert_allclose(b[:4]-a[:4],[27,0,27,0],atol=1e-8)
        np.testing.assert_array_equal(a[4:],b[4:])
        p=ideal(self.b)
        p[133]=b
        with self.assertRaisesRegex(ValueError,'hoop_px F133:'):
            gate.summarize(self.b,p)

    def test_unknown_evidence(self):
        p=ideal(self.b)
        for q in [p[:-1],p[:,:45],p.tolist()[:-1]+[None],np.full_like(p,np.nan)]:
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)
        for i,v in [(4,.5),(14,2),(29,19),(29,49.5),(1,-100)]:
            q=p.copy()
            q[35,i]=v
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)


class Evidence(unittest.TestCase):
    def test_controls_leave_the_motion_and_ending_alone(self):
        folder=ROOT/'evidence/heartline'
        def read(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('heartline'))
        self.assertEqual(sha(folder/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(folder/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        for name,span,key in [('bridge',list(range(157,162)),'bridge_fraction'),
                              ('early',list(range(189,193)),'stitch_fraction')]:
            row=pair[name]
            self.assertEqual(row['status'],'reject')
            self.assertEqual(row['changed_frames'],span)
            self.assertEqual(row['misses'],{k:span if k==key else [] for k in gate.LIMITS})
            self.assertEqual(row['last_rgb_sha256'],pair['original']['last_rgb_sha256'])
            self.assertEqual(row['altered_pixels_outside_target'],0)
            for prop in ('needle_positions','press_states','hoop_positions'):
                self.assertEqual(row['identical_'+prop],360)
        for name in ['hoop','needle']:
            self.assertEqual(pair[name]['unknown_frames'],[159])
            self.assertEqual(pair[name]['status'],'unknown')
        alt=pair['alternate']
        self.assertTrue(alt['rejected_under_original'].startswith('needle_px F'))
        self.assertTrue(alt['negative_control']['rejected'])
        for r,m in [(185,proof['picture']['measurements']),(203,alt['measurements'])]:
            self.assertEqual(m['jump_frames'],[137,r-1])
            self.assertEqual(m['stitch_states'],7200)
            self.assertEqual(m['bridge_states'],360)
            self.assertGreaterEqual(m['minimum_visible_per_line'],20)
            for k,limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k],limit)
