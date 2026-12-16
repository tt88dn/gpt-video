"""Both the direction and the timing of a rack focus must survive encoding."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import crosslight as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes import crosslight as art


def ideal(b):
    return [(gate.path(f),np.broadcast_to(gate.target(f,b)[:,None,None],(2,2,3)).copy())
            for f in range(b['frames'])]


class Focus(unittest.TestCase):
    def setUp(self):
        self.b=load('crosslight')

    def test_brief_bounds(self):
        for k,v in [('cross_at',137),('cross_at',163),('cross_at',150.),
                    ('half_pull',53),('half_pull',75),('half_pull',True),('first','red')]:
            with self.assertRaisesRegex(ValueError,k):
                checked(dict(self.b,**{k:v}))

    def test_known_blur_ladder_and_phases(self):
        cal=gate.calibrate()
        self.assertEqual(len(cal['sigma_px'])*len(cal['phases_px']),50)
        self.assertTrue(np.all(np.diff(cal['recovered_mean_sigma_px'])>0))
        self.assertLess(cal['worst_error_px'],.25)

    def test_tail_plateaus_are_not_a_transfer(self):
        step=38.+194.*(np.arange(-65,66)[None,:]>0)
        stripe=np.rint(gate.backend().GaussianBlur(step,(81,1),sigmaX=8)[:,37:94])
        stripe[:,15:21]+=3
        stripe[:,37:43]-=3
        # Three code values near the tails simulate a compressed plateau.
        x=np.arange(57)
        y=(stripe[0]-38)/194
        single=(np.interp(.9,y,x)-np.interp(.1,y,x))/gate.FACTORS[0]
        self.assertGreater(single-8,gate.LIMITS['subject_sigma_px'])
        self.assertLess(abs(gate.spread(234,stripe)[0]-8),gate.LIMITS['subject_sigma_px'])

    def test_equal_softness_is_intentional_only_at_the_handoff(self):
        p=ideal(self.b)
        np.testing.assert_allclose(p[150][1],4.475)
        gate.summarize(self.b,p)
        p[50][1][:]=4.475
        with self.assertRaisesRegex(ValueError,'focus_sigma_px F50:'):
            gate.summarize(self.b,p)

    def test_crossover_can_fail_even_when_both_subjects_pass(self):
        p=ideal(self.b)
        p[150][1][1]+=.13
        p[150][1][0]-=.13
        with self.assertRaisesRegex(ValueError,'cross_gap_px F150:'):
            gate.summarize(self.b,p)

    def test_equal_mean_does_not_excuse_an_exchange(self):
        p=ideal(self.b)
        before=p[50][1].mean()
        p[50][1][:]=p[50][1][::-1].copy()
        self.assertAlmostEqual(p[50][1].mean(),before)
        with self.assertRaisesRegex(ValueError,'focus_sigma_px F50:'):
            gate.summarize(self.b,p)

    def test_one_stripe_or_sustained_bias_blocks(self):
        p=ideal(self.b)
        p[79][1][1,0,2]+=.64
        gate.summarize(self.b,p)
        p[79][1][1,0,2]+=.02
        with self.assertRaisesRegex(ValueError,'focus_sigma_px F79:'):
            gate.summarize(self.b,p)
        p[79][1][1]=gate.target(79,self.b)[1]+.41
        with self.assertRaisesRegex(ValueError,'subject_sigma_px F79:'):
            gate.summarize(self.b,p)

    def test_subject_path_is_a_separate_requirement(self):
        p=ideal(self.b)
        p[88][0][1,1]+=1.26
        with self.assertRaisesRegex(ValueError,'path_px F88:'):
            gate.summarize(self.b,p)

    def test_missing_and_nonfinite_evidence(self):
        p=ideal(self.b)
        for missing in (p[:-1],p[:-1]+[None],p[:-1]+[(p[0][0],p[0][1][:1])]):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,missing)
        p[0][1][1,0,2]=np.nan
        with self.assertRaisesRegex(ValueError,'unknown:'):
            gate.summarize(self.b,p)
        for x in [np.ones((1,57))*40,np.linspace(230,37,57)[None,:],
                  np.linspace(35,235,57)[None,:]*np.nan]:
            with self.assertRaisesRegex(ValueError,'unknown: window edge'):
                gate.spread(3,x)

    def test_unknown_library(self):
        gate.backend.cache_clear()
        self.addCleanup(gate.backend.cache_clear)
        with patch.object(gate.metadata,'version',side_effect=gate.metadata.PackageNotFoundError):
            with self.assertRaisesRegex(ValueError,'unknown: install'):
                gate.backend()
        with patch.object(gate.metadata,'version',return_value='4.12'):
            with self.assertRaisesRegex(ValueError,'unknown: Crosslight requires'):
                gate.backend()

    def test_seek_in_both_directions(self):
        for name,c,h in [('jade',138,54),('coral',162,74)]:
            b=checked(dict(self.b,first=name,cross_at=c,half_pull=h))
            p=ideal(b)
            samples=gate.keyframes(b)
            self.assertEqual(samples,sorted(set(samples)))
            before=art.draw(c,b)
            for f in reversed(samples):
                p[f]=gate.measure(f,b,np.asarray(art.draw(f,b)))
            gate.summarize(b,p)
            self.assertEqual(before.tobytes(),art.draw(c,b).tobytes())

    def test_duplicate_lamp_and_one_missing_window_stripe(self):
        src=np.asarray(art.draw(150,self.b))
        for j,(x,y) in enumerate(gate.path(150).astype(int)):
            p=src.copy()
            p[820:900,x-40:x+40]=src[y+73:y+153,x-40:x+40]
            with self.assertRaisesRegex(ValueError,'unknown: '+gate.NAMES[j]+' lamp'):
                gate.measure(150,self.b,p)
            for direction in (-1,1):
                for offset in (-74,-54,-34):
                    p=src.copy()
                    mid=x+38*direction
                    p[y+offset:y+offset+18,mid-6:mid+6]=0
                    with self.assertRaisesRegex(ValueError,'unknown:'):
                        gate.measure(150,self.b,p)


class Proof(unittest.TestCase):
    def test_paired_receipts(self):
        root=ROOT/'evidence/crosslight'
        def read(n):
            return json.loads((root/(n+'.json')).read_text(encoding='utf8'))
        proof,paired,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('crosslight'))
        self.assertEqual(review['proof_sha256'],sha(root/'proof.json'))
        self.assertEqual(review['paired_sha256'],sha(root/'paired.json'))
        self.assertEqual(paired['comparison_sha256'],sha(root/'comparison.jpg'))
        self.assertEqual(paired['original']['media_sha256'],proof['media_sha256'])
        swap=paired['swap']
        self.assertEqual(swap['inset_laplacian_energy'],paired['original']['inset_laplacian_energy'])
        self.assertEqual(swap['misses']['focus_sigma_px'],list(range(48,53)))
        self.assertEqual(swap['misses']['path_px'],[])
        self.assertEqual(swap['affected_profiles'],60)
        self.assertEqual(swap['unchanged_lamp_centres'],600)
        self.assertLess(swap['worst_aggregate_change_px'],.01)
        for item in ('edge','lamp'):
            self.assertEqual(paired[item]['unknown_frames'],[150])
        cases=review['timing_corners']+[review['alternate_render']]
        self.assertEqual({(x['cross_at'],x['half_pull']) for x in cases},
                         {(138,54),(138,74),(162,54),(162,74)})
        for x in review['timing_corners']:
            for key,limit in gate.LIMITS.items():
                self.assertLessEqual(x['maxima'][key],limit)
        self.assertTrue(review['alternate_render']['rejected_under_original'].startswith('focus_sigma_px F0:'))
