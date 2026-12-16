"""A plausible final screenshot does not prove a valid sequence of events."""
import unittest

import numpy as np

from lab.core import checked, load
from lab.cases.shelfmark import keyframes, measure, summarize
from lab.scenes.shelfmark import draw


class ShelfmarkTests(unittest.TestCase):
    def setUp(self):
        self.b = load('shelfmark')

    @staticmethod
    def sequence():
        # Observations of a valid click. Outside the click span the cursor can
        # take any path that stays continuous; these tests hold it on target.
        return [dict(tip=1632+722j,down=120<=i<132,
                     mode='add' if i<132 else 'pending' if i<204 else 'saved',
                     box=(987,650,1745,796) if 120<=i<132 else (987,642,1745,788),
                     fill=round(8+492*(i-131)/72) if 132<=i<204 else 0,
                     count=int(i>=204)) for i in range(360)]

    def test_independent_seek_and_boundaries(self):
        rows = self.sequence()
        for i in (204,119,132,120,131,203,168):
            rows[i] = measure(i,self.b,np.asarray(draw(i,self.b)))
        self.assertEqual(measure(204,self.b,np.asarray(draw(204,self.b))),rows[204])
        result = summarize(self.b,rows)
        self.assertEqual((result['first_count_one_frame'],result['release_frame'],
                          result['pending_frames'],result['saved_frames']),(204,132,72,156))
        self.assertEqual(result['min_target_inset_px'],65)

    def test_click_requires_tip_on_measured_button_until_release(self):
        for i in (119,120,131,132):
            with self.subTest(frame=i):
                rows = self.sequence()
                rows[i]['tip'] = 1766+722j
                with self.assertRaisesRegex(ValueError,f'outside safe target at F{i}'):
                    summarize(self.b,rows)
        rows = self.sequence()
        rows[125]['box'] = (810,650,1568,796)
        with self.assertRaisesRegex(ValueError,'outside safe target at F125'):
            summarize(self.b,rows)
        with self.assertRaisesRegex(ValueError,'wrong landing'):
            summarize(dict(self.b,landing_x=1620),self.sequence())

    def test_visible_pointer_relocated_off_target(self):
        # Move the visible fill 128 px right, leaving the button intact.
        for i in (120,132):
            image = np.asarray(draw(i,self.b)).copy()
            original = measure(i,self.b,image)
            patch = image[700:824,1620:1708].copy()
            image[700:824,1620:1708] = image[700:824,1550:1551]
            r,g,b = patch.transpose(2,0,1)
            arrow = (r>210)&(b<90)&(g>193) if i==132 else (r>210)&(b>102)&(b<186)&(g<95)
            image[700:824,1748:1836][arrow] = patch[arrow]
            moved = measure(i,self.b,image)
            self.assertEqual(moved,dict(original,tip=original['tip']+128))
            rows = self.sequence()
            rows[i] = moved
            with self.assertRaisesRegex(ValueError,f'outside safe target at F{i}'):
                summarize(self.b,rows)

    def test_count_and_action_are_independent(self):
        good = np.asarray(draw(114,self.b))
        final = np.asarray(draw(359,self.b))
        swapped = good.copy()
        swapped[82:190,1660:1776] = final[82:190,1660:1776]
        before = measure(114,self.b,good)
        after = measure(114,self.b,swapped)
        self.assertEqual(before['count'],0)
        self.assertEqual(after,dict(before,count=1))
        rows = self.sequence()
        for i in range(108,120):
            rows[i] = after.copy()
        self.assertEqual((rows[0]['count'],rows[-1]['count']),(0,1))
        with self.assertRaisesRegex(ValueError,'pre-click shelf success: F108–119'):
            summarize(self.b,rows)
        rows[112]['count'] = 0
        with self.assertRaisesRegex(ValueError,'premature shelf count'):
            summarize(self.b,rows)

    def test_colours_without_glyphs_are_not_confirmation(self):
        final = np.asarray(draw(230,self.b))
        for box,why in [((1698,112,1740,158),'unreadable shelf count'),
                        ((1030,678,1110,754),'wrong saved icon')]:
            with self.subTest(why=why):
                x,y,r,b = box
                damaged = final.copy()
                damaged[y:b,x:r] = [8,119,104]
                with self.assertRaisesRegex(ValueError,why):
                    measure(230,self.b,damaged)

    def test_partial_press_and_pending_failures(self):
        for f,key,val,why in [(126,'down',False,'one complete press'),
                              (125,'box',(987,642,1745,788),'button travel'),
                              (180,'mode','saved','expected pending'),
                              (178,'fill',4,'wrong progress'),
                              (203,'count',1,'premature shelf'),
                              (204,'count',0,'missing or late')]:
            with self.subTest(frame=f):
                rows = self.sequence()
                rows[f][key] = val
                with self.assertRaisesRegex(ValueError,why):
                    summarize(self.b,rows)

    def test_retiming_and_bounds(self):
        for key,value in [('press',False),('hold',12.0),('pending',91),('landing_x',1579)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                checked(dict(self.b,**{key:value}))
        for down,hold,wait,x in [(84,8,48,1580),(132,18,90,1680)]:
            b = checked(dict(self.b,press=down,hold=hold,pending=wait,landing_x=x))
            end = down+hold+wait
            self.assertEqual(keyframes(b)[-3:-1],[end-1,end])
            for i in (down,down+hold,end-1,end):
                p = measure(i,b,np.asarray(draw(i,b)))
                self.assertEqual((p['down'],p['count']),(i==down,int(i==end)))
                self.assertLess(abs(p['tip']-complex(x,722)),3)
