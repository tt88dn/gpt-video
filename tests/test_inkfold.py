"""Keep the cloth correspondences separate from the moving print."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import inkfold as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes import inkfold as art


def perfect(b):
    return [[dict(trim=gate.expected(f,b,i,gate.TRIM),held=0.,
                  uv=gate.INK[i].astype(float)) for i in range(2)] for f in range(300)]


class Fold(unittest.TestCase):
    def setUp(self):
        self.b=load('inkfold')

    def test_brief_bounds(self):
        for key,v in [('travel_px',95),('travel_px',161),('travel_px',120.),
                      ('fold_degrees',35),('fold_degrees',47),('fold_degrees',True)]:
            with self.assertRaisesRegex(ValueError,key):
                checked(dict(self.b,**{key:v}))

    def test_widening_a_single_eye_is_enough(self):
        rows=perfect(self.b)
        rows[128][1]['uv'][0,0]+=2
        gate.summarize(self.b,rows)
        rows[128][1]['uv'][0,0]+=.001
        with self.assertRaisesRegex(ValueError,'ink_units F128:'):
            gate.summarize(self.b,rows)

    def test_average_cannot_approve_opposing_motion(self):
        f=149
        means=[]
        for j in (0,1):
            corners=gate.expected(f,self.b,j,gate.TRIM)
            points=gate.expected(f,self.b,j,gate.CHECK)
            H,hold=gate.lens(f,corners,points)
            self.assertLess(hold,.001)
            base=gate.expected(f,self.b,j,gate.INK[j])
            shifted=base+np.array([12*(2*j-1),0])
            means.append(shifted-base)
            self.assertGreater(abs(gate.project(f,shifted,H)-gate.INK[j])[:,0].min(),12)
        np.testing.assert_allclose(np.mean(means,axis=(0,1)),[0,0],atol=1e-10)

    def test_calibration_without_print_on_both_faces(self):
        for f in (0,60,148,150,152,260,299):
            for i in (0,1):
                points=gate.expected(f,self.b,i,gate.TRIM)
                witness=gate.expected(f,self.b,i,gate.CHECK)
                H,hold=gate.lens(f,points,witness)
                self.assertLess(hold,.001)
                ink=gate.expected(f,self.b,i,gate.INK[i])
                np.testing.assert_allclose(gate.project(f,ink,H),gate.INK[i],atol=.001)
                witness[1,0]+=5
                with self.assertRaisesRegex(ValueError,'unknown: held-out'):
                    gate.lens(f,points,witness)

    def test_contradictory_and_singular_correspondence(self):
        for corners in (np.zeros((4,2)),gate.TRIM[::-1],gate.TRIM[[0,2,1,3]],
                        gate.TRIM*np.array([.2,1.]),gate.TRIM*np.nan):
            with self.assertRaisesRegex(ValueError,'unknown: degenerate'):
                gate.lens(4,corners,gate.CHECK)
        with self.assertRaisesRegex(ValueError,'unknown: unstable'):
            gate.lens(4,gate.TRIM*np.array([.45,1.7]),gate.CHECK)
        with self.assertRaisesRegex(ValueError,'unknown: nonfinite'):
            gate.lens(4,gate.TRIM,gate.CHECK*np.nan)

    def test_motion_is_not_fitted_away(self):
        rows=perfect(self.b)
        rows[150][1]['trim']+=np.array([3.,0.])
        with self.assertRaisesRegex(ValueError,'path_px F150:'):
            gate.summarize(self.b,rows)

    def test_missing_and_nonfinite_observations(self):
        rows=perfect(self.b)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,rows[:-1])
        rows[75][1]['held']=2.11
        with self.assertRaisesRegex(ValueError,'unknown: invalid'):
            gate.summarize(self.b,rows)
        rows[75][1]['held']=0.
        rows[50][1]['uv'][0,1]=np.nan
        with self.assertRaisesRegex(ValueError,'unknown: invalid'):
            gate.summarize(self.b,rows)

    def test_missing_and_unreviewed_backend(self):
        gate.backend.cache_clear()
        self.addCleanup(gate.backend.cache_clear)
        with patch.object(gate.metadata,'version',side_effect=gate.metadata.PackageNotFoundError):
            with self.assertRaisesRegex(ValueError,'unknown: install'):
                gate.backend()
        with patch.object(gate.metadata,'version',return_value='0'):
            with self.assertRaisesRegex(ValueError,'unknown: Inkfold requires'):
                gate.backend()


class Pins(unittest.TestCase):
    def test_seek_and_edited_extremes(self):
        for travel,angle in ((96,36),(160,46)):
            b=checked(dict(load('inkfold'),travel_px=travel,fold_degrees=angle))
            p=perfect(b)
            last=art.draw(299,b)
            for f in (299,0,54,102,148,150,152,172,185,207,254):
                p[f]=gate.measure(f,b,np.asarray(art.draw(f,b)))
            gate.summarize(b,p)
            self.assertEqual(last.tobytes(),art.draw(299,b).tobytes())

    def test_hidden_and_duplicate_marks(self):
        b=load('inkfold')
        src=np.asarray(art.draw(150,b))
        for j in (0,1):
            marks=[('trim',gate.TRIM[2]),('stitch',gate.CHECK[0]),
                   ('eye',gate.INK[j,0]),('seal',gate.INK[j,1])]
            for name,mark in marks:
                x,y=np.rint(gate.expected(150,b,j,[mark])[0]).astype(int)
                rgb=src.copy()
                rgb[y-22:y+22,x-22:x+22]=0
                with self.assertRaisesRegex(ValueError,'unknown: '+name):
                    gate.measure(150,b,rgb)
                rgb=src.copy()
                rgb[300:344,348:392]=src[y-22:y+22,x-22:x+22]
                with self.assertRaisesRegex(ValueError,'unknown: '+name):
                    gate.measure(150,b,rgb)

    def test_partial_cover_is_not_just_a_smaller_eye(self):
        b=load('inkfold')
        rgb=np.asarray(art.draw(150,b)).copy()
        x,y=np.rint(gate.expected(150,b,0,gate.INK[0,:1])[0]).astype(int)
        rgb[y-16:y+16,x:x+20]=0
        with self.assertRaisesRegex(ValueError,'unknown: incomplete printed spot'):
            gate.measure(150,b,rgb)


class Evidence(unittest.TestCase):
    def test_paired_receipts(self):
        root=ROOT/'evidence/inkfold'
        def read(n):
            return json.loads((root/(n+'.json')).read_text(encoding='utf8'))
        proof,paired,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('inkfold'))
        self.assertEqual(review['proof_sha256'],sha(root/'proof.json'))
        self.assertEqual(review['paired_sha256'],sha(root/'paired.json'))
        self.assertEqual(paired['comparison_sha256'],sha(root/'comparison.jpg'))
        self.assertEqual(paired['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(paired['slip']['misses']['ink_units'],list(range(148,153)))
        self.assertEqual(paired['slip']['identical_border_crops'],300)
        self.assertLess(paired['slip']['max_screen_centroid_change_px'],.1)
        self.assertEqual(paired['slip']['bad_print_observations'],20)
        for name in ('eye','stitch','creep'):
            self.assertEqual(paired[name]['unknown_frames'],[150])
