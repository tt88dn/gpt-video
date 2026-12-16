"""The colour of one shadow identifies the other, blocked source."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import umbra as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes import umbra as art


def ideal(b):
    return [(gate.reference(f,b),np.zeros((2,2)),0,28000 if f==150 else 0)
            for f in range(b['frames'])]


class Umbra(unittest.TestCase):
    def setUp(self):
        self.b=load('umbra')

    def test_brief(self):
        for k,v in [('left','violet'),('nearest',83),('nearest',121),('nearest',100.),
                    ('travel',79),('travel',127),('travel',True)]:
            with self.assertRaisesRegex(ValueError,k):
                checked(dict(self.b,**{k:v}))

    def test_missing_or_mismatched_backend(self):
        self.addCleanup(gate.backend.cache_clear)
        for kwargs in [{'return_value':'4.13.0.91'},{'side_effect':ImportError}]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kwargs), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_neither_global_colour_nor_unchanged_union_proves_identity(self):
        src=np.asarray(art.draw(150,self.b))
        pos,matte=gate.anchors(150,src)
        target=gate.projections(pos,matte)
        seen=gate.read_screen(150,src)
        good,ok,area=gate.scores(target,seen)
        bad,again,count=gate.scores(target,seen[::-1])
        self.assertGreater(area,20000)
        self.assertEqual((ok,area),(again,count))
        self.assertTrue((good[:,0]<gate.LIMITS['shape_loss']).all())
        self.assertTrue((bad[:,0]>.65).all())

    def test_no_inferred_lamps_cutout_or_colours(self):
        src=np.asarray(art.draw(150,self.b))
        for x in (868,1052):
            q=src.copy()
            q[68:156,530:618]=src[68:156,x-44:x+44]
            with self.assertRaisesRegex(ValueError,'unknown: .*light'):
                gate.measure(150,self.b,q)
        q=src.copy()
        q[360:578,610:1310]=250
        with self.assertRaisesRegex(ValueError,'unknown: cutout'):
            gate.measure(150,self.b,q)
        q=src.copy()
        q[578:930]=126
        with self.assertRaisesRegex(ValueError,'unknown: shadow identities'):
            gate.measure(150,self.b,q)
        q=src.copy()
        q[714:762,923:980]=40
        with self.assertRaisesRegex(ValueError,'unknown: unrecognised shadow overlap'):
            gate.measure(150,self.b,q)

    def test_local_fault_passes_whole_shape_test_but_not_contour_test(self):
        q=np.asarray(art.draw(150,self.b)).copy()
        q[598:618,806:838]=(255,235,196)
        probes=ideal(self.b)
        probes[150]=gate.measure(150,self.b,q)
        errors=gate.diagnostics(self.b,probes)
        self.assertLess(errors['shape_loss'][150],gate.LIMITS['shape_loss'])
        with self.assertRaisesRegex(ValueError,'remote_pixels F150:'):
            gate.summarize(self.b,probes)

    def test_project_from_observation_not_schedule(self):
        q=np.asarray(art.draw(150,self.b)).copy()
        q[22:194,500:1420]=np.roll(q[22:194,500:1420],18,axis=1)
        probes=ideal(self.b)
        probes[150]=gate.measure(150,self.b,q)
        errors=gate.diagnostics(self.b,probes)
        self.assertGreater(errors['lamp_px'][150],17)
        self.assertGreater(errors['shape_loss'][150],.08)
        self.assertLess(errors['cutout_px'][150],.5)

    def test_both_layouts_allow_overlap_and_direction_change(self):
        for lo,travel,left in [(84,80,'jade'),(120,126,'rose')]:
            b=checked(dict(self.b,nearest=lo,travel=travel,left=left))
            probes=ideal(b)
            before=art.draw(150,b)
            for f in reversed(gate.keyframes(b)):
                probes[f]=gate.measure(f,b,np.asarray(art.draw(f,b)))
            gate.summarize(b,probes)
            self.assertEqual(before.tobytes(),art.draw(150,b).tobytes())

    def test_omissions_nonfinite_and_one_bad_sample(self):
        probes=ideal(self.b)
        for missing in (probes[:-1],probes[:-1]+[None],probes[:-1]+[(1.,2.)]):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,missing)
        probes[4][1][1,0]=np.nan
        with self.assertRaisesRegex(ValueError,'unknown:'):
            gate.summarize(self.b,probes)
        probes[4][1][1,0]=.036
        with self.assertRaisesRegex(ValueError,'shape_loss F4:'):
            gate.summarize(self.b,probes)
        probes[4][1][1,0]=0
        probes[4][0][2,1]+=.51
        with self.assertRaisesRegex(ValueError,'cutout_px F4:'):
            gate.summarize(self.b,probes)


class Evidence(unittest.TestCase):
    def test_all_controls_and_corner_renders(self):
        root=ROOT/'evidence/umbra'
        def read(n):
            return json.loads((root/(n+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('umbra'))
        self.assertEqual(review['proof_sha256'],sha(root/'proof.json'))
        self.assertEqual(review['paired_sha256'],sha(root/'paired.json'))
        self.assertEqual(pair['comparison_sha256'],sha(root/'comparison.jpg'))
        self.assertEqual(pair['original']['media_sha256'],proof['media_sha256'])
        swap=pair['swap']
        self.assertEqual(swap['misses']['shape_loss'],list(range(148,153)))
        self.assertEqual(swap['identical_luma_samples'],1920*1080*5)
        self.assertEqual(swap['union_xor_pixels'],0)
        self.assertEqual(swap['unchanged_anchors'],900)
        self.assertLess(swap['max_iou_affected'],.5)
        self.assertEqual(pair['tip']['misses']['shape_loss'],[])
        self.assertEqual(pair['tip']['misses']['remote_pixels'],[150])
        for name in ('lamp','cutout','neutral'):
            self.assertEqual(pair[name]['unknown_frames'],[150])
        corners=review['corners']
        self.assertEqual({(r['nearest'],r['travel']) for r in corners},
                         {(84,80),(84,126),(120,80),(120,126)})
        for row in corners:
            for key,limit in gate.LIMITS.items():
                self.assertLessEqual(row['measurements']['maxima'][key],limit)
        alt=next(r for r in corners if r['nearest']==84 and r['travel']==80)
        self.assertTrue(alt['rejected_under_original'].startswith('lamp_px F0:'))
        self.assertTrue(alt['negative_control']['rejected'])
