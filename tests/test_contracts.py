"""Behavioural tests: no encoder needed; for actual codec controls run python -m lab run."""
import copy
import importlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

import numpy as np

from lab.core import ROOT, bindings, case, checked, load
from lab.sound.resonance import check_audio, synth


class SourceTests(unittest.TestCase):
    def test_nonmonotonic_seek(self):
        for name, frame in [('seedling', 280), ('aperture', 151), ('resonance', 154)]:
            with self.subTest(case=name):
                b = load(name)
                draw = importlib.import_module('lab.scenes.'+name).draw
                prior = draw(frame, b).tobytes()
                draw(frame-53, b)
                self.assertEqual(prior, draw(frame, b).tobytes())

    def test_early_reward(self):
        b = load('seedling')
        b['bloom'] = b['hit']-5
        with self.assertRaisesRegex(ValueError,'timing'):
            checked(b)

    def test_stale_receipt_after_one_event_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for rel in bindings('resonance'):
                (tmp/rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/rel, tmp/rel)
            before = bindings('resonance', tmp)
            file = tmp/'briefs'/'resonance.json'
            # Change the timestamp, not formatting or indentation.
            file.write_text(file.read_text().replace('"frame":  25,', '"frame":  26,', 1))
            checked(json.loads(file.read_text()))
            after = bindings('resonance', tmp)
            self.assertEqual([k for k in before if after[k] != before[k]], ['briefs/resonance.json'])

    def test_geometry_perturbation(self):
        from lab.scenes.aperture import draw
        b = load('aperture')
        image = np.asarray(draw(121,b))
        case('aperture').measure(121,b,image)
        with self.assertRaisesRegex(ValueError,'axis drift'):
            case('aperture').measure(121,b,np.roll(image, 6, axis=1))

    def test_early_bloom_pixels(self):
        from lab.scenes.seedling import draw
        b = load('seedling')
        with self.assertRaisesRegex(ValueError,'premature bloom'):
            case('seedling').measure(155,b,np.asarray(draw(355,b)))

    def test_timing_mutation_does_not_change_note_count(self):
        from lab.scenes.resonance import draw
        b = load('resonance')
        changed = copy.deepcopy(b)
        changed['notes'][1]['frame'] += 1
        checked(changed)
        f = b['notes'][1]['frame']
        image = np.asarray(draw(f,b))
        case('resonance').measure(f,b,image)
        with self.assertRaisesRegex(ValueError, 'lotus'):
            case('resonance').measure(f,changed,image)

    def test_attack_and_silence(self):
        b = load('resonance')
        master = synth(b)
        n = check_audio(b, master)
        self.assertEqual(n['max_abs_lag_samples'],0)
        with self.assertRaisesRegex(ValueError,'Silent'):
            check_audio(b,np.zeros_like(master))
        with self.assertRaisesRegex(ValueError,'Attack mismatch'):
            check_audio(b,np.roll(master,800,axis=0))


@unittest.skipIf(sys.platform == 'win32', 'POSIX flock')
class LeaseTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.script = Path(work.name)/'repo'/'tools'/'lease.py'
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(ROOT/'tools'/'lease.py', self.script)
        self.prefix = [sys.executable, str(self.script)]

    def call(self, *args, code=0):
        r = sp.run(self.prefix+list(args), capture_output=True, text=True, timeout=4)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def start(self, slot):
        job = sp.Popen(self.prefix+['hold',slot], stdout=sp.PIPE, text=True)
        def cleanup():
            if job.poll() is None:
                job.kill()
            job.wait()
            job.stdout.close()
        self.addCleanup(cleanup)
        result = json.loads(job.stdout.readline())
        self.assertEqual(result['phase'], 'running')
        return job, result['run_id']

    def test_busy_then_stale_finish(self):
        a, token = self.start('A')
        self.assertEqual(self.call('hold','B',code=3)['reason'], 'busy')
        self.assertEqual(self.call('recover','A',token,code=3)['reason'], 'holder-alive')
        self.call('finish','A',token)
        self.assertEqual(a.wait(timeout=3), 0)
        self.assertEqual(self.call('hold','A',code=3)['reason'],'duplicate')
        c, current = self.start('C')
        self.assertEqual(self.call('finish','A',token,code=3)['reason'], 'not-current')
        self.assertEqual(self.call('finish','C',token,code=3)['reason'], 'not-current')
        self.assertIsNone(c.poll())
        self.call('finish','C',current)
        self.assertEqual(c.wait(timeout=3),0)

    def test_orphan_is_not_an_open_slot(self):
        job, token = self.start('orphan')
        job.kill()
        job.wait()
        self.assertEqual(self.call('hold','next',code=3)['reason'],'unresolved-owner')
        self.assertEqual(self.call('recover','orphan',token)['phase'],'failed')
        new, token = self.start('next')
        self.call('finish','next',token,'--failed')
        self.assertEqual(new.wait(timeout=3),0)
