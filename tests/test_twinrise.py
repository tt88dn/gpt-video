"""A valid midpoint is not enough: read signed stereo offsets in both pictures."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import twinrise as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.twinrise import draw
from tools.twinrise_pair import exchanged


class Twinrise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('twinrise')
        cls.far = checked(dict(cls.b,star='far'))
        cls.art = np.asarray(draw(150,cls.b))
        cls.folder = ROOT/'evidence/twinrise'
        cls.proof,cls.pair,cls.review = [
            json.loads((cls.folder/(file+'.json')).read_text())
            for file in ('proof','paired','review')]
        cls.p = np.array([gate.measure(f,cls.b,np.asarray(draw(f,cls.b))) for f in range(300)])

    def test_brief_and_backend(self):
        for value in (None,True,{},[],'Far','auto',-24):
            with self.assertRaisesRegex(ValueError,'star must be'):
                checked(dict(self.b,star=value))
        self.addCleanup(gate.backend.cache_clear)
        for kw in (dict(side_effect=ImportError),dict(return_value='4.12.0.88')):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kw), self.assertRaisesRegex(ValueError,'unknown:'):
                gate.backend()

    def test_decoded_trace_and_seek(self):
        np.testing.assert_array_equal(np.asarray(draw(150,self.b)),self.art)
        self.assertEqual(self.p[:,:12].tolist(),self.pair['trace']['rows'])
        self.assertEqual(self.p[150,:12].tolist(),[-16,4,16,-4,492,280,468,280,472,694,488,694])
        m = gate.summarize(self.b,self.p)
        self.assertEqual(m['tracks']['star']['wrong_raw_sign_frames'],300)
        self.assertEqual(m['tracks']['star']['disparity_px'],24)
        self.assertEqual(m['tracks']['ring']['disparity_px'],-16)

    def test_shift_each_panel_independently(self):
        # Translation must be inferred from the actual picture, not constants.
        art = self.art.copy()
        art[:,:960] = np.roll(art[:,:960],(3,8),axis=(0,1))
        art[:,960:] = np.roll(art[:,960:],(-2,-6),axis=(0,1))
        p = self.p.copy()
        p[150] = gate.measure(150,self.b,art)
        self.assertEqual(p[150,:4].tolist(),[-8,7,10,-6])
        np.testing.assert_array_equal(p[150,4:],self.p[150,4:])
        self.assertEqual(gate.summarize(self.b,p)['tracks']['star']['wrong_raw_sign_frames'],299)

    def test_registered_crop_swap_is_the_entire_opposite_artwork(self):
        # No cloud, panel edge or second moving balloon is exchanged with the star.
        for f in [148,149,150,151,152,185]:
            a = np.asarray(draw(f,self.b))
            b = np.asarray(draw(f,self.far))
            self.assertTrue(exchanged({f:a},{f:b},[f])['exact_rgb_crop_exchange'])
            row = gate.measure(f,self.b,b)
            self.assertEqual(row[4:8],(*self.p[f,6:8],*self.p[f,4:6]))
            np.testing.assert_array_equal(row[8:12],self.p[f,8:12])
            p = self.p.copy()
            p[f] = row
            with self.assertRaisesRegex(ValueError,f'star_disparity F{f}: -24 px'):
                gate.summarize(self.b,p)

    def test_missing_duplicated_and_partial_marks(self):
        for x,y,r,reason in [(33,54,11,'screen screw count'),(476,284,29,'missing emblem'),
                             (376,284,6,'stud count'),(476,448,6,'stud count'),
                             (1481,690,7,'unrecognized emblem')]:
            art = self.art.copy()
            art[y-r:y+r+1,x-r:x+r+1] = 0
            with self.assertRaisesRegex(ValueError,'unknown: '+reason):
                gate.measure(150,self.b,art)
        art = self.art.copy()
        art[254:314,446:506] = art[668:728,426:486]
        with self.assertRaisesRegex(ValueError,'unknown: duplicate emblem'):
            gate.measure(150,self.b,art)

    def test_ambiguous_geometry_never_borrowed_from_the_other_eye(self):
        for x,y,reason in [(33,54,'registration'),(376,284,'stud geometry'),(476,448,'stud geometry')]:
            art = self.art.copy()
            art[y-12:y+12,x-12:x+12] = np.roll(art[y-12:y+12,x-12:x+12],2,axis=1)
            with self.assertRaisesRegex(ValueError,'unknown: .*'+reason):
                gate.measure(150,self.b,art)
        for screws in ([(49,50)]*4,[(75,50),(937,50),(75,1030),(937,1030)]):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.register(150,screws)

    def test_appearance_not_selected_by_order_or_y(self):
        # Exchange the medallions but leave all four studs on each body in place.
        art = self.art.copy()
        star = np.s_[254:314,446:506]
        ring = np.s_[668:728,426:486]
        art[star],art[ring] = self.art[ring],self.art[star]
        row = gate.measure(150,self.b,art)
        self.assertEqual(row[4:6],(472,694))
        self.assertEqual(row[8:10],(492,280))
        p = self.p.copy()
        p[150] = row
        with self.assertRaisesRegex(ValueError,'star_vertical F150:'):
            gate.summarize(self.b,p)

    def test_one_pixel_and_one_frame_are_not_averaged_out(self):
        for indices,change,reason in [
                ([5],[1],'star_vertical'),([4,6],[1,1],'star_midpoint_x'),
                ([5,7],[1,1],'star_midpoint_y'),([4,6],[1,-1],'star_disparity'),
                ([8,10],[1,-1],'ring_disparity'),([9],[-1],'ring_vertical')]:
            p = self.p.copy()
            p[222,indices] += change
            with self.assertRaisesRegex(ValueError,reason+' F222:'):
                gate.summarize(self.b,p)

    def test_missing_or_corrupt_observations(self):
        for raster in (self.art[1:],self.art[:,:,0],self.art.astype(float),None):
            with self.assertRaisesRegex(ValueError,'unknown: RGB'):
                gate.measure(150,self.b,raster)
        for p in (self.p[:-1],self.p[:,:13],[self.p[0],'missing'],np.full(self.p.shape,np.nan)):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,p)
        for i,v in ((0,25),(1,-13),(4,0),(6,511.5),(12,-1),(13,66)):
            p = self.p.astype(float)
            p[123,i] = v
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,p)

    def test_decoded_controls_and_briefs(self):
        for name,fs in [('swap',list(range(148,153))),('blink',[185])]:
            item = self.pair[name]
            self.assertEqual(item['status'],'reject')
            self.assertTrue(item['exact_rgb_crop_exchange'])
            for key in ('changed_frames','wrong_sign_frames','reversed_frames'):
                self.assertEqual(item[key],fs)
            for key in ('same_registered_midpoint_frames','same_vertical_alignment_frames',
                        'same_absolute_disparity_frames','same_stud_spans_frames',
                        'same_ring_positions_frames','unchanged_rgb_outside_windows_frames'):
                self.assertEqual(item[key],300)
            self.assertEqual(item['star_xy_l_r'],self.p[fs][:,[6,7,4,5]].tolist())
        self.assertEqual(self.pair['swap']['reason'],self.proof['negative_control']['reason'])
        for name in ('cover','duplicate','screw'):
            item = self.pair[name]
            self.assertEqual(item['status'],'unknown')
            self.assertEqual(item['unknown_frames'],[150])
            self.assertEqual(item['changed_frames'],[150])
            self.assertNotIn('wrong_sign_frames',item)
        alt = self.pair['alternate']
        self.assertEqual(alt['status'],'pass')
        self.assertEqual(alt['measurements']['tracks']['star']['disparity_px'],-24)
        self.assertEqual(alt['rejected_under_original'],'star_disparity F0: -24 px')
        self.assertEqual(alt['negative_control']['reason'],'star_disparity F148: 24 px')

    def test_bindings(self):
        self.assertEqual(self.proof['inputs_sha256'],bindings('twinrise'))
        for name in ('proof','paired'):
            self.assertEqual(self.review[name+'_sha256'],sha(self.folder/(name+'.json')))
        self.assertEqual(self.proof['sheet_sha256'],sha(self.folder/'sheet.jpg'))
        self.assertEqual(self.proof['media_sha256'],self.pair['original']['media_sha256'])
        self.assertEqual(self.pair['comparison_sha256'],sha(self.folder/'comparison.jpg'))
        self.assertEqual(self.pair['alternate_sheet_sha256'],sha(self.folder/'alternate.jpg'))
