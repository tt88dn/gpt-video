"""Regression cases where plausible clothing and correct endpoint poses are not enough."""
import json
import unittest

import numpy as np

from lab.cases.fireside import keyframes, measure, poses, summarize, support
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.fireside import draw


class Fireside(unittest.TestCase):
    def setUp(self):
        self.b = checked(dict(load('fireside'),take=124,let_go=176))

    def rows(self):
        # Minimal linear trajectories for testing the two contact windows.
        # No artist code, arm kinematics or decoder in these support fixtures.
        rows = []
        for f in range(300):
            x = float(np.interp(f,[0,124,176,299],[724,906,1014,1196]))
            hands = []
            for i,active in enumerate((f<=176,f>=124)):
                hx = x+(-70,70)[i]
                hands.append([None,None,(hx,672 if active else 712),
                              np.zeros(41) if active else None])
            rows.append(((x,660),hands))
        return rows

    def test_integer_edit_bounds_and_scrub(self):
        for k,v in [('take',112),('take',131),('let_go',169),('let_go',188),
                    ('let_go',176.0),('take',True)]:
            with self.subTest(k=k,v=v),self.assertRaisesRegex(ValueError,k):
                checked(dict(self.b,**{k:v}))
        for t,r in [(113,187),(130,170)]:
            b = checked(dict(self.b,take=t,let_go=r))
            frames = keyframes(b)
            self.assertEqual(frames,sorted(set(frames)))
            self.assertEqual(frames[2:5],[t,150,r])
        first = draw(150,self.b).tobytes()
        draw(25,self.b)
        self.assertEqual(draw(150,self.b).tobytes(),first)

    def test_visible_edges_at_both_handoffs(self):
        for f,expected in [(123,(True,False)),(124,(True,True)),
                           (176,(True,True)),(177,(False,True))]:
            _,hands = measure(f,self.b,np.asarray(draw(f,self.b)))
            self.assertEqual(tuple(abs(np.median(h[3]))<=2 for h in hands),expected)

    def test_cannot_infer_a_missing_grip_from_the_other_actor(self):
        rows = self.rows()
        self.assertEqual(support(self.b,rows)['supports_per_hand'],[177,176])
        rows[132][1][1][3] = None
        with self.assertRaisesRegex(ValueError,'unobserved receiver support at F132'):
            support(self.b,rows)
        with self.assertRaisesRegex(ValueError,'incomplete handoff'):
            summarize(self.b,rows[:-1])

    def test_contact_deadlines_are_not_just_endpoint_or_overlap_checks(self):
        for b,why in [(dict(self.b,take=125),'receiver contact at F124'),
                      (dict(self.b,let_go=175),'giver contact at F176')]:
            with self.assertRaisesRegex(ValueError,why):
                support(checked(b),self.rows())

    def test_one_bad_section_or_one_lateral_miss(self):
        rows = self.rows()
        rows[151][1][0][3][7] = 7
        with self.assertRaisesRegex(ValueError,'giver gap at F151'):
            support(self.b,rows)
        rows = self.rows()
        x,y = rows[211][1][1][2]
        rows[211][1][1][2] = (x+5,y)
        with self.assertRaisesRegex(ValueError,'receiver slip at F211'):
            support(self.b,rows)

    def test_missing_palm_patch_cup_or_tray_is_not_a_hold(self):
        image = np.asarray(draw(150,self.b))
        for x,y,why in [(890,699,'palm'),(1030,699,'palm'),(626,816,'sleeve patch'),
                        (960,545,'cup'),(960,660,'tray')]:
            bad = image.copy()
            bad[y-20:y+21,x-20:x+21] = 0
            with self.subTest(why=why),self.assertRaisesRegex(ValueError,why):
                measure(150,self.b,bad)

    def test_still_or_dislocated_arm_is_not_a_pose_pass(self):
        row = measure(150,self.b,np.asarray(draw(150,self.b)))
        with self.assertRaisesRegex(ValueError,'frozen'):
            poses([row]*300)
        shoulder,elbow,palm,gaps = row[1][0]
        row[1][0] = (shoulder,(elbow[0],elbow[1]+25),palm,gaps)
        with self.assertRaisesRegex(ValueError,'arm span'):
            poses([row]*300)

    def test_both_decoded_controls_preserve_pose_and_non_prop_pixels(self):
        folder = ROOT/'evidence/fireside'
        proof,pair,review = [json.loads((folder/(k+'.json')).read_text())
                             for k in ('proof','paired','review')]
        self.assertEqual(review['paired_sha256'],sha(folder/'paired.json'))
        self.assertIn('tools/fireside_pair.py',bindings('fireside'))
        self.assertEqual(pair['original_sha256'],proof['media_sha256'])
        self.assertEqual(pair['lift']['rejection'],proof['negative_control']['reason'])
        for key,reason,w,h in [('lift','gap',376,460),('slide','slip',356,500)]:
            r = pair[key]
            self.assertIn(reason+' at F146',r['rejection'])
            self.assertEqual(r['matching_arm_tracks'],600)
            self.assertEqual(r['passing_link_checks'],1200)
            self.assertEqual(r['affected_hand_frames'],16)
            self.assertEqual(r['unchanged_yuv_samples_outside_patch'],
                             (1920*1080*300-376*500*8)*3//2)
            self.assertEqual(r['translated_yuv_samples'],w*h*8*3//2)
        self.assertEqual(pair['lift']['measured_gap_range_px'],[40,40])
        self.assertEqual(pair['slide']['measured_gap_range_px'],[0,0])
