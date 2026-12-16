"""Disengagement, contact evidence and a new angular reference after a solo."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.core import ROOT,bindings,checked,load,sha
from lab.cases import sidekick as gate
from lab.scenes import sidekick as scene


def ideal(b):
    centres,angles=gate.targets(b)
    return [dict(centres=xy.tolist(),angles=[[a,a],[c,c]],
                 orbit=0.,edge=0.,gap=xy[1,0]-1211.5,touch=i<=72 or i>=228)
            for i,(xy,(a,c)) in enumerate(zip(centres,angles))]


class Lock(unittest.TestCase):
    def setUp(self):
        self.b=load('sidekick')

    def test_bounded_editor_inputs(self):
        for k,v in [('solo_deg',149),('solo_deg',211),('solo_deg',180.),('solo_deg',True),
                    ('travel_px',199),('travel_px',242),('travel_px',229),('travel_px',220.)]:
            with self.assertRaisesRegex(ValueError,k):
                checked(dict(self.b,**{k:v}))

    def test_intended_freedom_and_new_reference(self):
        for angle,travel in [(150,200),(180,240),(210,238)]:
            b=checked(dict(self.b,solo_deg=angle,travel_px=travel))
            probes=ideal(b)
            summary=gate.summarize(b,probes)
            self.assertEqual(summary['touch_frames'],145)
            self.assertEqual(summary['independent_frames'],155)
            self.assertEqual(summary['old_lock_false_alarms'],72)
            # Moon briefly rotates clockwise, as the driver still does.
            self.assertGreater(probes[151]['angles'][1][0],probes[150]['angles'][1][0])

    def test_reentry_starts_on_first_frame_not_the_second(self):
        p=ideal(self.b)
        p[228]['angles'][1][1]+=3
        with self.assertRaisesRegex(ValueError,'lock_deg F228:'):
            gate.summarize(self.b,p)

    def test_rim_slip_during_freedom_still_fails(self):
        p=ideal(self.b)
        p[150]['angles'][1][1]+=2
        self.assertEqual(gate.diagnostics(self.b,p)['lock_deg'][150],0)
        with self.assertRaisesRegex(ValueError,'registration_deg F150:'):
            gate.summarize(self.b,p)

    def test_open_state_cannot_be_waived_by_matching_angles(self):
        p=ideal(self.b)
        p[228].update(touch=False,gap=12)
        p[228]['centres'][1][0]+=12
        with self.assertRaisesRegex(ValueError,'state_error F228:'):
            gate.summarize(self.b,p)

    def test_no_force_fit_to_old_reference(self):
        p=ideal(self.b)
        for item in p[228:]:
            for i in (0,1):
                item['angles'][1][i]-=self.b['solo_deg']
        d=gate.diagnostics(self.b,p)
        self.assertEqual((d['lock_deg']>gate.LIMITS['lock_deg']).sum(),72)
        self.assertLess(d['registration_deg'].max(),1e-6)

    def test_missing_disputed_and_nonfinite(self):
        for gap,distance in [(4,4),(0,8),(10,0),(-15,-15),(15,28)]:
            with self.assertRaisesRegex(ValueError,'unknown: conflicting'):
                gate.contact(43,gap,distance)
        p=ideal(self.b)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,p[:-1])
        p[46]['touch']=False
        with self.assertRaisesRegex(ValueError,'unknown: contradictory'):
            gate.summarize(self.b,p)
        p[46]['touch']=True
        p[46]['gap']=np.nan
        with self.assertRaisesRegex(ValueError,'unknown: invalid gap'):
            gate.summarize(self.b,p)

    def test_wrong_backend_version_is_not_a_fallback(self):
        gate.backend.cache_clear()
        self.addCleanup(gate.backend.cache_clear)
        with patch.object(gate.metadata,'version',return_value='0.0'):
            with self.assertRaisesRegex(ValueError,'unknown: Sidekick requires'):
                gate.backend()


class Pixels(unittest.TestCase):
    def setUp(self):
        self.b=load('sidekick')

    def test_edit_and_seek(self):
        b=checked(dict(self.b,solo_deg=210,travel_px=200))
        p=ideal(b)
        start=scene.draw(299,b).tobytes()
        for f in (299,0,72,73,131,219,228,227,129,299):
            p[f]=gate.measure(f,b,np.asarray(scene.draw(f,b)))
        gate.summarize(b,p)
        self.assertEqual(start,scene.draw(299,b).tobytes())

    def test_missing_and_ambiguous_pixels(self):
        src=np.asarray(scene.draw(245,self.b))
        for y,x,reason in [(524,1212,'spindle'),(280,1212,'index'),(524,894,'incomplete')]:
            rgb=src.copy()
            rgb[y-30:y+30,x-30:x+30]=0
            with self.assertRaisesRegex(ValueError,'unknown: '+reason):
                gate.measure(245,self.b,rgb)
        rgb=src.copy()
        rgb[300:368,960:1028]=src[490:558,1178:1246]
        with self.assertRaisesRegex(ValueError,'unknown: spindle'):
            gate.measure(245,self.b,rgb)

    def test_first_contact_vs_first_open_read_from_pixels(self):
        for f,touch in [(72,True),(73,False),(227,False),(228,True)]:
            self.assertEqual(gate.measure(f,self.b,np.asarray(scene.draw(f,self.b)))['touch'],touch)


class Evidence(unittest.TestCase):
    def test_proof_and_decoded_controls_stay_paired(self):
        root=ROOT/'evidence/sidekick'
        def read(n):
            return json.loads((root/(n+'.json')).read_text(encoding='utf8'))
        proof,paired,review=map(read,['proof','paired','review'])
        self.assertEqual(proof['inputs_sha256'],bindings('sidekick'))
        self.assertEqual(review['proof_sha256'],sha(root/'proof.json'))
        self.assertEqual(review['paired_sha256'],sha(root/'paired.json'))
        self.assertEqual(paired['comparison_sha256'],sha(root/'comparison.jpg'))
        self.assertEqual(paired['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(paired['original']['old_phase_false_alarms'],72)
        self.assertEqual(paired['open']['misses']['state_error'],[228])
        self.assertEqual(paired['slip']['misses']['lock_deg'],list(range(245,251)))
        self.assertEqual(paired['slip']['misses']['label_deg'],[])
        self.assertEqual(paired['slip']['identical_moon_labels_in_window'],6)
        self.assertEqual(paired['slip']['identical_sun_crops'],300)
        self.assertEqual(paired['open']['misses']['lock_deg'],[])
        for k in ('edge','hub'):
            self.assertEqual(paired[k]['unknown_frames'],[245])
