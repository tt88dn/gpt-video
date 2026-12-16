"""Regression checks for the difference between a seamless pose and a seamless move."""
import json
import unittest

import numpy as np

from lab.cases.moonchime import measure, permute, steps, summarize, target
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.moonchime import draw
from tools.moonchime_pair import exact


class MoonchimeTests(unittest.TestCase):
    def setUp(self):
        self.crossing = checked(dict(load('moonchime'),join='crossing'))
        self.turn = checked(dict(self.crossing,join='turn'))
        self.arc = target(self.crossing)

    def test_half_open_clock(self):
        course = summarize(self.crossing,self.arc)
        self.assertEqual(course['cyclic_velocity_checks'],300)
        self.assertEqual(course['seam_steps'],11)
        self.assertAlmostEqual(self.arc[0,1],896)
        np.testing.assert_allclose(self.arc[150:],self.arc[:150],atol=1e-8)
        self.assertGreater(course['incoming_3frame_dx_px'],71)
        self.assertGreater(course['outgoing_3frame_dx_px'],71)
        self.assertGreater(steps(self.arc)[-1,0],23)
        np.testing.assert_allclose(steps(self.arc).sum(axis=0),0,atol=1e-8)

    def test_direction_depends_on_what_was_directed(self):
        turn = target(self.turn)
        good = summarize(self.turn,turn)
        self.assertGreater(good['incoming_3frame_dx_px'],2)
        self.assertLess(good['outgoing_3frame_dx_px'],-2)
        np.testing.assert_allclose(turn[-1],turn[1],atol=1e-8)
        for b,track in ((self.turn,self.arc),(self.crossing,turn)):
            with self.assertRaisesRegex(ValueError,'seam velocity'):
                summarize(b,track)

    def test_endpoint_images_and_wrap_velocity_can_all_match(self):
        wrong = self.arc.copy()
        wrong[[1,298]] = self.arc[[298,1]]
        np.testing.assert_equal(wrong[[0,-1]],self.arc[[0,-1]])
        np.testing.assert_equal(steps(wrong)[-1],steps(self.arc)[-1])
        with self.assertRaisesRegex(ValueError,'seam velocity F298->F299'):
            summarize(self.crossing,wrong)

    def test_sign_and_both_axes_matter(self):
        for axis in (0,1):
            wrong = self.arc.copy()
            wrong[298,axis] = 2*wrong[299,axis]-wrong[298,axis]
            self.assertAlmostEqual(np.linalg.norm(steps(wrong)[298]),np.linalg.norm(steps(self.arc)[298]))
            with self.assertRaisesRegex(ValueError,'seam velocity F298->F299'):
                summarize(self.crossing,wrong)

    def test_repeated_endpoint_mid_swing_and_static_drift(self):
        for index,reason in ((299,'seam velocity F299->F0'),(68,'swing velocity')):
            wrong = self.arc.copy()
            wrong[index] = wrong[(index+1)%len(wrong)]
            with self.assertRaisesRegex(ValueError,reason):
                summarize(self.crossing,wrong)
        with self.assertRaisesRegex(ValueError,'ruby misplaced'):
            summarize(self.crossing,self.arc+[0,5])

    def test_subthreshold_positions_can_still_make_a_velocity_glitch(self):
        wrong = self.arc.copy()
        wrong[298,0] -= .76
        wrong[299,0] += .76
        self.assertLess(np.max(np.abs(wrong-self.arc)),1)
        with self.assertRaisesRegex(ValueError,'seam velocity F298->F299'):
            summarize(self.crossing,wrong)

    def test_missing_samples_invalid_order_and_ambiguous_intent(self):
        with self.assertRaisesRegex(ValueError,'declare'):
            checked(dict(self.crossing,join='auto'))
        for bad in [self.arc[:-1],self.arc[:,0],np.full((300,2),np.nan)]:
            with self.assertRaisesRegex(ValueError,'incomplete ruby track'):
                summarize(self.crossing,bad)
        for order in ([0],[0]*299+[-1],[True]*300,[300]*300):
            with self.assertRaisesRegex(ValueError,'lower-plate order'):
                permute(self.crossing,order)

    def test_seek_and_missing_or_duplicate_stone(self):
        initial = np.array(draw(0,self.crossing))
        right = np.array(draw(0,self.turn))
        self.assertGreater(measure(0,self.turn,right)[0],1465)
        np.testing.assert_equal(draw(0,self.crossing),initial)
        for v in (0,1):
            rgb = initial.copy()
            if v:
                rgb[825:965,590:730] = initial[825:965,890:1030]
            else:
                rgb[825:965,890:1030] = 0
            with self.assertRaisesRegex(ValueError,'ruby absent'):
                measure(0,self.crossing,rgb)

    def test_wrong_region_cannot_be_passed_off_as_the_control(self):
        start = [(b'A',b'a'),(b'B',b'b'),(b'C',b'c')]
        with self.assertRaisesRegex(ValueError,'upper planet'):
            exact(start,start[::-1],[2,1,0])
        with self.assertRaisesRegex(ValueError,'lower plate'):
            exact(start,start,[2,1,0])

    def test_review_binds_both_cycles_to_the_real_movie(self):
        folder = ROOT/'evidence/moonchime'
        proof,pair,review = [json.loads((folder/(n+'.json')).read_text())
                             for n in ('proof','paired','review')]
        self.assertIn('tools/moonchime_pair.py',bindings('moonchime'))
        self.assertEqual(review['paired_sha256'],sha(folder/'paired.json'))
        self.assertEqual(pair['crossing']['media_sha256'],proof['media_sha256'])
        self.assertEqual(pair['turn']['media_sha256'],review['edit_control']['media_sha256'])
        self.assertEqual(pair['crossing']['measurements'],proof['picture']['measurements'])
        self.assertEqual(pair['swapped']['rejection'],proof['negative_control']['reason'])
        self.assertEqual(pair['swapped']['changed_frames'],[1,298])
        self.assertTrue(pair['swapped']['first_and_last_identical_to_original'])
        self.assertEqual(pair['repeated']['changed_frames'],[299])
        self.assertEqual(pair['repeated']['seam_xy_px_per_frame'][1],[0,0])
        self.assertEqual(pair['crossing']['seam_xy_px_per_frame'][1],
                         pair['swapped']['seam_xy_px_per_frame'][1])
        for key in ('crossing','turn','swapped','repeated'):
            self.assertEqual(pair[key]['decoded_frames'],600)
            self.assertEqual(pair[key]['matched_repeat_frames'],300)
            self.assertEqual(pair[key]['adjacent_whole_frame_matches'],0)
        for key in ('swapped','repeated'):
            self.assertEqual(pair[key]['upper_regions_sha256_matched'],300)
            self.assertEqual(pair[key]['lower_regions_sha256_matched'],300)

    def test_independent_dial_gate_is_bound_to_its_script_and_the_same_file(self):
        folder = ROOT/'evidence/moonchime'
        proof,planet,review = [json.loads((folder/(n+'.json')).read_text())
                               for n in ('proof','planet','review')]
        self.assertEqual(planet['proof_sha256'],sha(folder/'proof.json'))
        self.assertEqual(planet['inspector_sha256'],sha(ROOT/'tools/moonchime_planet.py'))
        self.assertEqual(review['planet_sha256'],sha(folder/'planet.json'))
        self.assertEqual(planet['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(planet['original']['status'],'pass')
        self.assertEqual(planet['original']['visible_frames'],300)
        self.assertEqual(planet['swap']['status'],'fail')
        self.assertEqual(planet['swap']['failed_frames'],[1,4])
        self.assertEqual(planet['covered']['status'],'unknown')
        self.assertEqual(planet['covered']['unknown_frames'],[75])

    def test_dial_screen_requires_a_unique_visible_planet(self):
        from tools.moonchime_planet import locate
        face = draw(0,self.crossing).crop((780,42,1140,402))
        np.testing.assert_allclose(locate(face),(960,71),atol=1)
        other = face.copy()
        other.paste(face.crop((158,7,202,51)),(158,276))
        self.assertIsNone(locate(other))
        face.paste((0,0,0),(158,7,202,51))
        self.assertIsNone(locate(face))
