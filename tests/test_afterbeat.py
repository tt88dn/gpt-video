"""Attack counts can pass even when the wrong stroke owns the sound or light."""
import json
import unittest

import numpy as np

from lab.cases.afterbeat import CENTRES, doubles, fault, flashes, lamps, measure
from lab.core import ROOT, SPF, bindings, checked, load, sha
from lab.scenes.afterbeat import draw
from lab.sound.afterbeat import check_attacks, check_audio, synth


class Afterbeat(unittest.TestCase):
    def setUp(self):
        # A different, deliberately sparse arrangement, not the published score.
        self.notes = [dict(frame=f, lane=pad, velocity=v) for f, pad, v in [
            (6, 0, 65), (12, 0, 123), (24, 3, 86), (53, 1, 97), (336, 2, 118)]]
        self.b = checked(dict(load('afterbeat'), notes=self.notes))

    def test_reject_ambiguous_retriggers(self):
        for i, patch in [(1, dict(lane=3)), (1, dict(frame=11)), (1, dict(frame=13)),
                         (2, dict(frame=18, lane=0)), (0, dict(frame=5)), (0, dict(lane=True)),
                         (0, dict(velocity=64)), (0, dict(lane=4)), (-1, dict(frame=337)),
                         (-1, dict(velocity=100.0)), (1, dict(frame=6))]:
            notes = self.notes.copy()
            notes[i] = dict(notes[i], **patch)
            with self.subTest(note=i, patch=patch), self.assertRaises(ValueError):
                checked(dict(self.b, notes=notes))
        for sequence in [[], self.notes[1:], self.notes[:-1], None]:
            with self.assertRaises(ValueError):
                checked(dict(self.b, notes=sequence))

    def test_control_follows_the_edited_score(self):
        self.assertEqual(doubles(self.b), [self.notes[1]])
        _, why, args = fault(self.b)
        self.assertIn('F16 (lane 0, age 4)', why)
        self.assertIn('between(n,12800,17599)', args[args.index('-af')+1])

    def test_seek_and_restrike(self):
        saved = draw(16, self.b)
        for f, state, sole in [(6, 'flash', (0,)), (7, 'flash', ()), (11, 'body', ()),
                               (12, 'flash', (0,)), (16, 'body', ()), (21, 'body', ()),
                               (22, 'off', ()), (336, 'off', (2,))]:
            observed, hit = measure(f, self.b, np.asarray(draw(f, self.b)))
            self.assertEqual((observed[0], hit), (state, sole))
        self.assertEqual(saved.tobytes(), draw(16, self.b).tobytes())

    def test_lamp_cannot_substitute_for_contact(self):
        at_hit = np.array(draw(12, self.b))
        at_hit[690:715, 290:380] = np.asarray(draw(0, self.b))[690:715, 290:380]
        self.assertEqual(lamps(at_hit)[0], 'flash')
        with self.assertRaisesRegex(ValueError, 'felt contact mismatch at F12'):
            measure(12, self.b, at_hit)

    def test_stale_lamp_loses_body_not_attack(self):
        stale = np.array(draw(16, self.b))
        x, y = CENTRES[0]
        stale[y-46:y+46, x-120:x+120] = np.asarray(draw(0, self.b))[y-46:y+46, x-120:x+120]
        with self.assertRaisesRegex(ValueError, 'expected body, got off'):
            measure(16, self.b, stale)
        self.assertEqual(flashes([('flash',), ('flash',), ('body',), ('flash',), ('off',)]),
                         [(0, 0), (3, 0)])

    def test_body_gain_and_missing_body(self):
        pcm = synth(self.b)
        clean = check_audio(self.b, pcm)
        self.assertEqual((clean['attacks'], clean['stereo_hits'], clean['body_frames']), (5, 5, 36))
        self.assertEqual(clean['max_abs_lag_samples'], 0)
        for gain in (0, .2):
            corrupted = pcm.copy()
            corrupted[16*SPF:22*SPF] *= gain
            self.assertEqual(check_attacks(self.b, corrupted)['attacks'], 5)
            with self.assertRaisesRegex(ValueError, 'body mismatch at F16'):
                check_audio(self.b, corrupted)

    def test_stray_sound_after_release(self):
        pcm = synth(self.b)
        pcm[22*SPF:23*SPF] = pcm[19*SPF:20*SPF]
        with self.assertRaisesRegex(ValueError, 'release mismatch at F22'):
            check_audio(self.b, pcm)

    def test_dual_mono_is_not_stereo(self):
        mono = np.repeat(synth(self.b).mean(axis=1, keepdims=True), 2, axis=1)
        self.assertEqual(check_attacks(self.b, mono)['attacks'], 5)
        with self.assertRaisesRegex(ValueError, 'stereo mismatch'):
            check_audio(self.b, mono)

    def test_retained_pair(self):
        folder = ROOT/'evidence/afterbeat'
        proof, pair, review = [json.loads((folder/(key+'.json')).read_text())
                               for key in ['proof', 'paired', 'review']]
        self.assertIn('tools/afterbeat_pair.py', bindings('afterbeat'))
        self.assertEqual(review['paired_sha256'], sha(folder/'paired.json'))
        self.assertEqual(pair['original_sha256'], proof['media_sha256'])
        self.assertEqual(pair['comparison_sha256'], sha(folder/'comparison.jpg'))
        self.assertEqual(pair['matching_lamp_starts'], pair['damaged_audio']['attacks'])
        self.assertEqual(pair['matching_felt_hits'], proof['audio']['attacks'])
        self.assertEqual(pair['unchanged_outside_lens_frames'], proof['streams']['frames'])
        self.assertEqual(pair['lost_sound_body_frames'], pair['lost_lamp_body_frames'])
        self.assertEqual(pair['lost_sound_body_frames'], 6*proof['picture']['measurements']['doubles'])
        self.assertIn('body mismatch', pair['audio_rejection'])
        self.assertIn('lamp mismatch', pair['lamp_rejection'])
        self.assertIn('stereo mismatch', pair['dual_mono']['rejected'])
