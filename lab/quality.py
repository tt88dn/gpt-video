"""Test what survived the codec. None of the scene checks calls a draw function."""
from fractions import Fraction
import json
import importlib
from pathlib import Path
import subprocess as sp
import zlib

import numpy as np
from PIL import Image
from lab.core import FPS, RATE, SPF, case, media_command, require


def inspect_streams(b, path):
    result = json.loads(sp.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)]))
    streams = result['streams']
    kinds = [s['codec_type'] for s in streams]
    require(kinds == (['video', 'audio'] if b['audio'] else ['video']), 'stream layout mismatch')
    video = streams[0]
    require(video['width'] == b['width'] and video['height'] == b['height']
            and video['sample_aspect_ratio'] == '1:1', 'geometry mismatch')
    require(not any(d.get('rotation', 0) for d in video.get('side_data_list', [])),
            'unexpected display rotation')
    require((video['codec_name'], video['pix_fmt']) == ('h264', 'yuv420p'), 'wrong delivery codec')
    require(all(video.get(prop) == 'bt709' for prop in ('color_space','color_transfer','color_primaries'))
            and video.get('color_range') == 'tv', 'wrong color tags')
    for stream in streams:
        tb = Fraction(stream['time_base'])
        require(stream['start_pts'] == 0, 'stream origin displaced')
        require(stream['duration_ts']*tb == Fraction(b['frames'], FPS), 'duration mismatch')
    if b['audio']:
        audio = streams[1]
        require((audio['codec_name'],audio['channels'],int(audio['sample_rate'])) == ('aac',2,RATE),
                'unexpected audio format')
    frames = json.loads(sp.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_frames',
        '-show_entries','frame=best_effort_timestamp','-of','json',str(path)]))['frames']
    require(len(frames) == b['frames'], 'decoded frame count mismatch')
    tb = Fraction(video['time_base'])
    for i, fr in enumerate(frames):
        require(fr['best_effort_timestamp']*tb == Fraction(i, FPS), f'cadence error at F{i}')
    return dict(width=video['width'], height=video['height'], frames=len(frames),
                fps=FPS, start_pts=0, sar='1:1', exact_pts=len(frames), color='BT.709 limited',
                seconds=b['frames']/FPS, video='H.264 yuv420p', audio='AAC stereo' if b['audio'] else None)


def audio_check(b, path):
    check_audio = importlib.import_module('lab.sound.' + b['id']).check_audio
    data = sp.check_output(media_command('-i', path, '-map', '0:a:0', '-f', 'f32le', '-'))
    pcm = np.frombuffer(data, dtype='<f4')
    require(pcm.size == b['frames']*SPF*2, 'unexpected decoded PCM length')
    return check_audio(b, pcm.reshape((-1,2)))


def decode_check(b, path, sheet):
    name = b['id']
    profile = case(name)
    measure = profile.measure
    samples = profile.keyframes(b)
    require(samples and all(0 <= i < b['frames'] for i in samples), 'invalid contact sheet')
    width, height = b['width'], b['height']
    thumb, columns = ((560,315), 2) if width>height else ((324,576), 3)
    plate = Image.new('RGB',(thumb[0]*columns, thumb[1]*((len(samples)+columns-1)//columns)), '#202228')
    cmd = media_command('-i', path, '-map', '0:v:0', '-pix_fmt', 'rgb24', '-fps_mode', 'passthrough',
                        '-f', 'rawvideo', '-')
    probes = []
    prior = None
    repeats = 0
    with sp.Popen(cmd, stdout=sp.PIPE, stderr=None) as p:
        try:
            for frame in range(b['frames']):
                data = p.stdout.read(width*height*3)
                require(len(data) == width*height*3, f'partial decode at F{frame}')
                digest = zlib.crc32(data)
                repeats += int(prior == digest)
                prior = digest
                rgb = np.frombuffer(data, np.uint8).reshape((height,width,3))
                probes.append(measure(frame, b, rgb))
                if frame in samples:
                    i = samples.index(frame)
                    poster = Image.fromarray(rgb).resize(thumb, Image.Resampling.LANCZOS)
                    plate.paste(poster, (i%columns*thumb[0], i//columns*thumb[1]))
            require(not p.stdout.read(1), 'trailing frames')
            require(p.wait() == 0, 'decode exit not clean')
        finally:
            if p.poll() is None:
                p.kill()
    require(not repeats, f'{repeats} adjacent frames shared an RGB checksum')
    plate.save(sheet, quality=93, subsampling=0)
    results = profile.summarize(b, probes)
    return dict(frames_tested=len(probes), adjacent_crc_matches=repeats,
                contact_sheet_frames=samples, measurements=results)


def verify(b, path: Path, sheet: Path):
    streams = inspect_streams(b, path)
    audio = audio_check(b, path) if b['audio'] else None
    picture = decode_check(b, path, sheet)
    return dict(streams=streams, audio=audio, picture=picture)
