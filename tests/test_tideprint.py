"""The words of one phrase need a common, continuous exposure."""
import unittest

import numpy as np

from lab.cases.tideprint import measure, summarize, spans
from lab.core import checked, load
from lab.scenes.tideprint import draw


class TideprintTests(unittest.TestCase):
    def setUp(self):
        self.b = load('tideprint')

    def test_ambiguous_lettering_or_timing(self):
        for change in ({'title':['STAY','MILD']}, {'stagger':True},
                       {'upper_arrival':44,'lower_arrival':90,'dwell':124}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                checked(dict(self.b, **change))

    def test_open_hole_is_a_required_feature(self):
        rgb = np.array(draw(109, self.b))
        self.assertEqual(measure(109, self.b, rgb), (True,True))
        # The window inside the A was filled with face ink; all eight solid
        # letter bodies and the entire lower line have otherwise survived.
        rgb[702:756, 635:673] = (255,242,216)
        self.assertEqual(measure(109, self.b,rgb), (False,True))

    def test_longest_run_not_union_or_total(self):
        self.assertEqual(spans([]), [])
        self.assertEqual(spans([True,True,False,True]), [(0,2),(3,4)])
        # Both components clear their individual budgets. Two 80-frame
        # intersections cannot be joined across a single dark frame.
        flags = [(0 <= f < 160 or 161 <= f < 241, 80 <= f < 241) for f in range(360)]
        with self.assertRaisesRegex(ValueError, 'shared exposure too short: 80/90'):
            summarize(self.b, flags)

    def test_shared_schedule_is_not_a_substitute_for_pixels(self):
        # A completely dark word always fails, even at the planned peak.
        blank = np.zeros((1920,1080,3),dtype=np.uint8)
        self.assertEqual(measure(115,self.b,blank), (False,False))
        original = draw(83,self.b).tobytes()
        draw(326,self.b)
        self.assertEqual(original, draw(83,self.b).tobytes())

    def test_sunset_cannot_leak_below_the_sky(self):
        frame = np.asarray(draw(282,self.b))
        # Both words have left by this point; the gap between the moving
        # landscape and water should contain paper, not severed rays.
        self.assertTrue(np.all(frame[855:1040,410:800] == (17,26,60)))
