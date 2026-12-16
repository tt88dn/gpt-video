"""A smooth bend is neither a correct nor an incorrect pose without its brief."""
import json
from math import cos, radians, sin
import unittest

import numpy as np

from lab.cases.encore import measure, summarize
from lab.core import ROOT, bindings, checked, load, sha
from lab.posture.hold import inspect
from lab.posture.human import INDEX
from lab.posture.target import evaluate
from lab.scenes.encore import draw


class Direction(unittest.TestCase):
    phase = dict(first=1,last=3,angle_deg=179,tolerance_deg=2)

    def test_wrap_inclusive_endpoints_and_one_miss(self):
        phase = self.phase
        result = evaluate([None,179,-179,177,None],phase)
        self.assertEqual(result['status'],'MATCH')
        self.assertEqual(result['peak_error_deg'],2)
        self.assertEqual(result['observed'],3)
        for i in (1,2,3):
            a = [179]*5
            a[i] = -178.99
            self.assertEqual(evaluate(a,phase)['missed_frames'],[i])

    def test_unknown_does_not_hide_a_miss_or_approve_a_hold(self):
        for bad in [None,False,float('nan'),float('inf'),181]:
            x = evaluate([179,179,bad,-179],self.phase)
            self.assertEqual((x['status'],x['unknown_frames']),('UNKNOWN',[2]))
            x = evaluate([179,171,bad,-179],self.phase)
            self.assertEqual((x['status'],x['missed_frames'],x['unknown_frames']),('MISS',[1],[2]))
        self.assertIsNone(evaluate([None]*4,self.phase)['peak_error_deg'])

    def test_reject_invalid_phase(self):
        for edit in [dict(first=-1),dict(last=4),dict(first=True),dict(first=1.0),dict(last=0),
                     dict(angle_deg=False),dict(angle_deg=181),dict(tolerance_deg=float('nan')),
                     dict(tolerance_deg=180),dict(tolerance_deg=-1),dict(extra=0)]:
            with self.assertRaises(ValueError):
                evaluate([0]*4,dict(self.phase,**edit))

    def test_human_adapter_respects_the_same_clockwise_convention(self):
        # A synthetic full skeleton, not estimated landmarks from moving footage.
        ref = [(40,5),(27,30),(53,30),(20,57),(57,57),(21,82),(57,82),
               (30,90),(50,90),(30,137),(51,137),(30,178),(53,178),
               (28,184),(50,184),(19,184),(62,184)]
        rows = []
        for i in range(60):
            a = radians(min(i,30)/2)
            pts = {}
            for k,(x,y) in zip(sorted(INDEX),ref):
                rot = complex(cos(a),sin(a)) if k<23 else 1
                q = complex(x-40,y-90)*rot+100+110j
                pts[k] = (q.real,q.imag,.95)
            rows.append((i,round(1000*i/60),1,pts))
        upright = dict(first=30,last=59,angle_deg=0,tolerance_deg=3)
        lean = dict(upright,angle_deg=15)
        a,b = inspect(rows,upright),inspect(rows,lean)
        self.assertEqual(a['continuity']['status'],'NO_FLAGS')
        self.assertEqual(a['hold']['missed_frames'],list(range(30,60)))
        self.assertEqual(a['status'],'REVIEW')
        self.assertEqual(b['status'],'NO_FLAGS')
        self.assertEqual(b['hold']['status'],'MATCH')
        self.assertEqual(b['hold']['peak_error_deg'],0)

        rows[36][3][23] = (100,110,.59)
        rows[37] = (37,rows[37][1],2,rows[37][3])
        rows[38][3].pop(11)
        partial = inspect(rows,lean,[(40,41)])
        self.assertEqual(partial['hold']['unknown_frames'],[36,37,38,40,41])
        self.assertEqual(partial['status'],'INSUFFICIENT_EVIDENCE')
        with self.assertRaisesRegex(ValueError,'hidden'):
            inspect(rows,lean,[(41,40)])


class Encore(unittest.TestCase):
    def setUp(self):
        self.b = load('encore')

    def test_angle_edits_and_non_monotone_seek(self):
        self.assertIn('lab/posture/target.py',bindings('encore'))
        for angle in (-15,0,15):
            b = checked(dict(self.b,hold=dict(self.b['hold'],angle_deg=angle)))
            raw = draw(135,b)
            self.assertAlmostEqual(measure(135,b,np.asarray(raw))[0],angle,delta=.2)
            draw(50,b)
            self.assertEqual(draw(135,b).tobytes(),raw.tobytes())
        for edit in [dict(first=119),dict(last=150),dict(angle_deg=-16),dict(tolerance_deg=6)]:
            with self.assertRaises(ValueError):
                checked(dict(self.b,hold=dict(self.b['hold'],**edit)))

    def test_lost_or_duplicate_jewel(self):
        rgb = np.asarray(draw(135,self.b))
        for y,name in [(422,'brooch'),(640,'buckle')]:
            lost = rgb.copy()
            lost[y-25:y+25,930:990] = 0
            duplicate = rgb.copy()
            duplicate[y-20:y+20,1010:1050] = rgb[y-20:y+20,940:980]
            for bad in [lost,duplicate]:
                with self.assertRaisesRegex(ValueError,'unknown '+name):
                    measure(135,self.b,bad)

    def test_no_motion_shortcut(self):
        probes = [(0,-1j)]*240
        probes[120] = (15,complex(sin(radians(15)),-cos(radians(15))))
        with self.assertRaisesRegex(ValueError,'discontinuity'):
            summarize(self.b,probes)
        with self.assertRaisesRegex(ValueError,'incomplete'):
            summarize(self.b,probes[:130])

    def test_paired_evidence_is_bound_to_the_unchanged_file(self):
        folder = ROOT/'evidence/encore'
        def read(name):
            return json.loads((folder/(name+'.json')).read_text())
        review,proof,pair,smoke = map(read,['review','proof','paired','human-smoke'])
        for rel,h in review['other_evidence_sha256'].items():
            self.assertEqual(sha(folder/rel),h)
        for rel,h in {**pair['checks_sha256'],**smoke['inputs_sha256']}.items():
            self.assertEqual(sha(ROOT/rel),h)
        self.assertEqual(sha(folder/'comparison.jpg'),pair['comparison_sha256'])
        self.assertEqual(pair['original_sha256'],proof['media_sha256'])
        self.assertEqual(pair['rejection'],proof['negative_control']['reason'])
        self.assertEqual(pair['original'],proof['picture']['measurements'])
        self.assertEqual(pair['control_under_original']['missed_frames'],list(range(120,150)))
        accepted = pair['same_control_under_alternative']['hold']
        self.assertEqual((accepted['status'],accepted['observed']),('MATCH',30))
        self.assertEqual(pair['unchanged_rows_inclusive'],[640,1079])
        reports = smoke['cases']
        self.assertEqual(reports['intact']['video_sha256'],reports['different_target']['video_sha256'])
        self.assertEqual(reports['different_target']['hold']['missed_frames'],list(range(24)))
        self.assertEqual(reports['occlusion']['hold']['unknown_frames'],[9,10])
        self.assertEqual(reports['blank']['hold']['unknown_frames'],list(range(8,15)))
        self.assertEqual(reports['missing_model']['exit'],2)
