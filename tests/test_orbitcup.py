"""The key, dial centre, shape, displayed integer and ink have separate jobs."""
from copy import deepcopy
import unittest

import numpy as np

from lab.cases.orbitcup import measure, summarize
from lab.core import checked, load
from lab.scenes.orbitcup import draw


class OrbitCupTests(unittest.TestCase):
    def setUp(self):
        self.b = load('orbitcup')

    def test_reject_bad_inputs_and_unclear_passing_geometry(self):
        for delta in ({'dataset': 'real'}, {'reorder':[184, 266]},
                      {'update':[44.5, 180]}, {'update':[False, 180]},
                      {'points':{'sun':[65,79], 'moon':[45,96], 'ring':[20,51]}}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                checked(dict(self.b, **delta))

    def test_seeking_and_exact_pass(self):
        f = sum(self.b['reorder'])//2
        frame = np.asarray(draw(f,self.b))
        read = measure(f,self.b,frame)
        self.assertEqual([v[0] for v in read], [72,96,51])
        self.assertAlmostEqual(read[0][4],read[1][4],delta=1)
        self.assertAlmostEqual(read[1][3]-read[0][3],336,delta=1)
        draw(0,self.b)
        self.assertTrue(np.array_equal(frame,np.asarray(draw(f,self.b))))

    def test_wrong_axis_on_otherwise_correct_picture(self):
        # Erasing one segment on the 80 tick turns it into 90.
        frame = np.array(draw(0,self.b))
        frame[277:285,1314:1322] = (18,32,54)
        with self.assertRaisesRegex(ValueError,'axis 80 reads 90'):
            measure(0,self.b,frame)

    def test_wrong_number_in_correct_location(self):
        frame = np.array(draw(0,self.b))
        # Erase the lower left segment, making 68 read 69.
        frame[396:414,1286:1299] = (10,18,30)
        with self.assertRaisesRegex(ValueError,'sun digits disagree.*69'):
            measure(0,self.b,frame)

    def test_same_numbers_but_wrong_badge_or_legend(self):
        frame = np.array(draw(0,self.b))
        changed = frame.copy()
        changed[935:1010,86:162] = frame[935:1010,483:559]
        with self.assertRaisesRegex(ValueError,'sun legend mismatch'):
            measure(0,self.b,changed)
        frame[355:426,1133:1204] = frame[549:620,825:896]
        with self.assertRaisesRegex(ValueError,'sun emblem mismatch'):
            measure(0,self.b,frame)

    def test_value_edit_invalidates_old_endpoint(self):
        edited = deepcopy(self.b)
        edited['points']['ring'][1] = 56
        checked(edited)
        last = self.b['frames']-1
        with self.assertRaisesRegex(ValueError,'lost dial|drift'):
            measure(last,edited,np.asarray(draw(last,self.b)))
        read = measure(last,edited,np.asarray(draw(last,edited)))
        self.assertEqual(read[2][0],56)

    def test_one_wrong_colour_between_correct_bookends(self):
        good = measure(0,self.b,np.asarray(draw(0,self.b)))
        pass_frame = np.array(draw(239,self.b))
        # Reverse red and blue only in the dial neighbourhood of the leaders.
        pass_frame[420:555,1100:1750] = pass_frame[420:555,1100:1750,::-1]
        readings = [good]*self.b['frames']
        readings[239] = measure(239,self.b,pass_frame)
        self.assertEqual([v[1] for v in readings[239]],['moon','sun','ring'])
        with self.assertRaisesRegex(ValueError,'2 badge errors; frames=1.*intact=True'):
            summarize(self.b,readings)
