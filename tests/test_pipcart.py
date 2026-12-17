"""The final shot and the foley cannot substitute for a continuous wheel history."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import pipcart as g
from lab.core import ROOT, checked, load, sha
from lab.scenes.pipcart import draw
from lab.sound.pipcart import check_audio, synth
from tools.pipcart_pair import EDITS, NEG


def expected(f,mode):
    # Independent interval construction rather than a forward event ledger.
    rack=144<=f<=191
    visible=not (rack and mode in ('remove','insert'))
    return g.Reading(f,'1001',visible and f>=48,
        visible and f>=96 and not (mode=='remove' and 192<=f<224),
        mode if rack else 'none',.3,.4)


class Pipcart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('pipcart')
        cls.rows=[expected(f,'inspect') for f in range(288)]
        cls.rgb=np.asarray(draw(114,cls.b))
        cls.pcm=synth(cls.b)

    def test_contract(self):
        for k,v in [('chassis','0110'),('cuts',[0,48,96,143,192,224]),
                    ('cuts',[0,48.,96,144,192,224]),('fourth_shot','undocumented'),
                    ('scope','both wheels'),('hide',True)]:
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{k:v}))
        for key in ('cuts','scope','fourth_shot','chassis'):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                checked({k:v for k,v in self.b.items() if k!=key})

    def test_dependency(self):
        try:
            for e in (None,g.metadata.PackageNotFoundError()):
                g.backend.cache_clear()
                with patch.object(g.metadata,'version',return_value='4.6',side_effect=e):
                    with self.assertRaisesRegex(ValueError,'unknown:'):
                        g.measure(114,self.b,self.rgb)
        finally:
            g.backend.cache_clear()

    def test_all_ledgers(self):
        for mode in g.MODES:
            b=checked(dict(self.b,fourth_shot=mode))
            rows=[expected(f,mode) for f in range(288)]
            rec=g.summarize(b,rows)
            self.assertEqual(rec['wheel_frames'],240 if mode=='inspect' else 192)
            self.assertEqual(rec['button_frames'],dict(inspect=192,insert=144,remove=112)[mode])
            self.assertEqual(rec['tray_frames'],48)
            screen,role,ledger=list(g.ledger(b))[175]
            self.assertEqual(role,mode)
            self.assertEqual(screen,(mode=='inspect',)*2)
            self.assertEqual(ledger,(mode!='remove',)*2)

    def test_parts_view_cannot_excuse_removal(self):
        rows=[expected(f,'remove') for f in range(288)]
        with self.assertRaisesRegex(ValueError,'unknown: shot role F144'):
            g.assess(dict(self.b,fourth_shot='insert'),rows)
        rows[144:192]=[expected(f,'insert') for f in range(144,192)]
        faults=g.assess(dict(self.b,fourth_shot='insert'),rows)
        self.assertEqual(faults['button'],list(range(192,224)))

    def test_late_button_missing_only_at_return(self):
        rows=self.rows.copy()
        rows[192]=rows[192]._replace(capped=False)
        with self.assertRaisesRegex(ValueError,'button mismatch F192'):
            g.summarize(self.b,rows)

    def test_dependency_even_with_the_right_button(self):
        rows=self.rows.copy()
        rows[114]=rows[114]._replace(seated=False)
        self.assertEqual(g.assess(self.b,rows),dict(wheel=[114],prerequisite=[114],button=[]))

    def test_missing_and_wrong_ids_are_not_known_regressions(self):
        for p in (None,self.rows[2],self.rows[114]._replace(mark='0001'),
                  self.rows[114]._replace(tray='remove'),self.rows[114]._replace(frame=114.0),
                  self.rows[114]._replace(registration=1.5),self.rows[114]._replace(holdout=1.6),
                  self.rows[114]._replace(capped=1),self.rows[114]._replace(seated=None),
                  self.rows[114]._replace(registration=float('nan'))):
            rows=self.rows.copy()
            rows[114]=p
            with self.assertRaisesRegex(ValueError,'unknown:'):
                g.summarize(self.b,rows)
        with self.assertRaisesRegex(ValueError,'unknown:'):
            g.assess(self.b,self.rows[:-1])

    def test_every_single_dropout(self):
        for f in range(288):
            for key in ('seated','capped'):
                rows=self.rows.copy()
                p=rows[f]
                rows[f]=p._replace(**{key:not getattr(p,key)})
                errors=g.assess(self.b,rows)
                self.assertEqual(errors['wheel' if key=='seated' else 'button'],[f])
                self.assertEqual(errors['prerequisite'],[f] if rows[f].capped and not rows[f].seated else [])

    def test_seek_and_cuts(self):
        for mode in g.MODES:
            b=checked(dict(self.b,fourth_shot=mode))
            for f in (287,224,223,191,192,144,143,96,95,47,48,0):
                q=g.measure(f,b,np.asarray(draw(f,b)))
                self.assertEqual(q[:5],expected(f,mode)[:5])
        self.assertTrue(np.array_equal(self.rgb,np.asarray(draw(114,self.b))))

    def test_physical_crops(self):
        for x,y in [*g.PINS,(-397,-118),(0,0),(0,121),(82,0)]:
            u,v=np.rint([974+2*x,614+2*y]).astype(int)
            raw=self.rgb.copy()
            raw[v-27:v+27,u-27:u+27]=0
            with self.subTest(u=u,v=v),self.assertRaisesRegex(ValueError,'unknown:'):
                g.measure(114,self.b,raw)

    def test_bare_is_evidence_not_an_absence(self):
        b=self.b
        hub=g.measure(114,b,np.asarray(draw(114,b,state=(False,False))))
        self.assertEqual(hub[2:4],(False,False))
        raw=np.asarray(draw(114,b,state=(False,False))).copy()
        raw[439:454,695:716]=0
        with self.assertRaisesRegex(ValueError,'unknown: wheel seat'):
            g.measure(114,b,raw)

    def test_duplicate_colour_on_tray(self):
        im=np.asarray(draw(164,self.b)).copy()
        o,s=g.camera(164)
        u,v=np.rint(o+s*np.array([528,-226])).astype(int)
        im[v-21:v+21,u-21:u+21]=[101,230,201]
        with self.assertRaisesRegex(ValueError,'unknown: ambiguous tray'):
            g.measure(164,self.b,im)

    def test_both_tracks_must_stay_visible(self):
        for f in (192,224,253,287):
            o,s=g.camera(f)
            for x in (-640,0):
                u,v=np.rint(o+s*np.array([x,166])).astype(int)
                raw=np.asarray(draw(f,self.b)).copy()
                raw[v-5:v+5,u-8:u+8]=[48,36,62]
                with self.subTest(f=f,x=x),self.assertRaisesRegex(ValueError,'unknown: rail'):
                    g.measure(f,self.b,raw)

    def test_bad_camera_or_raster(self):
        for raw in (self.rgb[:1079],self.rgb.astype(float),self.rgb[:,::-1],
                    np.roll(self.rgb,7,axis=0),self.rgb[:,:,0],None):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                g.measure(114,self.b,raw)

    def test_foley_channel_and_position(self):
        self.assertEqual(check_audio(self.b,self.pcm)['lag_samples_by_channel'],[0]*12)
        shifted=self.pcm.copy()
        shifted[:,1]=np.roll(shifted[:,1],8)
        with self.assertRaisesRegex(ValueError,'click displacement'):
            check_audio(self.b,shifted)
        with self.assertRaisesRegex(ValueError,'unknown:'):
            check_audio(self.b,self.pcm[:-1])
        with self.assertRaisesRegex(ValueError,'foley residual'):
            check_audio(self.b,self.pcm[:,::-1])
        with self.assertRaisesRegex(ValueError,'click displacement'):
            check_audio(self.b,np.zeros_like(self.pcm))

    def test_rolling_sound_dropout_cannot_hide_in_time(self):
        audio=self.pcm.copy()
        audio[241*800:242*800,1]=0
        with self.assertRaisesRegex(ValueError,'foley residual'):
            check_audio(self.b,audio)

    def test_review(self):
        d=ROOT/'evidence/pipcart'
        r=json.loads((d/'paired.json').read_text())
        review=json.loads((d/'review.json').read_text())
        self.assertEqual(review['paired_sha256'],sha(d/'paired.json'))
        self.assertEqual(sha(d/'comparison.jpg'),r['comparison_sha256'])
        for mode in g.MODES:
            self.assertEqual(r[mode]['status'],'pass')
            self.assertEqual(len(r[mode]['trace']),288)
            if mode!='inspect':
                self.assertEqual(sha(d/(mode+'.jpg')),r[mode]['sheet_sha256'])
        bad=r['dropout']
        self.assertEqual(bad['changed'],list(range(112,117)))
        self.assertEqual(bad['faults']['wheel'],bad['changed'])
        self.assertEqual(bad['faults']['button'],bad['changed'])
        self.assertEqual(bad['pcm_sha256'],r['inspect']['pcm_sha256'])
        self.assertNotEqual(bad['transfer']['status'],'pass')
        replays=r['local']['replays']
        self.assertEqual(set(replays),set(EDITS.values()))
        for key,entry in replays.items():
            self.assertEqual(entry['status'],'reject' if key in NEG else 'unknown')
