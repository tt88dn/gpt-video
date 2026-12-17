"""Compare the literal initial with the applied UI state, not the selected button alone."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import silkmark as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.silkmark import draw, paint
from tools.silkmark_pair import EDITS, FAULTS

ROOT_CASE=ROOT/'evidence/silkmark'


def visible(b,f):
    req = 'B' if 24<=f<175 else 'A'
    mark = 'B' if b['apply_b']<=f<b['apply_a'] else 'A'
    face = 'outside' if f<59 else 'edge' if f<70 else 'inside'
    bits = {'A':'10110010','B':'01100101'}
    expected = (mark,bits[mark]) if f>=70 else (None,None)
    projected = (None,)*3 if face=='edge' else (.3,.6,86000.)
    return gate.Reading(req,mark,req==mark,face,*expected,*projected)


def trace(b):
    return [visible(b,f) for f in range(300)]


def read(key):
    return json.loads((ROOT_CASE/(key+'.json')).read_text())


class Silkmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('silkmark')
        cls.slow=checked(dict(cls.b,apply_b=104,apply_a=210))
        cls.rgb=np.asarray(draw(98,cls.b))

    def test_shot_contract(self):
        for key,value in [('marks',['B','A']),('view','reverse'),('pending','guess'),
                          ('select_b',True),('undo',174),('apply_a',210.0),
                          ('apply_b',20),('another_control',0)]:
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{key:value}))
        for key in ('apply_a','apply_b','marks','view'):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                checked({k:v for k,v in self.b.items() if k!=key})

    def test_no_fallback_if_library_unavailable(self):
        try:
            for error in (None,gate.metadata.PackageNotFoundError()):
                gate.backend.cache_clear()
                with patch.object(gate.metadata,'version',return_value='4.12',side_effect=error):
                    with self.assertRaisesRegex(ValueError,'unknown:'):
                        gate.measure(98,self.b,self.rgb)
        finally:
            gate.backend.cache_clear()

    def test_modes_and_nonmonotonic_seek(self):
        for b in (self.b,self.slow):
            for f in (298,0,175,23,24,44,45,58,59,64,69,70,103,104,199,200,209,210,98):
                raster=np.asarray(draw(f,b))
                p=gate.measure(f,b,raster)
                self.assertEqual(p[:6],visible(b,f)[:6])
        self.assertTrue(np.array_equal(self.rgb,np.asarray(draw(98,self.b))))

    def test_pending_is_not_a_new_application(self):
        for b in (self.b,self.slow):
            m=gate.summarize(b,trace(b))
            self.assertEqual(m['graded_inserts'],230)
            self.assertEqual(m['visible_pending'],25 if b==self.b else 69)
        with self.assertRaisesRegex(ValueError,'applied mismatch F45'):
            gate.summarize(self.b,trace(self.slow))
        with self.assertRaisesRegex(ValueError,'applied mismatch F45'):
            gate.summarize(self.slow,trace(self.b))

    def test_paired_early_and_late_return(self):
        for f,target in [(175,'A'),(199,'A'),(200,'B'),(201,'B'),(299,'B')]:
            rows=trace(self.b)
            rows[f]=gate.measure(f,self.b,np.asarray(paint(f,self.b,stamp=target,thread=target)))
            faults=gate.assess(self.b,rows)
            self.assertEqual(faults['monogram'],[f])
            self.assertEqual(faults['braid'],[f])
            with self.assertRaisesRegex(ValueError,'monogram mismatch'):
                gate.summarize(self.b,rows)

    def test_channel_isolation(self):
        for art,key in [({'stamp':'A'},'monogram'),({'thread':'A'},'braid'),
                        ({'ready':False},'readiness'),({'selection':'A','ready':True},'selection'),
                        ({'applied':'A','stamp':'A','thread':'A','ready':True},'applied')]:
            rows=trace(self.b)
            rows[98]=gate.measure(98,self.b,np.asarray(paint(98,self.b,**art)))
            self.assertEqual({k:v for k,v in gate.assess(self.b,rows).items() if v},{key:[98]})

    def test_equal_occupancy_not_same_initial(self):
        a,b=gate.LETTERS
        self.assertEqual(sum(v.bit_count() for v in a),20)
        self.assertEqual(sum(v.bit_count() for v in b),20)
        self.assertEqual(sum((x^y).bit_count() for x,y in zip(a,b)),4)
        a,b=gate.BRAID
        self.assertEqual(a.count('1'),b.count('1'))
        self.assertEqual(sum(x!=y for x,y in zip(a,b)),6)

    def test_fail_closed_hardware(self):
        pts=gate.reference(98)
        for row in range(6):
            x,y=pts[row].round().astype(int)
            bad=self.rgb.copy()
            bad[y-18:y+18,x-18:x+18]=0
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(98,self.b,bad)
        bad=self.rgb.copy()
        bad[128:1400,258:822]=np.roll(bad[128:1400,258:822],3,axis=1)
        with self.assertRaisesRegex(ValueError,'unknown: wrong path'):
            gate.measure(98,self.b,bad)

    def test_four_points_do_not_establish_flatness(self):
        a=gate.reference(98)
        self.assertLess(gate.register(a,98)[1],.001)
        for index in (4,5):
            bent=a.copy()
            bent[index,0]+=4
            with self.assertRaisesRegex(ValueError,'unknown: holdout'):
                gate.register(bent,98)
        for p in (a[[1,0,2,3,4,5]],a*[.20,1],np.zeros_like(a),a[:-1],a*np.nan):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.register(p,98)

    def test_ui_and_letter_evidence_must_be_present(self):
        for x,y in ((202,1694),(429,1694),(702,1694),(859,1662),(496,804),(519,949)):
            bad=self.rgb.copy()
            bad[y-32:y+32,x-32:x+32]=0
            with self.subTest(x=x),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(98,self.b,bad)
        for bad in (self.rgb[:1900],self.rgb[:,:,1],self.rgb.astype(np.int16)):
            with self.assertRaisesRegex(ValueError,'unknown: raster'):
                gate.measure(98,self.b,bad)

    def test_hidden_insert_cannot_clear(self):
        for f in (70,98,176,299):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(f,self.b,np.asarray(draw(65,self.b)))
            rows=trace(self.b)
            rows[f]=rows[64]
            with self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,rows)
        with self.assertRaisesRegex(ValueError,'unknown:'):
            gate.measure(64,self.b,self.rgb)

    def test_corrupt_observations(self):
        rows=trace(self.b)
        p=rows[98]
        for bad in (None,p._replace(ready=1),p._replace(braid='11110000'),p._replace(holdout=2.3),
                    p._replace(pin_px=float('nan')),p._replace(area_px2=42000),p._replace(letter=None)):
            rows[98]=bad
            with self.assertRaisesRegex(ValueError,'unknown: invalid observation F98'):
                gate.summarize(self.b,rows)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,rows[:-1])

    def test_receipts_and_stale_replay(self):
        data,proof,review=map(read,('paired','proof','review'))
        self.assertEqual(bindings('silkmark'),proof['inputs_sha256'])
        for name in ('paired','proof'):
            self.assertEqual(sha(ROOT_CASE/(name+'.json')),review[name+'_sha256'])
        self.assertEqual(sha(ROOT_CASE/'comparison.jpg'),data['comparison_sha256'])
        self.assertEqual(sha(ROOT_CASE/'alternate.jpg'),data['alternate_sheet_sha256'])
        rows=list(map(lambda v:gate.Reading(*v),data['original']['observations']))
        self.assertEqual(gate.summarize(self.b,rows),proof['picture']['measurements'])
        self.assertEqual(proof['media_sha256'],data['original']['sha256'])
        alt=[gate.Reading(*r) for r in data['alternate']['observations']]
        self.assertEqual(gate.summarize(self.slow,alt),data['alternate']['measurements'])
        self.assertEqual(gate.assess(self.b,alt),data['alternate']['against_original'])
        stale=data['stale']
        self.assertEqual(stale['changed_frames'],list(range(96,101)))
        self.assertEqual(stale['reason'],proof['negative_control']['reason'])
        for f,row in zip(stale['changed_frames'],stale['observations'],strict=True):
            self.assertEqual(rows[f][:4],tuple(row[:4]))
            self.assertEqual(rows[f][6:],tuple(row[6:]))
            rows[f]=gate.Reading(*row)
        self.assertEqual(gate.assess(self.b,rows),stale['faults'])
        with self.assertRaisesRegex(ValueError,'monogram mismatch F96'):
            gate.summarize(self.b,rows)
        for name in ('original','alternate','stale'):
            rec=data[name]
            self.assertEqual((rec['exact_pts'],rec['rgb_unique']),(300,300))
            self.assertEqual(rec['luma']['agreement'],9890)
            self.assertEqual(rec['luma']['ink_cells_each_frame'],[20,4])
        self.assertNotEqual(stale['transfer']['status'],'pass')

    def test_replay_local_damage(self):
        data=read('paired')
        local=data['local']
        self.assertEqual(local['replaced_frames'],list(EDITS))
        self.assertEqual(local['reel']['exact_pts'],300)
        for f,key in EDITS.items():
            r=local['independent_replays'][key]
            self.assertEqual(r['frame'],f)
            if key not in FAULTS:
                self.assertEqual(r['status'],'unknown')
                self.assertIsNone(r['observation'])
                self.assertEqual(r['reason'],local['reel']['missing'][str(f)])
                continue
            rows=[gate.Reading(*v) for v in data['original']['observations']]
            rows[f]=gate.Reading(*r['observation'])
            self.assertEqual({k:v for k,v in gate.assess(self.b,rows).items() if v},r['faults'])
            self.assertEqual(r['faults'],{k:[f] for k in FAULTS[key]})
            with self.assertRaises(ValueError) as exc:
                gate.summarize(self.b,rows)
            self.assertEqual(str(exc.exception),r['reason'])
