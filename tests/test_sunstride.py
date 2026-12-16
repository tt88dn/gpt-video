"""Don't confuse screen movement, shoe roll, or free flight with sliding."""
from math import radians, sin
import unittest

import numpy as np

from lab.core import load, checked
from lab.cases.sunstride import measure_contact as measure, summarize_contact as summarize
from lab.scenes.sunstride import draw


class SunstrideTests(unittest.TestCase):
    def setUp(self):
        self.b = load('sunstride')

    def sequence(self):
        # A noiseless independent observation sequence, including real
        # phase-specific roll values for the reference 40-degree brief.
        observations = []
        for f in range(360):
            phase = f%24
            pin = 959 + 246*f/359 - 16*phase
            if phase > 16:
                observations.append(dict(pin=pin,clearance=(5,18,37,28,17,8,2)[phase-17]))
                continue
            roll = ([0]*11+[2.0,7.3,14.75,23.4,32.2,40.0])[phase]
            observations.append(dict(pin=pin, surface=862, angle=roll,
                                     toe=pin+13*sin(radians(roll)),pivot=pin+862j))
        return observations

    def test_pivot_not_pad_and_independent_seek(self):
        rows = self.sequence()
        for f in [16,17,0,40,359,23]:
            rows[f] = measure(f,self.b,np.asarray(draw(f,self.b)))
        self.assertEqual(measure(16,self.b,np.asarray(draw(16,self.b))),rows[16])
        result = summarize(self.b,rows)
        self.assertGreater(result['max_uncorrected_toe_offset_px'],8)
        self.assertLess(result['max_support_slide_px'],1)
        self.assertEqual((result['support_frames'],result['rolling_frames'],
                          result['flight_shoes_checked']),(255,90,210))

    def test_ground_shift_and_shoe_shift_are_different_faults(self):
        a = np.asarray(draw(150,self.b))
        ground = a.copy()
        ground[871:920] = np.roll(ground[871:920],10,axis=1)
        with self.assertRaisesRegex(ValueError,'lane displaced at F150'):
            measure(150,self.b,ground)
        shoe = a.copy()
        shoe[796:862] = np.roll(shoe[796:862],10,axis=1)
        rows = self.sequence()
        rows[150] = measure(150,self.b,shoe)
        with self.assertRaisesRegex(ValueError,'shoe misregistered.*F150'):
            summarize(self.b,rows)

    def test_velocity_match_does_not_imply_alignment(self):
        rows = self.sequence()
        for row in rows[144:161]:
            row['pivot'] += 6
            row['toe'] += 6
        with self.assertRaisesRegex(ValueError,'shoe misregistered'):
            summarize(self.b,rows)

    def test_slide_and_recovery_only_in_mid_stance(self):
        rows = self.sequence()
        for f in range(146,155):
            rows[f]['pivot'] += 20-4*abs(f-150)
        with self.assertRaisesRegex(ValueError,'isolated stance slide.*20.00 px at F150'):
            summarize(self.b,rows)
        rows[148]['pivot'] -= 9
        with self.assertRaisesRegex(ValueError,'shoe misregistered'):
            summarize(self.b,rows)

    def test_clearance_roll_and_switch_are_observable(self):
        for f,key,value,why in [(47,'clearance',0,'airborne clearance'),
                                (64,'angle',35,'wrong shoe roll'),
                                (24,'pin',613,'lane speed')]:
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,why):
                rows = self.sequence()
                rows[f][key] = value
                summarize(self.b,rows)

    def test_brief_bounds_and_changed_lane(self):
        for k,v in [('step_px',True),('step_px',409),('roll_deg',33),
                    ('framing_px',220.0),('framing_px',300)]:
            with self.subTest(field=k,value=v),self.assertRaises(ValueError):
                checked(dict(self.b,**{k:v}))
        for step,roll,framing in [(360,34,180),(408,44,280)]:
            b = checked(dict(self.b,step_px=step,roll_deg=roll,framing_px=framing))
            im = np.asarray(draw(16,b))
            self.assertAlmostEqual(measure(16,b,im)['angle'],roll,delta=1)
            with self.assertRaisesRegex(ValueError,'lane displaced'):
                measure(16,dict(self.b,framing_px=framing),im)
