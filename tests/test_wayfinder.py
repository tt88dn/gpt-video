"""Identity, coverage and calibration of the three island stops."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import wayfinder as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes import wayfinder as art


def ideal(brief):
    probes=[]
    for f in range(brief['frames']):
        chart,ring=gate.reference(f)
        ports=ring+brief['power']*(chart+gate.PORTS-ring)
        probes.append(np.vstack([gate.JEWELS+chart,ring,ports]))
    return np.asarray(probes)


class Wayfinder(unittest.TestCase):
    def setUp(self):
        self.b=load('wayfinder')

    def test_declared_powers_only(self):
        for power in (True,None,0,1.6001,1.9999,'2.0',float('nan')):
            with self.assertRaisesRegex(ValueError,'power'):
                checked(dict(self.b,power=power))

    def test_dependency_unavailable_or_mismatched(self):
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in [{'return_value':'4.13.0.91'},{'side_effect':ImportError}]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_seeks_and_opposite_turns(self):
        for power in (1.6,2.0):
            b=checked(dict(self.b,power=power))
            probes=ideal(b)
            start=art.draw(75,b)
            for f in reversed(gate.keyframes(b)):
                probes[f]=gate.measure(f,b,np.asarray(art.draw(f,b)))
            self.assertEqual(start.tobytes(),art.draw(75,b).tobytes())
            self.assertEqual(gate.summarize(b,probes)['ports'],900)
            other=dict(b,power=2.0 if power==1.6 else 1.6)
            with self.assertRaisesRegex(ValueError,'power_error F0:'):
                gate.summarize(other,probes)

    def test_observed_geometry_not_animation_clock(self):
        a=np.asarray(art.draw(150,self.b))
        p=ideal(self.b)
        # Move only the four outside reference patches. The position check
        # must respond too, even though all three islands and the rim stay put.
        q=a.copy()
        for x,y in gate.JEWELS+[960,588]:
            q[y-25:y+25,x-30:x+30]=np.roll(a[y-25:y+25,x-30:x+30],5,axis=1)
        p[150]=gate.measure(150,self.b,q)
        error=gate.diagnostics(self.b,p)
        self.assertGreater(error['map_px'][150],4.9)
        self.assertGreater(error['position_px'][150],9)
        self.assertLess(error['rim_px'][150],.25)
        p[150]=gate.measure(150,self.b,a)
        p[150,4]+=[-6,8]
        error=gate.diagnostics(self.b,p)
        self.assertGreater(error['position_px'][150],9)
        self.assertGreater(error['rim_px'][150],9)
        self.assertLess(error['map_px'][150],.55)

    def test_wrong_centres_and_one_bad_triangle(self):
        p=ideal(self.b)
        p[47,5:]+=[.82,-.58]
        self.assertLess(gate.diagnostics(self.b,p)['power_error'].max(),1e-10)
        with self.assertRaisesRegex(ValueError,'position_px F47:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[51,6,0]+=3
        with self.assertRaisesRegex(ValueError,'power_error F51:'):
            gate.summarize(self.b,p)

    def test_unreadable_or_inconsistent_signals(self):
        src=np.asarray(art.draw(150,self.b))
        for x,y,msg in [(960,256,'rim'),(420,292,'map jewel'),(848,534,'star'),
                        (1050,508,'diamond'),(986,696,'cross')]:
            q=src.copy()
            q[y-26:y+26,x-26:x+26]=0
            with self.assertRaisesRegex(ValueError,'unknown: '+msg):
                gate.measure(150,self.b,q)
        q=src.copy()
        q[267:317,388:452]=np.roll(q[267:317,388:452],7,axis=1)
        with self.assertRaisesRegex(ValueError,'unknown: map references disagree'):
            gate.measure(150,self.b,q)
        q=src.copy()
        q[405:465,910:970]=src[504:564,818:878]
        with self.assertRaisesRegex(ValueError,'unknown: star'):
            gate.measure(150,self.b,q)

    def test_no_fallback_for_missing_probes(self):
        p=ideal(self.b)
        for corrupt in (p[:-1],p[:,:7],p.tolist()[:-1]+[None],np.full_like(p,np.nan)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,corrupt)


class Evidence(unittest.TestCase):
    def test_matched_interior_and_complementary_brief(self):
        root=ROOT/'evidence/wayfinder'
        def read(name):
            return json.loads((root/(name+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('wayfinder'))
        self.assertEqual(sha(root/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(root/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(root/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(root/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(proof['media_sha256'],pair['original']['media_sha256'])
        stale=pair['stale']
        self.assertEqual(stale['misses']['position_px'],list(range(148,153)))
        self.assertEqual(stale['misses']['power_error'],[])
        self.assertEqual(stale['source_crop_identical_rgb_pixels'],5*372*372)
        self.assertEqual(stale['unchanged_source_side_lengths'],15)
        self.assertEqual(stale['unchanged_exterior_references'],1500)
        self.assertEqual(stale['changed_pixels_outside_radius_295'],0)
        self.assertGreater(min(stale['position_error_px'].values()),50)
        for name in ['jewel','port','rim']:
            self.assertEqual(pair[name]['unknown_frames'],[150])
        alt=pair['alternate']
        self.assertEqual(alt['measurements']['power'],1.6)
        self.assertTrue(alt['rejected_under_original'].startswith('power_error F0:'))
        for measured in [alt['measurements'],proof['picture']['measurements']]:
            self.assertEqual(measured['triangle_sides'],900)
            self.assertEqual(measured['ports'],900)
            for k,limit in gate.LIMITS.items():
                self.assertLessEqual(measured['maxima'][k],limit)
