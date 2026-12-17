"""Conservation of aggregate quantities does not imply a frictionless contact."""
import json
from math import sqrt
import unittest
from unittest.mock import patch

import numpy as np

from lab.cases import pearlwake as gate
from lab.core import ROOT, bindings, checked, load, sha
from lab.scenes.pearlwake import draw
from tools.pearlwake_pair import CONTACTS, COPIES, COVERS, coords, simple_comparison


def sample(x,y):
    return gate.Disk(x,y,sqrt(8000),0.,0.)


def rotated(beat=120,swap=False):
    # An independent shot with the normal along (-1,2), not the renderer's (2,1).
    result = []
    for f in range(240):
        t = f-beat
        u,v = (-3,1) if t<=0 else ((3,-1) if swap else (-1,-3))
        result.append((sample(1000+t*u,460+t*v),sample(920-t*u,620-t*v)))
    return result


def decode(trace):
    return [tuple(gate.Disk(*disk) for disk in row) if row else None for row in trace]


class Pearlwake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load('pearlwake')
        cls.soft = checked(dict(cls.b,restitution=.5))
        cls.image = np.asarray(draw(120,cls.b))

    def test_contract(self):
        for key,value in (('beat',121),('radius_squared_px',8000.),('mass_units',[True,1]),
                          ('mass_units',[2,1]),('restitution',True),('restitution',.7),
                          ('grid','subpixel'),('table','panning'),('motion','friction'),
                          ('bodies',self.b['bodies'][::-1]),('spin',0)):
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                checked(dict(self.b,**{key:value}))
        for key in ('mass_units','motion','beat','restitution'):
            with self.assertRaisesRegex(ValueError,'unknown:'):
                checked({k:v for k,v in self.b.items() if k!=key})

    def test_requires_the_pinned_backend(self):
        for error in (None,gate.metadata.PackageNotFoundError()):
            gate.backend.cache_clear()
            with patch.object(gate.metadata,'version',return_value='4.13',side_effect=error):
                with self.assertRaisesRegex(ValueError,'unknown:'):
                    gate.measure(120,self.b,self.image)
        gate.backend.cache_clear()

    def test_seek_does_not_carry_motion_and_the_two_briefs_diverge(self):
        for b,f,expected in ((self.b,160,((760,380),(1200,700))),
                             (self.soft,160,((840,420),(1120,660))),
                             (self.b,0,((280,380),(1520,700))),
                             (self.b,120,((880,500),(1040,580)))):
            frame=draw(f,b)
            obs=gate.measure(f,b,np.asarray(frame))
            self.assertEqual(tuple(d[:2] for d in obs),expected)
            if f==120:
                self.assertTrue(np.array_equal(np.asarray(frame),self.image))

    def test_no_colour_guess_under_loss_or_shake(self):
        for key,(x,y,w,h) in COVERS.items():
            a=self.image.copy()
            a[y:y+h,x:x+w]=0
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(120,self.b,a)
        for key,(crop,to) in COPIES.items():
            w,h,x,y=map(int,crop.split(':'))
            u,v=map(int,to.split(':'))
            a=self.image.copy()
            a[v:v+h,u:u+w]=a[y:y+h,x:x+w].copy()
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.measure(120,self.b,a)
        with self.assertRaisesRegex(ValueError,'unknown: table registration'):
            gate.measure(120,self.b,np.roll(self.image,1,axis=1))
        for raster in (self.image[:-5],self.image[:,:,0],self.image.astype(float)):
            with self.assertRaisesRegex(ValueError,'unknown: raster'):
                gate.measure(120,self.b,raster)

    def test_actual_normal_not_horizontal_or_hardcoded(self):
        r=gate.summarize(self.b,rotated())
        self.assertEqual(r['normal_xy'],[-.447214,.894427])
        self.assertEqual(r['contact_frame'],120)
        self.assertEqual(r['total_kinetic_energy'],[10.,10.])
        self.assertEqual(r['max_local_step_error_nt'],[0.,0.])

    def test_wrong_beat_is_measured_not_assumed(self):
        self.assertEqual(gate.assess(self.b,rotated(119))['contact_frame'],119)
        with self.assertRaisesRegex(ValueError,'off beat'):
            gate.summarize(self.b,rotated(119))

    def test_swap_preserves_all_aggregate_checks(self):
        a,b = rotated(),rotated(swap=True)
        self.assertEqual(simple_comparison(coords(a),coords(b)),dict(
            same_separations=240,same_midpoints=240,same_total_momenta=239,same_total_energies=239))
        m=gate.assess(self.b,b)
        self.assertEqual(m['restitution'],1.)
        self.assertEqual([n for n,t in m['error_nt']],[0.,0.])
        with self.assertRaisesRegex(ValueError,'sideways impulse'):
            gate.summarize(self.b,b)

    def test_normal_impulse_is_independent(self):
        with self.assertRaisesRegex(ValueError,'wrong normal impulse'):
            gate.summarize(self.soft,rotated())
        # A common push changes momentum without changing the relative normal speed.
        trace=[]
        for t in range(-120,120):
            if t<=0:
                trace.append((sample(1000-2*t,460+t),sample(920+t,620)))
            else:
                trace.append((sample(1000,460-3*t),sample(920+t,620)))
        self.assertEqual(gate.assess(self.b,trace)['restitution'],1.)
        with self.assertRaisesRegex(ValueError,'wrong normal impulse'):
            gate.summarize(self.b,trace)

    def test_individual_bad_step_not_diluted(self):
        for f in (2,117,123,237):
            for dx,dy,label in ((1,-2,'normal step'),(2,1,'sideways step')):
                trace=rotated()
                a,b=trace[f]
                trace[f]=(sample(a.x+dx,a.y+dy),b)
                self.assertEqual(gate.assess(self.b,trace)['displaced_frames'],[f])
                with self.assertRaisesRegex(ValueError,f'{label} F{f}'):
                    gate.summarize(self.b,trace)

    def test_contact_cannot_be_filled_in(self):
        for key,pair in CONTACTS.items():
            trace=rotated()
            trace[121 if key=='held' else 120]=tuple(sample(*pt) for pt in pair)
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'unknown:'):
                gate.summarize(self.b,trace)
        # Equal, opposite, purely normal velocities do not exercise this gate.
        with self.assertRaisesRegex(ValueError,'unknown: approach'):
            gate.summarize(self.b,[(sample(1000+abs(t),460-2*abs(t)),
                                    sample(920-abs(t),620+2*abs(t))) for t in range(-120,120)])

    def test_invalid_measurements_are_unknown(self):
        trace=rotated()
        a,b=trace[12]
        for row in (None,(a,),(a,b,b),(a._replace(x=True),b),(a._replace(y=0),b),
                    (a._replace(radius=float('nan')),b),(a._replace(fit_error=.3),b),
                    (a._replace(stone_error=float('inf')),b)):
            trace[12]=row
            with self.assertRaisesRegex(ValueError,'unknown: reading F12'):
                gate.summarize(self.b,trace)
        with self.assertRaisesRegex(ValueError,'unknown: incomplete'):
            gate.summarize(self.b,trace[:-1])

    def test_proof_and_chroma_checks(self):
        p=ROOT/'evidence/pearlwake'
        d,proof,review=[json.loads((p/(name+'.json')).read_text())
                        for name in ('paired','proof','review')]
        self.assertEqual(proof['inputs_sha256'],bindings('pearlwake'))
        self.assertEqual(sha(p/'proof.json'),review['proof_sha256'])
        self.assertEqual(sha(p/'paired.json'),review['paired_sha256'])
        self.assertEqual(sha(p/'comparison.jpg'),d['comparison_sha256'])
        self.assertEqual(sha(p/'alternate.jpg'),d['alternate_sheet_sha256'])
        self.assertEqual(d['original']['sha256'],proof['media_sha256'])
        self.assertEqual(gate.summarize(self.b,decode(d['observations'])),proof['picture']['measurements'])
        self.assertEqual(d['nudge']['reason'],proof['negative_control']['reason'])
        for name in ('original','alternate','swap','nudge'):
            n=d[name]['native']
            self.assertEqual(n['centres_agree'],480)
            self.assertEqual(n['cross_centre_vector_by_velocity_change'],[400,-400] if name=='swap' else [0,0])

    def test_replay_all_decoded_controls(self):
        d=json.loads((ROOT/'evidence/pearlwake/paired.json').read_text())
        for key in ('original','alternate','swap','nudge',*CONTACTS,*COVERS,*COPIES,'shake'):
            with self.subTest(key=key):
                trial=d[key]
                self.assertEqual(trial['exact_pts'],240)
                self.assertEqual(trial['unique_rgb_frames'],240)
                trace=trial.get('observations',d['observations']).copy()
                for f,row in zip(trial.get('changed_frames',[]),trial.get('changes',[]),strict=True):
                    trace[f]=row
                rows=decode(trace)
                b=self.soft if key=='alternate' else self.b
                if 'readings' in trial:
                    self.assertEqual(gate.assess(b,rows),trial['readings'])
                if key in ('original','alternate'):
                    self.assertEqual(trial['status'],'pass')
                    gate.summarize(b,rows)
                else:
                    self.assertEqual(trial['status'],'reject' if key in ('swap','nudge') else 'unknown')
                    with self.assertRaises(ValueError) as exc:
                        gate.summarize(b,rows)
                    self.assertEqual(str(exc.exception),trial['reason'])
        self.assertEqual(d['alternate']['wrong_brief'],'wrong normal impulse at contact')
        self.assertEqual(d['nudge']['readings']['tangential_step_ends'],[152,157])
        self.assertEqual(d['nudge']['readings']['displaced_frames'],list(range(152,157)))
        for name,count in (('original',173),('swap',228)):
            rec=d[name]['compressed']
            self.assertEqual(rec['status'],'unknown')
            self.assertEqual(rec['observed_frames'],count)
            self.assertEqual(rec['observed_frames']+len(rec['absent']),240)
        self.assertEqual(d['swap']['against_original'],simple_comparison(
            coords(decode(d['observations'])),coords(decode(d['swap']['observations']))))
