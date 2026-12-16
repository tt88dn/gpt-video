"""A perfect set of answers must not distract from an imperfect copy of the art."""
from copy import deepcopy
import json
import unittest

import numpy as np
from lab.cases.glasshouse import TRUTH, appearance, measure, registration, summarize
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.glasshouse import draw, stamp
from tools.glasshouse_pair import source_check


class Glasshouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('glasshouse')
        cls.open = measure(0,cls.b,np.asarray(draw(0,cls.b)))
        cls.f = cls.b['first_ring']+cls.b['spacing']*5
        cls.final = draw(cls.f,cls.b)
        cls.full = measure(cls.f,cls.b,np.asarray(cls.final))

    def test_timing_and_object_identity(self):
        for prop,value in [('first_ring',False),('first_ring',210.0),('spacing',35),('spacing',15)]:
            with self.subTest(value=value),self.assertRaises(ValueError):
                checked(dict(self.b,**{prop:value}))
        targets = deepcopy(self.b['targets'])
        for broken in [targets[:-1],targets[::-1],targets[:5]+targets[:1]]:
            with self.assertRaises(ValueError):
                checked(dict(self.b,targets=broken))
        targets[-1]['x'] += 1
        with self.assertRaisesRegex(ValueError,'Letter'):
            checked(dict(self.b,targets=targets))

    def test_exact_source_does_not_exempt_the_ring_interior(self):
        def pinhole(f,b):
            frame = draw(f,b)
            if f==1:
                _,x,y = TRUTH[0]
                frame.putpixel((x,y),(0,0,0))
            return frame
        with self.assertRaisesRegex(ValueError,'source drift at F1'):
            source_check(dict(self.b,frames=2,first_ring=1),pinhole)

    def test_unmarked_plate_and_independent_order(self):
        self.assertEqual(self.open[0],[None]*6)
        self.assertEqual([m[2] for m in self.full[0]],list(range(1,7)))
        self.assertEqual(appearance([self.open,self.full])['max_tile_mae'],0)
        at = self.b['first_ring']
        query = draw(at-1,self.b)
        draw(419,self.b)
        self.assertEqual(query.tobytes(),draw(at-1,self.b).tobytes())
        first = measure(at,self.b,np.asarray(draw(at,self.b)))
        self.assertEqual(first[0][0][2],1)
        self.assertEqual(first[0][1:],[None]*5)
        with self.assertRaisesRegex(ValueError,'wrong reveal time at F0: Kite'):
            registration(self.b,[first])
        with self.assertRaisesRegex(ValueError,'incomplete reveal'):
            summarize(self.b,[first])

    def test_swapped_cue_number_fails_even_when_centre_is_correct(self):
        wrong = self.final.copy()
        _,x,y = TRUTH[5]
        digit = stamp(2)
        wrong.paste(digit,(x-96,y-96),digit)
        sample = measure(self.f,self.b,np.asarray(wrong))
        self.assertEqual(sample[0][-1][2],2)
        with self.assertRaisesRegex(ValueError,'wrong answer number'):
            registration(dict(self.b,first_ring=-200),[sample])

    def test_colour_change_and_ring_shift_are_independent(self):
        wink = np.array(self.final)
        wink[491:530,775:812] = [244,164,72]
        sample = measure(self.f,self.b,wink)
        self.assertEqual(sample[0],self.full[0])
        with self.assertRaisesRegex(ValueError,'plate changed'):
            appearance([self.open,sample])
        bad = deepcopy(self.b)
        bad['targets'][5]['x'] -= 80
        miss = measure(self.f,self.b,np.asarray(draw(self.f,bad)))
        self.assertEqual(appearance([self.open,miss])['max_tile_mae'],0)
        with self.assertRaisesRegex(ValueError,'ring displacement.*0 targets'):
            registration(dict(self.b,first_ring=-200),[miss])

    def test_seventh_ring_and_erased_clue(self):
        extra = self.final.copy()
        extra.paste(stamp(1),(695,462),stamp(1))
        with self.assertRaisesRegex(ValueError,'unassigned answer ink'):
            appearance([self.open,measure(self.f,self.b,np.asarray(extra))])
        erased = np.array(draw(0,self.b))
        erased[896:950,755:835] = 255
        with self.assertRaisesRegex(ValueError,'swatch missing: Letter'):
            measure(0,self.b,erased)

    def test_review_binds_laboratory_pair(self):
        folder = ROOT/'evidence/glasshouse'
        proof, pair, review = [json.loads((folder/(k+'.json')).read_text())
                               for k in ('proof','paired','review')]
        self.assertIn('tools/glasshouse_pair.py',bindings('glasshouse'))
        self.assertEqual(review['paired_sha256'],sha(folder/'paired.json'))
        self.assertEqual(pair['original_sha256'],proof['media_sha256'])
        self.assertEqual(pair['wink']['rejected'],proof['negative_control']['reason'])
        self.assertEqual(pair['wink']['passed']['registration'],
                         proof['picture']['measurements']['registration'])
        self.assertIn('0 targets',pair['miss']['rejected'])
        self.assertLess(pair['miss']['passed']['artwork']['max_tile_mae'],10)
        self.assertEqual(pair['panel']['badge_checks'],6*420)
        self.assertEqual(pair['panel']['forward_intervals'],419)
        self.assertEqual(pair['source']['changed_pixels'],0)
        self.assertEqual(pair['source']['plate_rgb_sha256'],pair['shifted_source']['plate_rgb_sha256'])
        self.assertIn('wrong reveal time',pair['timing']['rejected'])
