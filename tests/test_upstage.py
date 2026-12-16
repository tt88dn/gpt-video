"""The pink button, four endpoints and two axes are independent observations."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import upstage as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes import upstage as art


def ideal(b):
    tracks=[]
    for f in range(b['frames']):
        u=gate.deck_target(f,b['turn'])-.25
        v=901.75
        w=np.sqrt(720**2-(v-u)**2)
        left=653.75
        right=left+w
        cross=[(left+right)/2,(u+v)/2]
        tracks.append([[left,u],[left,v],[right,u],[right,v],cross,
                       [u-43]*2,[v+43]*2,[u]*2,[v]*2,
                       cross,[w/720,(v-u)/720],cross,[w/720,(u-v)/720]])
    return np.array(tracks)


class Upstage(unittest.TestCase):
    def setUp(self):
        self.b=load('upstage')

    def test_explicit_reversal(self):
        for t in [True,None,0,119,120.0,151,'150',float('nan')]:
            with self.assertRaisesRegex(ValueError,'turn'):
                checked(dict(self.b,turn=t))

    def test_dependency_failure_is_not_approval(self):
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in [{'return_value':'4.12.0.88'},{'side_effect':ImportError}]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_reversal_seeks_and_changed_brief(self):
        for turn in [150,120]:
            b=checked(dict(self.b,turn=turn))
            p=ideal(b)
            start=art.draw(turn,b)
            for f in reversed(gate.keyframes(b)):
                p[f]=gate.measure(f,b,np.asarray(art.draw(f,b)))
            self.assertEqual(start.tobytes(),art.draw(turn,b).tobytes())
            self.assertEqual(gate.summarize(b,p)['axes'],600)
            with self.assertRaisesRegex(ValueError,'deck_px F'):
                gate.summarize(dict(b,turn=270-turn),p)

    def test_one_frame_not_the_mean(self):
        p=ideal(self.b)
        p[119,4]+=[1.1,1.1]
        with self.assertRaisesRegex(ValueError,'button_px F119:'):
            gate.summarize(self.b,p)
        self.assertLess(gate.diagnostics(self.b,p)['length_px'].max(),1e-10)
        p=ideal(self.b)
        p[120,2:4,0]+=4
        with self.assertRaisesRegex(ValueError,'length_px F120:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[142,7]+=[-2,2]
        with self.assertRaisesRegex(ValueError,'rail_px F142:'):
            gate.summarize(self.b,p)

    def test_fit_is_not_an_endpoint_join(self):
        # Shift only the orange ink. The four pins and the button do not move.
        q=np.array(art.draw(75,self.b))
        observed=gate.measure(75,self.b,q)
        mask=gate.backend().inRange(q,(220,87,0),(255,142,60))
        y,x=np.where(mask[553:894,680:1380])
        y,x=y+553,x+680
        ink=q[y,x].copy()
        q[y,x]=[32,22,46]
        q[y+4,x]=ink
        moved=gate.measure(75,self.b,q)
        self.assertTrue(np.array_equal(observed[:9],moved[:9]))
        p=ideal(self.b)
        p[75]=moved
        errors=gate.diagnostics(self.b,p)
        self.assertGreater(errors['alignment_px'][75],3)
        self.assertGreater(errors['button_px'][75],3)
        self.assertLess(errors['length_px'][75],1)
        with self.assertRaisesRegex(ValueError,'alignment_px F75:'):
            gate.summarize(self.b,p)

    def test_hidden_and_ambiguous(self):
        src=np.asarray(art.draw(75,self.b))
        for x,y,key in [(654,545,'pin'),(654,902,'pin'),(1280,545,'shoe'),
                        (1280,902,'shoe'),(967,724,'button'),(770,611,'orange'),
                        (770,836,'blue'),(990,502,'edge'),(540,902,'rail')]:
            q=src.copy()
            q[y-21:y+21,x-24:x+24]=0
            with self.assertRaisesRegex(ValueError,'unknown: '+key):
                gate.measure(75,self.b,q)
        q=src.copy()
        q[610:660,780:830]=src[699:749,942:992]
        with self.assertRaisesRegex(ValueError,'unknown: button'):
            gate.measure(75,self.b,q)

    def test_invalid_observations(self):
        p=ideal(self.b)
        for broken in (p[:-1],p[:,:12],p.tolist()[:-1]+[None],np.full_like(p,np.nan)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,broken)
        p[0,10]=p[0,12]
        with self.assertRaisesRegex(ValueError,'unknown: ambiguous crossing'):
            gate.summarize(self.b,p)


class Evidence(unittest.TestCase):
    def test_disjoint_controls_and_verified_turns(self):
        folder=ROOT/'evidence/upstage'
        def read(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('upstage'))
        self.assertEqual(sha(folder/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(folder/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        for mode,span in [('button',list(range(73,78))),('rail',[75])]:
            row=pair[mode]
            self.assertEqual(row['misses'],{k:span if k==mode+'_px' else [] for k in gate.LIMITS})
            self.assertEqual(row['changed_frames'],span)
            self.assertEqual(row['identical_lengths'],600)
            self.assertEqual(row['identical_axis_intersections'],300)
            self.assertEqual(row['changed_pixels_outside_target'],0)
        self.assertGreater(min(pair['button']['button_error_px'].values()),23)
        for mode in ['shoe','axis','centre']:
            self.assertEqual(pair[mode]['unknown_frames'],[75])
            self.assertEqual(pair[mode]['status'],'unknown')
        alt=pair['alternate']
        self.assertTrue(alt['rejected_under_original'].startswith('deck_px F'))
        self.assertTrue(alt['negative_control']['rejected'])
        for turn,stats in [(150,proof['picture']['measurements']),(120,alt['measurements'])]:
            self.assertEqual(stats['turn'],turn)
            self.assertEqual(stats['shoes'],600)
            self.assertEqual(stats['buttons'],300)
            self.assertEqual(stats['axes'],600)
            for k,limit in gate.LIMITS.items():
                self.assertLessEqual(stats['maxima'][k],limit)
