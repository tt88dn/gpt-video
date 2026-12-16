"""A perfectly placed ribbon can still be on the wrong side of a crossing."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import skybraid as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.skybraid import draw


def ideal(b):
    xy,ends,order=gate.planned(b)
    c=np.zeros((300,3,8))
    c[:,:,:2]=xy
    c[:,:,2:4]=[[1,-1],[-1,1],[1,-1]]
    c[:,:,5:7]=[74,75]
    c[:,:,7]=order
    return np.column_stack((c.reshape(300,-1),ends.reshape(300,-1)))


class Skybraid(unittest.TestCase):
    def setUp(self):
        self.b=load('skybraid')

    def test_brief_and_dependency(self):
        for v in ('teal',None,1,True,'Rose',['jade']):
            with self.assertRaisesRegex(ValueError,'first_over'):
                checked(dict(self.b,first_over=v))
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in [dict(return_value='4.12.0.88'),dict(side_effect=ImportError)]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_reverse_seek_and_each_design(self):
        for i,first in enumerate(gate.NAMES):
            b=checked(dict(self.b,first_over=first))
            p=ideal(b)
            earlier=draw(150,b)
            for f in reversed(gate.keyframes(b)):
                p[f]=gate.measure(f,b,np.asarray(draw(f,b)))
            self.assertEqual(earlier.tobytes(),draw(150,b).tobytes())
            self.assertEqual(gate.summarize(b,p)['over_left_to_right'],
                             [first,gate.NAMES[1-i],first])
            with self.assertRaisesRegex(ValueError,'order_errors F0:'):
                gate.summarize(dict(b,first_over=gate.NAMES[1-i]),p)

    def test_single_layer_error_each_crossing(self):
        for j in range(3):
            p=ideal(self.b)
            p[211,7+8*j]=1-p[211,7+8*j]
            with self.assertRaisesRegex(ValueError,'order_errors F211:'):
                gate.summarize(self.b,p)
            self.assertEqual(gate.errors(self.b,p)['crossing_px'].max(),0)

    def test_top_colour_alone_does_not_prove_a_weave(self):
        rgb=np.asarray(draw(150,self.b))
        for x,y in ((939,519),(981,561),(939,561),(981,519)):
            q=rgb.copy()
            q[y-4:y+4,x-4:x+4]=0
            np.testing.assert_array_equal(q[540,960],rgb[540,960])
            with self.assertRaisesRegex(ValueError,'unknown: overlap C2'):
                gate.measure(150,self.b,q)

    def test_each_arm_missing_blocks_the_fit(self):
        rgb=np.asarray(draw(150,self.b))
        for x in (460,960,1460):
            for dx,dy in ((-100,-100),(100,-100),(-100,100),(100,100)):
                q=rgb.copy()
                q[540+dy,x+dx-5:x+dx+5]=0
                with self.assertRaisesRegex(ValueError,'unknown: free span'):
                    gate.measure(150,self.b,q)

    def test_four_bent_rows_escape_an_average_fit(self):
        q=np.array(draw(150,self.b))
        q[436:440,990:1140]=np.roll(q[436:440,990:1140],2,axis=1)
        p=ideal(self.b)
        p[150]=gate.measure(150,self.b,q)
        errors=gate.errors(self.b,p)
        for key,series in errors.items():
            self.assertEqual(series.max()>gate.LIMITS[key],key=='arm_residual_px')
        with self.assertRaisesRegex(ValueError,'arm_residual_px F150:'):
            gate.summarize(self.b,p)

    def test_path_is_measured_before_timing(self):
        rgb=np.asarray(draw(150,self.b))
        p=ideal(self.b)
        a=gate.measure(150,self.b,rgb)
        p[150]=gate.measure(150,self.b,np.roll(rgb,9,axis=1))
        np.testing.assert_allclose(p[150,[0,8,16,24,26,28,30]]-a[[0,8,16,24,26,28,30]],
                                   9,atol=.001)
        np.testing.assert_array_equal(p[150,[7,15,23]],a[[7,15,23]])
        with self.assertRaisesRegex(ValueError,'crossing_px F150:'):
            gate.summarize(self.b,p)
        q=rgb.copy()
        q[300:400,50:220]=0
        with self.assertRaisesRegex(ValueError,'unknown: flower'):
            gate.measure(150,self.b,q)

    def test_subthreshold_position_can_jump(self):
        for col,key in [(0,'crossing_step_px'),(24,'endpoint_step_px')]:
            p=ideal(self.b)
            p[93:95,col]+=[.7,-.7]
            with self.assertRaisesRegex(ValueError,key+' F94:'):
                gate.summarize(self.b,p)

    def test_arm_fit_quality_and_malformed_evidence(self):
        p=ideal(self.b)
        for col,key in [(2,'slope_error'),(4,'arm_residual_px')]:
            q=p.copy()
            q[101,col]+=2
            with self.assertRaisesRegex(ValueError,key+' F101:'):
                gate.summarize(self.b,q)
        for q in [p[:-1],p[:,1:],np.full_like(p,np.nan),p.tolist()[:-1]+[None]]:
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)
        for col,value in [(7,-1),(15,.5),(5,69),(6,73),(4,-.01)]:
            q=p.copy()
            q[153,col]=value
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)


class Evidence(unittest.TestCase):
    def test_same_geometry_same_ending_one_bad_crossing(self):
        folder=ROOT/'evidence/skybraid'
        def read(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('skybraid'))
        self.assertEqual(sha(folder/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(folder/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        bad=pair['swap']
        frames=list(range(148,153))
        self.assertEqual(bad['status'],'reject')
        self.assertEqual(bad['changed_frames'],frames)
        self.assertEqual(bad['misses'],{k:frames if k=='order_errors' else [] for k in gate.LIMITS})
        self.assertEqual(bad['last_rgb_sha256'],pair['original']['last_rgb_sha256'])
        self.assertEqual(bad['identical_crossing_positions'],900)
        self.assertEqual(bad['identical_terminals'],1200)
        self.assertEqual(bad['identical_slopes'],1800)
        self.assertEqual(bad['outside_68px_diamond_changed'],0)
        self.assertLessEqual(max(bad['maximum_changed_pixel_l1_px']),68)
        self.assertEqual(bad['middle_after'],['rose']+['jade']*5+['rose'])
        for name in ['arm','centre']:
            self.assertEqual(pair[name]['unknown_frames'],[150])
            self.assertEqual(pair[name]['status'],'unknown')
        alt=pair['alternate']
        self.assertTrue(alt['rejected_under_original'].startswith('order_errors F0:'))
        self.assertTrue(alt['negative_control']['rejected'])
        for i,m in enumerate([proof['picture']['measurements'],alt['measurements']]):
            self.assertEqual(m['over_left_to_right'],
                             [gate.NAMES[i],gate.NAMES[1-i],gate.NAMES[i]])
            self.assertEqual(m['observed_crossings'],900)
            self.assertEqual(m['free_spans'],3600)
            for k,limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k],limit)
