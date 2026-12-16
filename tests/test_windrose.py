"""One ornament, two legitimate registrations and a seductive shortcut."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import windrose as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.windrose import compose,draw


class Windrose(unittest.TestCase):
    def setUp(self):
        self.b=load('windrose')

    def test_brief_and_reader_are_required(self):
        for v in (False,0,None,'top','CENTER',[],{}):
            with self.assertRaisesRegex(ValueError,'flower must be'):
                checked(dict(self.b,flower=v))
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_seeks_and_reprojection_on_both_layouts(self):
        for where in ('centre','low'):
            b=checked(dict(self.b,flower=where))
            probes=gate.reference(b)
            orig=np.asarray(draw(75,b))
            for f in reversed(gate.keyframes(b)):
                probes[f]=gate.measure(f,b,np.asarray(draw(f,b)))
            np.testing.assert_array_equal(np.asarray(draw(75,b)),orig)
            result=gate.summarize(b,probes)
            self.assertEqual(result['corners'],1200)
            self.assertEqual(result['flower'],where)
            flip=dict(b,flower='centre' if where=='low' else 'low')
            with self.assertRaisesRegex(ValueError,'flower_units F0:'):
                gate.summarize(flip,probes)

    def test_head_on_agreement_does_not_identify_the_algorithm(self):
        p=gate.reference(self.b)
        avg=p[:,:4].mean(axis=1)
        np.testing.assert_allclose(avg[[0,150]],p[[0,150],-1],atol=1e-9)
        np.testing.assert_allclose(avg[[75,225],0]-p[[75,225],-1,0],[-27.371398,27.371398],atol=.0001)
        # Exact screen means can drift smoothly. A simple step test accepts
        # the entire replacement trajectory; a registered position does not.
        p[:,-1]=avg
        errs,uv,_,gap=gate.analyse(self.b,p)
        self.assertLess(errs['flower_step_px'].max(),gate.LIMITS['flower_step_px'])
        self.assertLess(gap.max(),1e-9)
        self.assertLess(uv[75,0],-39)
        self.assertGreater(uv[225,0],39)
        with self.assertRaisesRegex(ValueError,'flower_units'):
            gate.summarize(self.b,p)

    def test_projected_offset_vs_screen_offset(self):
        b=checked(dict(self.b,flower='low'))
        p=gate.reference(b)
        p[:,-1]=gate.reference(self.b)[:,-1]+[0,26]
        errors=gate.analyse(b,p)[0]
        self.assertGreater(errors['flower_units'][0],4)
        self.assertLess(errors['flower_units'][75],.001)
        with self.assertRaisesRegex(ValueError,'flower_units F0:'):
            gate.summarize(b,p)

    def test_hidden_duplicated_and_punctured_caps(self):
        ref=np.asarray(draw(75,self.b))
        obs=gate.measure(75,self.b,ref)
        for x,y in np.rint(obs).astype(int):
            for which in ('cover','puncture','duplicate'):
                a=ref.copy()
                if which=='duplicate':
                    a[298:334,518:554]=a[y-18:y+18,x-18:x+18]
                else:
                    k=20 if which=='cover' else 3
                    a[y-k:y+k,x-k:x+k]=0
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.measure(75,self.b,a)

    def test_unsupported_or_crossed_face(self):
        with self.assertRaisesRegex(ValueError,'unknown: crossed or edge-on'):
            gate.measure(75,self.b,np.asarray(compose(75,self.b,66)))
        for index in ([0,2,1,3],[3,2,1,0],[0,0,2,3]):
            p=gate.reference(self.b)
            p[75,:4]=p[75,index]
            with self.assertRaisesRegex(ValueError,'unknown: crossed or edge-on kite F75'):
                gate.summarize(self.b,p)

    def test_wide_but_ill_conditioned_is_not_a_pass(self):
        p=gate.reference(self.b)
        q=p[75]
        q[:4]=gate.TRIM*[600/310,105/310]+[960,436]
        q[4:6]=gate.TACKS*[600/310,105/310]+[960,436]
        q[-1]=[960,436]
        self.assertGreater(gate.backend().contourArea(q[:4].astype('float32')),110000)
        with self.assertRaisesRegex(ValueError,'unknown: crossed or edge-on kite F75'):
            gate.summarize(self.b,p)

    def test_global_shift_does_not_look_like_a_print_error(self):
        p=gate.reference(self.b)
        p[75]+=np.array([7.,-4.])
        errs=gate.analyse(self.b,p)[0]
        self.assertLess(errs['flower_units'].max(),.001)
        with self.assertRaisesRegex(ValueError,'corner_px F75:'):
            gate.summarize(self.b,p)

    def test_tacks_are_not_part_of_the_fit(self):
        for point in (4,5):
            p=gate.reference(self.b)
            p[225,point,1]+=5
            with self.assertRaisesRegex(ValueError,'unknown: inconsistent tack F225'):
                gate.summarize(self.b,p)

    def test_one_bad_frame_and_return_step(self):
        p=gate.reference(self.b)
        p[225,-1]=p[225,:4].mean(axis=0)
        with self.assertRaisesRegex(ValueError,'flower_units F225:'):
            gate.summarize(self.b,p)
        e=gate.analyse(self.b,p)[0]
        for k in gate.LIMITS:
            expected=[] if k.startswith('corner') else [225,226] if 'step' in k else [225]
            self.assertEqual(np.flatnonzero(e[k]>gate.LIMITS[k]).tolist(),expected)

    def test_incoming_seam_counts(self):
        for ids,error in [(slice(None),'corner_step_px'),(-1,'flower_step_px')]:
            p=gate.reference(self.b)
            p[0,ids,0]+=.7
            p[-1,ids,0]-=.7
            with self.assertRaisesRegex(ValueError,error+' F0:'):
                gate.summarize(self.b,p)

    def test_invalid_inputs_never_approve(self):
        p=gate.reference(self.b)
        for q in (p[:-1],p[:,:6],np.full_like(p,np.nan),np.full_like(p,np.inf),np.zeros_like(p)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,q)
        p[75,-1]=[1500,120]
        with self.assertRaisesRegex(ValueError,'unknown: flower off paper F75'):
            gate.summarize(self.b,p)


class WindroseEvidence(unittest.TestCase):
    def test_paired_provenance(self):
        folder=ROOT/'evidence/windrose'
        proof,pair,review=[json.loads((folder/(name+'.json')).read_text())
                           for name in ('proof','paired','review')]
        self.assertEqual(proof['inputs_sha256'],bindings('windrose'))
        for name in ('proof','paired'):
            self.assertEqual(sha(folder/(name+'.json')),review[name+'_sha256'])
        self.assertEqual(sha(folder/'sheet.jpg'),proof['sheet_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        self.assertEqual(pair['limits'],gate.LIMITS)
        self.assertEqual(pair['layout'],proof['picture']['measurements']['flower'])
        self.assertEqual(pair['mean']['delta_px'],[-28,0])
        self.assertEqual(pair['window'],list(range(72,79)))
        self.assertEqual(pair['original']['status'],'pass')
        self.assertLess(max(pair['original']['head_on_gap_px']),1)
        for flower,case in [('centre',proof['picture']),('low',pair['alternate'])]:
            m=case['measurements']
            self.assertEqual(m['flower'],flower)
            self.assertEqual((m['corners'],m['held_out_tacks'],m['flowers'],m['planes']),(1200,600,300,300))
            self.assertTrue(m['loop_step'])
            self.assertLessEqual(m['max_tack_error_units'],m['tack_limit_units'])
            for k,v in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][k],v)
        self.assertTrue(pair['alternate']['rejected_under_original'].startswith('flower_units F0:'))
        self.assertTrue(pair['alternate']['negative_control']['reason'].startswith('flower_units F73:'))
        numeric=pair['continuous_mean_probe']
        self.assertEqual(numeric['misses']['flower_step_px'],0)
        self.assertGreater(numeric['misses']['flower_units'],280)
        self.assertLessEqual(max(numeric['head_on_units']),gate.LIMITS['flower_units'])
        r=pair['mean']
        self.assertEqual(r['reason'],proof['negative_control']['reason'])
        self.assertEqual(r['status'],'reject')
        self.assertEqual(r['changed_frames'],list(range(73,78)))
        self.assertEqual((r['identical_corners'],r['identical_tacks']),(1200,600))
        self.assertEqual(r['changed_pixels_outside_patch'],0)
        self.assertLess(max(r['mean_gap_px'][1:-1]),1.4)
        self.assertLess(r['max_original_diagonal_error_px'],1.25)
        self.assertGreater(min(r['wrong_diagonal_error_px']),26)
        for k,v in r['misses'].items():
            expected=[] if k.startswith('corner') else [73,78] if 'step' in k else list(range(73,78))
            self.assertEqual(v,expected)
        for mode in ('east','flower','steep','shift'):
            row=pair[mode]
            self.assertEqual(row['status'],'unknown')
            self.assertEqual(row['changed_frames'],[75])
            self.assertEqual(row['unknown_frames'],[75])
            self.assertEqual(row['unique_rgb_frames'],300)
