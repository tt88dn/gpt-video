"""A signed per-source mix cannot be inferred from attacks, mono or net balance."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import bellhop as eye
from lab.core import ROOT,SPF,checked,load,sha
from lab.scenes import bellhop as scene
from lab.sound import bellhop as ear
from tools.bellhop_pair import replay


class Bellhop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=load('bellhop')
        cls.pcm=ear.synth(cls.b)
        cls.hits={(f,t):eye.target(f,t,cls.b)[0] for t in ear.TONES for f in cls.b[t]}
        cls.picture=np.asarray(scene.draw(120,cls.b))
        cls.rows=[[eye.Bell(f,t,*eye.target(f,t,cls.b),0.) for t in ear.TONES] for f in range(256)]

    def test_contract(self):
        for k,v in [('listener','unknown'),('turns',[[56,112],[144,200.]]),
                    ('coral',[8,56,84,120,232]),('aqua',[32.,56,120,144,208]),('side',1)]:
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{k:v}))
        checked(dict(self.b,listener='backstage'))

    def test_turns_and_contacts(self):
        for f in (8,32,56,84,119,120,144,172,208,232):
            with self.subTest(f=f):
                pair=eye.measure(f,self.b,np.asarray(scene.draw(f,self.b)))
                for q in pair:
                    self.assertEqual(q.contact,f in self.b[q.tone])
                    if q.contact:
                        self.assertEqual(q.x>0,(56<f<208)==(q.tone=='coral'))
                if f in (84,172):
                    self.assertLess(abs(pair[0].x),50)
                    self.assertGreater(abs(pair[0].y-pair[1].y),440)

    def test_missed_contact_with_cues_intact(self):
        for delta in (9,39):
            pic=scene.draw(120,self.b,clearance={'coral':delta})
            reading=eye.measure(120,self.b,np.asarray(pic))
            self.assertEqual([q.contact for q in reading],[False,True])
            rows=self.rows[:120]+[reading]+self.rows[121:]
            with self.assertRaisesRegex(ValueError,'contact mismatch F120'):
                eye.summarize(self.b,rows)

    def test_seam_boundary(self):
        for delta in (1,2,3):
            with self.subTest(gap=delta),self.assertRaisesRegex(ValueError,'unknown:'):
                pic=scene.draw(120,self.b,clearance={'aqua':delta})
                eye.measure(120,self.b,np.asarray(pic))

    def test_centre_is_not_direction(self):
        pic=scene.draw(84,self.b,clearance={'aqua':0})
        with self.assertRaisesRegex(ValueError,'unknown: centred bell'):
            eye.measure(84,self.b,np.asarray(pic))
        heard,_=ear.observe(self.b,self.pcm)
        for x in (-100,0,100,np.nan):
            coords={**self.hits,(120,'aqua'):x}
            with self.subTest(x=x),self.assertRaisesRegex(ValueError,'unknown: centred'):
                ear.inspect(self.b,heard,coords)

    def test_registration_and_hidden_strike(self):
        for x,y in ((186,537),(1734,537),(960,1032),(1469,525),(1469,401),(450,434)):
            rgb=self.picture.copy()
            rgb[y-20:y+20,x-20:x+20]=41
            with self.subTest(x=x,y=y),self.assertRaisesRegex(ValueError,'unknown:'):
                eye.measure(120,self.b,rgb)
        shifted=np.roll(self.picture,3,axis=1)
        with self.assertRaisesRegex(ValueError,'unknown: conflicting anchors'):
            eye.measure(120,self.b,shifted)

    def test_malformed_inputs(self):
        for rgb in (None,self.picture[:900],self.picture[:,:,0],self.picture.astype(np.float32)):
            with self.assertRaisesRegex(ValueError,'unknown: raster'):
                eye.measure(120,self.b,rgb)
        for a in (None,self.pcm[:-1],self.pcm[:,0],self.pcm*2,np.full_like(self.pcm,np.nan)):
            with self.assertRaisesRegex(ValueError,'unknown: invalid PCM'):
                ear.check_audio(self.b,a)

    def test_dependency_guard(self):
        eye.backend.cache_clear()
        try:
            with patch.object(eye.metadata,'version',return_value='0'):
                with self.assertRaisesRegex(ValueError,'unknown: untested OpenCV'):
                    eye.backend()
        finally:
            eye.backend.cache_clear()

    def test_incomplete_and_reordered(self):
        for rows in (self.rows[:-1],self.rows[::-1],[[q[0]] for q in self.rows]):
            with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
                eye.summarize(self.b,rows)
        for field,value in (('stage',1.2501),('gap',np.nan),('x',np.inf)):
            row=self.rows[0][0]._replace(**{field:value})
            with self.assertRaisesRegex(ValueError,'unknown:'):
                eye.summarize(self.b,[[row,self.rows[0][1]]]+self.rows[1:])

    def test_equal_sum_and_power_stale(self):
        stale=ear.synth(self.b,stale=True)
        self.assertTrue(np.array_equal(stale.mean(axis=1),self.pcm.mean(axis=1)))
        np.testing.assert_allclose((stale**2).sum(axis=0),(self.pcm**2).sum(axis=0),rtol=1e-12)
        with self.assertRaisesRegex(ValueError,'pan mismatch F120 .4 sources'):
            ear.check_audio(self.b,stale)
        wrong=replay(self.b,stale,self.hits)['wrong']
        self.assertEqual(len(wrong),4)
        self.assertEqual(sum(len(q['frames']) for q in wrong),88)

    def test_reversed_listener_and_recovered_stems(self):
        rev=dict(self.b,listener='backstage')
        self.assertTrue(np.array_equal(self.pcm[:,::-1],ear.synth(rev)))
        for b,a in ((self.b,self.pcm),(rev,ear.synth(rev))):
            self.assertFalse(replay(b,a,self.hits)['wrong'])
            with self.assertRaisesRegex(ValueError,'pan mismatch F8 .10 sources'):
                ear.check_audio(b,a[:,::-1])

    def test_stereo_not_mono(self):
        centred=np.repeat(self.pcm.mean(axis=1)[:,None],2,axis=1)
        with self.assertRaisesRegex(ValueError,'unknown: centred'):
            ear.check_audio(self.b,centred)
        heard,_=ear.observe(self.b,self.pcm)
        flipped={**self.hits,(120,'aqua'):509}
        self.assertEqual([(q['strike'],q['tone']) for q in ear.inspect(self.b,heard,flipped)],
                         [(120,'aqua')])

    def test_single_source_single_window(self):
        audio=self.pcm.copy()
        shifted=ear.voice('coral')[4*SPF:5*SPF]
        audio[124*SPF:125*SPF]+=shifted[:,None]*[.96,-.96]
        heard,_=ear.observe(self.b,audio)
        self.assertEqual(ear.inspect(self.b,heard,self.hits),
                         [dict(strike=120,tone='coral',frames=[124])])
        heard[120]['aqua'].pop()
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            ear.inspect(self.b,heard)

    def test_frequency_identity_and_conditioning(self):
        bad=self.pcm.copy()
        bad[120*SPF:142*SPF]=2*ear.voice('aqua')[:,None]
        with self.assertRaisesRegex(ValueError,'unknown: missing or inseparable'):
            ear.check_audio(self.b,bad)
        u,v=(ear.voice(t)[:SPF] for t in ear.TONES)
        for template in (u,u+.001*v):
            with self.assertRaisesRegex(ValueError,'unknown: inseparable tone bank'):
                ear.fit(np.column_stack([u,template]),self.pcm[120*SPF:121*SPF])

    def test_pan_guard_band(self):
        for sign in (-1,1):
            for magnitude in (0,.43999,.44,.44001,.51999,.52,.52001,1,np.nan):
                with self.subTest(magnitude=magnitude),self.assertRaisesRegex(ValueError,'unknown:'):
                    ear.direction(sign*magnitude)
            for magnitude in (.442,.48,.518):
                self.assertEqual(ear.direction(sign*magnitude),sign)

    def test_timing_and_unscored_sound(self):
        with self.assertRaisesRegex(ValueError,'unknown: attack displacement F8'):
            ear.check_audio(self.b,np.roll(self.pcm,1,axis=0))
        noise=self.pcm.copy()
        noise[180*SPF:181*SPF]+=.001
        with self.assertRaisesRegex(ValueError,'unknown: unexpected audio'):
            ear.check_audio(self.b,noise)

    def test_quiet_channel_may_hide_one_sample(self):
        for frame in ear.strikes(self.b):
            for channel in (0,1):
                audio=self.pcm.copy()
                sl=slice(frame*SPF,(frame+ear.RING)*SPF)
                audio[sl,channel]=np.roll(audio[sl,channel],1)
                with self.subTest(f=frame,ch=channel),self.assertRaisesRegex(
                        ValueError,'unknown: (attack displacement|source timing)'):
                    ear.check_audio(self.b,audio)

    def test_boundaries_do_not_silently_move(self):
        for dx,expected in ((1.249,False),(1.251,True)):
            row=self.rows[120]
            revised=row[0]._replace(x=row[0].x+dx)
            probes=self.rows[:120]+[[revised,row[1]]]+self.rows[121:]
            self.assertEqual(bool(eye.assess(self.b,probes)[0]['rail']),expected)
        heard,_=ear.observe(self.b,self.pcm)
        with self.assertRaisesRegex(ValueError,'unknown: missing strike'):
            ear.inspect(self.b,heard,{})

    def test_review(self):
        root=ROOT/'evidence/bellhop'
        review=json.loads((root/'review.json').read_text())
        paired=json.loads((root/'paired.json').read_text())
        self.assertEqual(review['paired_sha256'],sha(root/'paired.json'))
        self.assertEqual(paired['proof_sha256'],sha(root/'proof.json'))
        self.assertEqual(paired['comparison_sha256'],sha(root/'comparison.jpg'))
        self.assertEqual(len(paired['replays']['stale']['wrong']),4)
        for key in ('audience','backstage'):
            self.assertFalse(paired['replays'][key]['wrong'])
        self.assertEqual(paired['undeclared_reversal_wrong'],10)
        self.assertEqual(paired['audio_controls']['one_window']['result']['wrong'],
                         [dict(strike=120,tone='coral',frames=[124])])
        self.assertEqual(len(paired['visual_controls']['isolated']),18)
        self.assertTrue(paired['invariants']['pcm_swap_equal_mono'])
        self.assertEqual(paired['transfer_crf24']['outcome'],'not verified')
