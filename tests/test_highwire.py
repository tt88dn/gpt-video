"""Do not count the raised shoe or fail a legitimate flight."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import highwire as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes import highwire as scene


def clean(b):
    observations=[]
    for f in range(300):
        x,y,bx,shoes,_=scene.pose(f,b)
        soles=[]
        for sx,bottom in shoes:
            gap=round(918-bottom)
            soles.append(dict(x=sx,start=round(sx)-58,end=round(sx)+57,
                              bottom=917-gap,gap=gap,touch=not gap))
        observations.append(dict(nose=(x,y+162),clasp=(x,y+317),ball=(bx,y-70),
                                 soles=soles,rail=y+4))
    return observations


class Projection(unittest.TestCase):
    def setUp(self):
        self.b=load('highwire')

    def test_inputs_bounded_and_integral(self):
        for key,v in [('jump_px',95),('jump_px',121),('jump_px',96.),('jump_px',True),
                      ('ball_offset_px',211),('ball_offset_px',251),('ball_offset_px',212.)]:
            with self.assertRaisesRegex(ValueError,key):
                checked(dict(self.b,**{key:v}))

    def test_holds_flight_and_edited_limits(self):
        for jump,offset in [(96,212),(120,250),(120,212)]:
            b=checked(dict(self.b,jump_px=jump,ball_offset_px=offset))
            p=clean(b)
            result=gate.summarize(b,p)
            self.assertEqual(result['held_frames'],168)
            self.assertEqual(result['airborne_frames'],59)
            self.assertEqual((result['left_contacts'],result['right_contacts']),(121,120))
            self.assertIsNone(gate.project(150,p[150])[1])

    def test_raised_sole_cannot_widen_support(self):
        p=clean(self.b)
        for i in (0,83,216,299):
            q=p[i]
            x,y=q['ball']
            q['ball']=(2*q['nose'][0]-x,y)
            point,margin=gate.project(i,q)
            self.assertLess(margin,0)
            self.assertTrue(q['soles'][0]['start']<point<q['soles'][1]['end'])
        d,_=gate.diagnostics(self.b,p)
        self.assertEqual(np.where(d['outside_inset_px']>0)[0].tolist(),[0,83,216,299])
        for k,v in d.items():
            if k!='outside_inset_px':
                self.assertLessEqual(v.max(),gate.LIMITS[k])

    def test_inset_must_hold_on_each_frame(self):
        p=clean(self.b)
        # At F0 the left foot spans 730..845. Exact margin of twelve.
        p[0]['ball']=(756.5,p[0]['ball'][1])
        self.assertEqual(gate.project(0,p[0])[1],12)
        gate.summarize(self.b,p)
        p[0]['ball']=(757,p[0]['ball'][1])
        with self.assertRaisesRegex(ValueError,'outside_inset_px F0:'):
            gate.summarize(self.b,p)

    def test_flight_is_not_a_waiver_of_the_roll(self):
        p=clean(self.b)
        p[150]['ball']=(p[150]['ball'][0]+26,p[150]['ball'][1])
        with self.assertRaisesRegex(ValueError,'transfer_px F150:'):
            gate.summarize(self.b,p)

    def test_early_release_and_late_landing(self):
        for f,j in [(120,0),(180,1)]:
            p=clean(self.b)
            p[f]['soles'][j].update(touch=False,gap=12,bottom=905)
            with self.assertRaisesRegex(ValueError,f'contact_error F{f}:'):
                gate.summarize(self.b,p)

    def test_missing_conflicting_nonfinite(self):
        p=clean(self.b)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,p[:-1])
        p[37]['soles'][1].update(touch=True,gap=0,bottom=917)
        with self.assertRaisesRegex(ValueError,'unknown: ambiguous support F37'):
            gate.summarize(self.b,p)
        p[37]['soles'][1]['touch']=False
        with self.assertRaisesRegex(ValueError,'unknown: contradictory footprint F37'):
            gate.summarize(self.b,p)
        p=clean(self.b)
        p[10]['nose']=(np.nan,0)
        with self.assertRaisesRegex(ValueError,'unknown: invalid'):
            gate.summarize(self.b,p)
        for gap in (3,4,-4):
            with self.assertRaisesRegex(ValueError,'unknown: unresolved'):
                gate.classify(9,gap)

    def test_no_unreviewed_backend(self):
        gate.backend.cache_clear()
        self.addCleanup(gate.backend.cache_clear)
        with patch.object(gate.metadata,'version',return_value='4.0'):
            with self.assertRaisesRegex(ValueError,'unknown: Highwire requires'):
                gate.backend()


class Picture(unittest.TestCase):
    def test_ordered_landing_on_extreme_edit_and_seek(self):
        b=checked(dict(load('highwire'),jump_px=120,ball_offset_px=250))
        p=clean(b)
        start=scene.draw(299,b).tobytes()
        for i in (299,0,54,62,83,84,120,121,150,179,180,215,216):
            p[i]=gate.measure(i,b,np.asarray(scene.draw(i,b)))
        gate.summarize(b,p)
        self.assertEqual(start,scene.draw(299,b).tobytes())

    def test_occlusion_and_duplicate_jewel(self):
        b=load('highwire')
        src=np.asarray(scene.draw(0,b))
        for x,y,why in [(643,235,'rosette'),(788,896,'sole'),(884,468,'nose'),
                        (884,623,'buckle'),(988,923,'stage lip'),(1040,316,'balancing rail')]:
            rgb=src.copy()
            rgb[y-22:y+22,x-22:x+22]=0
            with self.assertRaisesRegex(ValueError,'unknown: '+why):
                gate.measure(0,b,rgb)
        rgb=src.copy()
        rgb[218:254,904:940]=src[218:254,626:662]
        with self.assertRaisesRegex(ValueError,'unknown: rosette'):
            gate.measure(0,b,rgb)

    def test_moving_spot_without_the_ball_is_not_evidence(self):
        b=load('highwire')
        rgb=np.asarray(scene.draw(0,b)).copy()
        rgb[201:276,686:707]=0
        with self.assertRaisesRegex(ValueError,'unknown: ball ring'):
            gate.measure(0,b,rgb)


class Evidence(unittest.TestCase):
    def test_matched_receipts(self):
        root=ROOT/'evidence/highwire'
        def read(n):
            return json.loads((root/(n+'.json')).read_text(encoding='utf8'))
        proof,paired,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('highwire'))
        self.assertEqual(review['proof_sha256'],sha(root/'proof.json'))
        self.assertEqual(review['paired_sha256'],sha(root/'paired.json'))
        self.assertEqual(paired['comparison_sha256'],sha(root/'comparison.jpg'))
        self.assertEqual(paired['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(paired['original']['flight_frames'],list(range(121,180)))
        self.assertEqual(paired['wrong']['misses']['outside_inset_px'],list(range(54,63)))
        self.assertEqual(paired['wrong']['identical_lower_crops'],300)
        self.assertEqual(paired['wrong']['misses']['contact_error'],[])
        self.assertEqual(paired['late']['misses']['contact_error'],[180])
        for name in ('nose','sole'):
            self.assertEqual(paired[name]['unknown_frames'],[237])
