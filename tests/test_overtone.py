"""A correct envelope cannot stand in for two signed measurements."""
import json
import unittest
from unittest.mock import patch
import numpy as np

from lab.cases import overtone as gate
from lab.core import ROOT,bindings,checked,load,sha
from lab.scenes.overtone import draw


def ideal(b):
    banks,wave=gate.references(b)
    return np.column_stack([banks,banks[:,0],wave])


class Overtone(unittest.TestCase):
    def setUp(self):
        self.b=load('overtone')

    def test_missing_dependency_and_bad_modes(self):
        for mode in [True,None,2.,'1',0,3,1.5,-1,100,[]]:
            with self.assertRaisesRegex(ValueError,'mode'):
                checked(dict(self.b,mode=mode))
        self.addCleanup(gate.backend.cache_clear)
        for kw in [dict(side_effect=ImportError),dict(return_value='4.12.0.88')]:
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',**kw), self.assertRaisesRegex(
                    ValueError,'unknown:'):
                gate.backend()

    def test_reverse_seek_at_both_modes_including_flats(self):
        for mode in [1,2]:
            b=checked(dict(self.b,mode=mode))
            p=ideal(b)
            last=draw(150,b).tobytes()
            for f in reversed(gate.keyframes(b)):
                p[f]=gate.measure(f,b,np.asarray(draw(f,b)))
            self.assertEqual(last,draw(150,b).tobytes())
            m=gate.summarize(b,p)
            self.assertEqual(m['calibrated_flat_frames'],list(range(0,300,40//mode)))
            self.assertEqual(m['display_samples_per_cycle'],80//mode)
            with self.assertRaisesRegex(ValueError,'centre_px F1:|unknown: sign F1'):
                gate.summarize(dict(b,mode=3-mode),p)

    def test_measurement_is_independent_of_phase_and_screen_position(self):
        rgb=np.asarray(draw(150,self.b))
        p=gate.measure(150,self.b,rgb)
        np.testing.assert_array_equal(gate.measure(0,dict(self.b,mode=1),rgb),p)
        q=gate.measure(150,self.b,np.roll(rgb,(-20,8),axis=(0,1)))
        np.testing.assert_allclose(q[:5]-p[:5],[8,-20,8,-20,8],atol=.01)
        np.testing.assert_array_equal(q[5:],p[5:])
        # An out-of-brief move still fails, independently of the shape.
        obs=ideal(self.b)
        obs[150]=q
        with self.assertRaisesRegex(ValueError,'bridges_px F150:'):
            gate.summarize(self.b,obs)

    def test_one_bad_frame_no_change_in_unsigned_profile(self):
        rgb=np.array(draw(150,self.b))
        base=gate.measure(150,self.b,rgb)
        rgb[380:700,962:1558]=rgb[380:700,962:1558][::-1].copy()
        obs=ideal(self.b)
        obs[150]=gate.measure(150,self.b,rgb)
        np.testing.assert_array_equal(np.abs(base),np.abs(obs[150]))
        np.testing.assert_array_equal(base[:607],obs[150,:607])
        np.testing.assert_array_equal(base[-2:],obs[150,-2:])
        with self.assertRaisesRegex(ValueError,'phase_mismatch F150:'):
            gate.summarize(self.b,obs)
        bad=gate.errors(self.b,obs)
        self.assertEqual(np.flatnonzero(bad['quarter_step_px']>1.6).tolist(),[150,151])

    def test_same_relation_wrong_global_phase_and_local_kink(self):
        for region in (slice(5,None),slice(5+97,5+101)):
            p=ideal(self.b)
            p[73,region]*=-1
            e=gate.errors(self.b,p)
            self.assertEqual(e['phase_mismatch'].max(),0)
            self.assertEqual(e['absolute_profile_px'].max(),0)
            with self.assertRaisesRegex(ValueError,'signed_profile_px F73:'):
                gate.summarize(self.b,p)

    def test_calibrated_crossings_are_not_free_passes(self):
        p=ideal(self.b)
        p[140,215]=1.2
        with self.assertRaisesRegex(ValueError,'flat_px F140:'):
            gate.summarize(self.b,p)
        # A true flat sample pasted at a peak has no resolvable direction.
        for i in (299,899):
            for v in [0,-3.5,3.5]:
                p=ideal(self.b)
                p[150,5+i:7+i]=v
                with self.assertRaisesRegex(ValueError,'unknown: sign F150'):
                    gate.summarize(self.b,p)

    def test_hidden_stones_interrupted_ridge_and_duplicate_evidence(self):
        for f in (0,150):
            rgb=np.array(draw(f,self.b))
            for x in (320,1600):
                for y in (486,594):
                    bad=rgb.copy()
                    bad[y-10:y+10,x-10:x+10]=0
                    with self.assertRaisesRegex(ValueError,'unknown: bridge'):
                        gate.measure(f,self.b,bad)
            for x in (360,524,660,959,960,1260,1559):
                bad=rgb.copy()
                bad[380:700,x]=0
                with self.assertRaisesRegex(ValueError,'unknown: strand'):
                    gate.measure(f,self.b,bad)
            bad=rgb.copy()
            bad[432:446,578:605]=[125,245,252]
            with self.assertRaisesRegex(ValueError,'unknown: strand'):
                gate.measure(f,self.b,bad)
            bad=rgb.copy()
            bad[490:522,368:400]=rgb[470:502,304:336]
            with self.assertRaisesRegex(ValueError,'unknown: bridge'):
                gate.measure(f,self.b,bad)

    def test_an_accurate_average_does_not_hide_a_bad_step(self):
        p=ideal(self.b)
        p[81:83,:5]+=[[.53,0,.53,0,.53],[-.53,0,-.53,0,-.53]]
        with self.assertRaisesRegex(ValueError,'bridge_step_px F82:'):
            gate.summarize(self.b,p)
        p=ideal(self.b)
        p[81:83,304:306]+=[[.9,.9],[-.9,-.9]]
        with self.assertRaisesRegex(ValueError,'quarter_step_px F82:'):
            gate.summarize(self.b,p)

    def test_malformed_study(self):
        p=ideal(self.b)
        for bad in [p[:-1],p[:,:-1],np.full_like(p,np.inf),np.full_like(p,np.nan),[p[0],None]]:
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,bad)


class Evidence(unittest.TestCase):
    def test_unsigned_and_signed_evidence_are_bound(self):
        folder=ROOT/'evidence/overtone'
        def read(name):
            return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
        proof,pair,review=map(read,['proof','paired','review'])
        self.assertEqual(bindings('overtone'),proof['inputs_sha256'])
        for name in ('proof','paired'):
            self.assertEqual(sha(folder/(name+'.json')),review[name+'_sha256'])
        self.assertEqual(sha(folder/'sheet.jpg'),proof['sheet_sha256'])
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(sha(folder/'alternate.jpg'),pair['alternate_sheet_sha256'])
        self.assertEqual(pair['original']['media_sha256'],proof['media_sha256'])
        self.assertEqual(pair['original']['status'],'pass')
        alt=pair['alternate']
        for m,mode in [(proof['picture']['measurements'],2),(alt['measurements'],1)]:
            self.assertEqual(m['mode'],mode)
            self.assertEqual(m['observed_bridges'],600)
            self.assertEqual(m['columns_per_frame'],1200)
            self.assertEqual(m['sign_pairs'],285 if mode==2 else 292)
            self.assertGreater(m['smallest_live_quarter_px'],m['sign_floor_px'])
            self.assertEqual(m['limits'],gate.LIMITS)
            for key,limit in gate.LIMITS.items():
                self.assertLessEqual(m['maxima'][key],limit)
        bad=pair['mirror']
        self.assertEqual(bad['status'],'reject')
        window=list(range(148,153))
        self.assertEqual(bad['changed_frames'],window)
        self.assertEqual(bad['exact_rgb_reflections'],5)
        self.assertEqual(bad['identical_absolute_readings'],360000)
        for key in ['bridge_pairs','left_halves','centres','end_pairs']:
            self.assertEqual(bad['identical_'+key],300)
        expected={key:[] for key in gate.LIMITS}
        expected.update(phase_mismatch=window,signed_profile_px=window,quarter_step_px=window+[153])
        self.assertEqual(bad['misses'],expected)
        self.assertEqual(bad['reason'],proof['negative_control']['reason'])
        for key in ('first_rgb_sha256','last_rgb_sha256'):
            self.assertEqual(bad[key],pair['original'][key])
        before=np.asarray(bad['left_centre_right_before_px'])
        after=np.asarray(bad['left_centre_right_after_px'])
        np.testing.assert_array_equal(before[:,:2],after[:,:2])
        np.testing.assert_array_equal(before[1:-1,2],-after[1:-1,2])
        for name in ('flat','centre','bridge'):
            self.assertEqual(pair[name]['status'],'unknown')
            self.assertEqual(pair[name]['unknown_frames'],[150])
            self.assertEqual(pair[name]['changed_frames'],[150])
        self.assertEqual(pair['flat']['source_frame'],0)
        self.assertTrue(alt['negative_control']['reason'].startswith('phase_mismatch F148:'))
        self.assertTrue(alt['rejected_under_original'].startswith('centre_px F1:'))
