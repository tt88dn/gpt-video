"""One drawing and one human detector screen have disjoint evidence requirements."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

from lab.cases.sunstride import measure, measure_contact
from lab.core import checked, load, bindings
from lab.posture.drawn import LIMITS, landmarks, residuals, expected
from lab.posture.guide import audit_rig, guide
from lab.posture.human import INDEX, inspect, ensure_model
from lab.scenes.sunstride import draw, pose


class Runner(unittest.TestCase):
    def setUp(self):
        self.b = load('sunstride')

    def test_guide_is_bound_and_controls_both_sides(self):
        self.assertIn('lab/posture/jog.json',bindings('sunstride'))
        for step,roll in [(360,44),(384,40),(408,34)]:
            b = checked(dict(self.b,step_px=step,roll_deg=roll))
            for f in range(48):
                a,t,e,d = guide(f)
                self.assertEqual(guide(f+24),[a,-t,-e,-d])
                q = pose(f,b,0)
                audit_rig(f,b,0,q)
                for k,v in pose(f+24,b,0)['near'].items():
                    # A fixed 8 px depth offset separates the two sleeves.
                    offset = 8 if k in ('shoulder','elbow','wrist') else 0
                    self.assertAlmostEqual(q['far'][k],v+offset)

    def test_each_region_and_hidden_rig(self):
        for limb,part in [(None,'head'),(None,'hip'),(None,'chest'),('near','shoulder'),
                          ('near','elbow'),('far','wrist'),('far','knee'),('near','ankle')]:
            with self.subTest(limb=limb,part=part):
                q = pose(7,self.b,0)
                (q[limb] if limb else q)[part] += 24+14j
                with self.assertRaisesRegex(ValueError,'rig:'):
                    audit_rig(7,self.b,0,q)

    def test_offsets_with_untouched_contact(self):
        f = 150
        rgb = np.asarray(draw(f,self.b))
        c,pts = measure(f,self.b,rgb)
        moved = rgb.copy()
        moved[145:565] = np.roll(moved[145:565],28,axis=1)
        self.assertEqual(c,measure_contact(f,self.b,moved))
        _,bad = measure(f,self.b,moved)
        self.assertGreater(residuals(f,self.b,bad)['pelvis_px'],25)
        for k in sorted(pts):
            with self.subTest(part=k):
                faulty = dict(pts)
                faulty[k] += 29+17j
                d = residuals(f,self.b,faulty)
                self.assertTrue(any(v >= LIMITS[s] for s,v in d.items()))

    def test_pose_cannot_be_inferred_from_the_brief(self):
        for f in [0,6,9,23,34,40,47,48,150,359]:
            img = np.asarray(draw(f,self.b))
            _,m = measure(f,self.b,img)
            r = residuals(f,self.b,m)
            self.assertTrue(all(v < LIMITS[k] for k,v in r.items()),str(r))
            self.assertEqual('far_elbow' in m,expected(f,'far_elbow'))
            self.assertEqual('far_knee' in m,expected(f,'far_knee'))
        damaged = img.copy()
        damaged[180:280] = 0
        with self.assertRaisesRegex(ValueError,'posture unobservable: ear'):
            landmarks(f,self.b,damaged)
        duplicate = img.copy()
        x = round(m['ear'].real+902+self.b['framing_px']/2)
        y = round(m['ear'].imag)
        duplicate[y-5:y+6,x-99:x-88] = [149,255,187]
        with self.assertRaisesRegex(ValueError,'posture unobservable: ear'):
            landmarks(f,self.b,duplicate)

    def test_lean_and_tracking_are_separate(self):
        ref = None
        for framing in (180,280):
            b = checked(dict(self.b,framing_px=framing))
            _,m = measure(16,b,np.asarray(draw(16,b)))
            if ref:
                self.assertLess(max(abs(m[k]-ref[k]) for k in m),1.6)
            ref = m
            self.assertGreater(residuals(16,dict(b,lean_px=36),m)['torso_px'],4.5)
        for bad in [True,24.0,22,40]:
            with self.assertRaisesRegex(ValueError,'integer|supported'):
                checked(dict(self.b,lean_px=bad))


class Human(unittest.TestCase):
    def rows(self):
        sample = [(40,5),(27,30),(53,30),(20,57),(57,57),(21,82),(57,82),
                  (30,90),(50,90),(30,137),(51,137),(30,178),(53,178),
                  (28,184),(50,184),(19,184),(62,184)]
        return [(i,round(i*1000/60),1,{k:(x+5*i,y,.95) for k,(x,y) in zip(INDEX,sample)})
                for i in range(30)]

    def test_confidence_and_simultaneous_coverage(self):
        rows = self.rows()
        self.assertEqual(inspect(rows)['status'],'NO_FLAGS')
        for f,i in [(3,13),(4,13),(17,15),(18,15)]:
            rows[f][3][i] = (1,2,.59)
        z = inspect(rows)
        # Each individual anchor is present >90%, but its 3-point angle isn't.
        self.assertEqual(z['visible_frames']['left_elbow'],28)
        self.assertEqual(z['visible_frames']['left_wrist'],28)
        self.assertEqual(z['measured_frames']['left_elbow'],26)
        self.assertEqual(z['status'],'INSUFFICIENT_EVIDENCE')

    def test_occlusion_ambiguity_and_missing_evidence(self):
        rows = self.rows()
        for i in range(8,15):
            rows[i] = (i,rows[i][1],0,{})
        z = inspect(rows)
        self.assertEqual(z['status'],'INSUFFICIENT_EVIDENCE')
        self.assertEqual(z['flagged_ranges'],{'no_pose':[[8,14]]})
        self.assertEqual(z['contiguous_torso_triplets'],19)
        rows = self.rows()
        rows[6] = (6,100,2,{})
        z = inspect(rows)
        self.assertEqual(z['status'],'REVIEW')
        self.assertEqual(z['flagged_ranges'],{'ambiguous':[[6,6]]})
        rows = self.rows()
        rows[6][3][15] = (113,14,.99)
        z = inspect(rows)
        self.assertIn('angle_step:left_elbow',z['flagged_ranges'])
        self.assertIn('midpoint_jump:left_wrist',z['flagged_ranges'])

    def test_missing_model_wrong_hash_and_bad_timing(self):
        with self.assertRaisesRegex(ValueError,'local'):
            ensure_model(None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'unexpected.task'
            path.write_bytes(b'not a model')
            with self.assertRaisesRegex(ValueError,'SHA-256'):
                ensure_model(path)
        rows = self.rows()
        with self.assertRaisesRegex(ValueError,'contiguous'):
            inspect(rows[:2]+rows[3:])
        self.assertEqual(inspect(rows[:2])['status'],'INSUFFICIENT_EVIDENCE')


class PostureReceipts(unittest.TestCase):
    def test_paired_decode_and_optional_adapter_are_traceable(self):
        import json
        from lab.core import ROOT, sha
        folder = ROOT/'evidence/sunstride'
        def get(stem):
            return json.loads((folder/(stem+'.json')).read_text())
        for rel,digest in get('review')['other_evidence_sha256'].items():
            self.assertEqual(sha(folder/rel),digest,rel)
        for rel,digest in get('human-screen')['inputs_sha256'].items():
            self.assertEqual(sha(ROOT/rel),digest,rel)
        d = get('posture')
        self.assertEqual(sha(ROOT/'lab/posture/compare.py'),d['comparison_sha256'])
        self.assertEqual(d['revision_sha256'],get('proof')['media_sha256'])
        self.assertEqual(d['difference_frames'],list(range(146,155)))
        self.assertEqual(d['unchanged_rows_inclusive'],[580,1079])
        for row in d['interval']:
            self.assertEqual(row['revision']['toe_error_px'],row['injected_shear']['toe_error_px'])
        for key in ('prior_sunstride','revised_sunstride'):
            self.assertEqual(get('human-screen')['cases'][key]['status'],'INSUFFICIENT_EVIDENCE')
