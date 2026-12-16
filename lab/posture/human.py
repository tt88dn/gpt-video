"""Offline, optional MediaPipe VIDEO screen. Not the renderer or its acceptance test."""
from collections import Counter, defaultdict
from hashlib import file_digest
from math import atan2, degrees, isfinite
import json
from pathlib import Path
import subprocess as sp

LITE_SHA256 = '59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a'
MIN_CONFIDENCE, MIN_COVERAGE = .60, .90
MIN_TORSO = 20
BASE = ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle', 'heel', 'toe')
SIDES = ('left', 'right')
INDEX = {0:'nose'}
BENDS = {}
for offset, side in enumerate(SIDES):
    for part, k in zip(BASE, [11, 13, 15, 23, 25, 27, 29, 31]):
        INDEX[k+offset] = side+'_'+part
    for key, ids in [('shoulder',(23,11,13)), ('elbow',(11,13,15)),
                     ('hip',(11,23,25)), ('knee',(23,25,27)), ('ankle',(25,27,31))]:
        BENDS[side+'_'+key] = tuple(i+offset for i in ids)
ANGLES = ('trunk', 'head', 'shoulder_line', 'pelvic_line', *BENDS)


def digest(path):
    with path.open('rb') as handle:
        return file_digest(handle, 'sha256').hexdigest()


def ensure_model(path):
    if not path or not path.is_file() or path.suffix != '.task':
        raise ValueError('Supply a local Pose Landmarker Lite v1 .task file.')
    if digest(path) != LITE_SHA256:
        raise ValueError('Unexpected model SHA-256; expected Pose Landmarker Lite float16 v1.')


def _orientation(d):
    return degrees(atan2(d.imag, d.real))


def project(raw):
    """Produce angles only for simultaneously visible, non-degenerate segments."""
    xy = {i:complex(x, y) for i,(x,y,c) in raw.items()
          if i in INDEX and all(map(isfinite, (x,y,c))) and MIN_CONFIDENCE <= c <= 1}
    if not {11,12,23,24} <= xy.keys():
        return xy, {}, {}
    shoulders = (xy[11]+xy[12])/2
    pelvis = (xy[23]+xy[24])/2
    scale = abs(shoulders-pelvis)
    if scale < MIN_TORSO:
        return xy, {}, {}
    pts = {i:(q-pelvis)/scale for i,q in xy.items()}
    a = {'trunk':_orientation((shoulders-pelvis)*1j)}
    if 0 in xy and abs(xy[0]-shoulders) > .025*scale:
        a['head'] = _orientation((xy[0]-shoulders)*1j)
    for name, i in [('shoulder_line',11),('pelvic_line',23)]:
        if abs(pts[i]-pts[i+1]) > .025:
            a[name] = _orientation(pts[i]-pts[i+1])
    for name,(i,j,k) in BENDS.items():
        if {i,j,k} <= pts.keys():
            u, v = pts[i]-pts[j], pts[k]-pts[j]
            if min(abs(u), abs(v)) > .025:
                a[name] = abs(_orientation(u/v))
    return xy, pts, a


def inspect(rows):
    """Rows contain (index, milliseconds, number of detections, pixel/confidence map)."""
    marks, angles, issues = Counter(), defaultdict(list), defaultdict(list)
    n = good = complete = triplets = 0
    prev = older = None
    def note(reason, f):
        spans = issues[reason]
        if spans and f == spans[-1][1]+1:
            spans[-1][1] = f
        else:
            spans.append([f, f])
    for f, ms, people, raw in rows:
        if f != n or (n and ms <= last):
            raise ValueError('Require contiguous frames with strictly increasing timestamps.')
        n, last = n+1, ms
        if people != 1:
            note('ambiguous' if people else 'no_pose', f)
            prev = older = None
            continue
        xy, points, values = project(raw)
        marks.update([INDEX[i] for i in xy])
        if not points:
            note('unusable_torso', f)
            prev = older = None
            continue
        good += 1
        if len(values) == len(ANGLES) and len(xy) == len(INDEX):
            complete += 1
        else:
            note('partial_pose', f)
        for key, angle in values.items():
            angles[key].append(angle)
        if prev:
            pt, pp, pa = prev
            for k in pa.keys() & values.keys():
                delta = abs((values[k]-pa[k]+180)%360-180)
                if delta > 32:
                    note('angle_step:'+k, f)
            for i in pp.keys() & points.keys():
                if abs(points[i]-pp[i]) > .28:
                    note('motion_step:'+INDEX[i], f)
            if older:
                ot, op, _ = older
                triplets += 1
                u = (pt-ot)/(ms-ot)
                for i in op.keys() & pp.keys() & points.keys():
                    if abs(pp[i]-(op[i]+u*(points[i]-op[i]))) > .08:
                        note('midpoint_jump:'+INDEX[i], f-1)
        older, prev = prev, (ms, points, values)
    if not n:
        raise ValueError('No frames.')
    enough = triplets and complete/n >= MIN_COVERAGE
    return dict(status=('INSUFFICIENT_EVIDENCE' if not enough else
                        'REVIEW' if issues else 'NO_FLAGS'),
                frames=n, usable_torso=good, fully_observed=complete,
                contiguous_torso_triplets=triplets,
                required_confidence=MIN_CONFIDENCE, required_coverage=MIN_COVERAGE,
                visible_frames={key:marks[key] for key in INDEX.values()},
                measured_frames={key:len(angles[key]) for key in ANGLES},
                angle_range_deg={key:[round(min(v),2),round(max(v),2)]
                                 for key,v in angles.items() if v},
                flagged_ranges=dict(sorted(issues.items())),
                scope='Single person, projected motion continuity only; review the source shot.')


def timing(video, count):
    data = json.loads(sp.check_output([
        'ffprobe', '-v','error','-protocol_whitelist','file,pipe','-select_streams','v:0',
        '-show_entries','stream=width,height,sample_aspect_ratio:stream_side_data=rotation:'
        'frame=width,height,best_effort_timestamp_time','-of','json',str(video)]))
    stream = data['streams'][0]
    w,h = stream['width'], stream['height']
    if (stream.get('sample_aspect_ratio') not in ('1:1',None,'N/A') or
            any(float(s.get('rotation',0)) % 360 for s in stream.get('side_data_list',[]))):
        raise ValueError('Bake rotation and use square pixels first.')
    frames = data['frames'][:count]
    if not frames or (count is not None and (count < 1 or len(frames) != count)):
        raise ValueError('Requested frame range not available.')
    if any((frame['width'],frame['height']) != (w,h) for frame in frames):
        raise ValueError('Split variable-resolution shots first.')
    pts = [float(s['best_effort_timestamp_time']) for s in frames]
    ms = [round((t-pts[0])*1000) for t in pts]
    if any(t <= s for s,t in zip(ms,ms[1:])):
        raise ValueError('Non-increasing millisecond timestamp.')
    return w,h,ms


def detect(mp, video, model, w, h, stamps):
    import numpy as np
    vision = mp.tasks.vision
    # Detect up to two so a second person can invalidate a single-track sample.
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
        running_mode=vision.RunningMode.VIDEO, num_poses=2)
    cmd = ['ffmpeg','-nostdin','-v','error','-xerror','-protocol_whitelist','file,pipe',
           '-noautorotate','-i',str(video),'-map','0:v:0','-frames:v',str(len(stamps)),
           '-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    with vision.PoseLandmarker.create_from_options(options) as detector:
        with sp.Popen(cmd, stdout=sp.PIPE) as child:
            try:
                for f,ms in enumerate(stamps):
                    pixels = child.stdout.read(w*h*3)
                    if len(pixels) != w*h*3:
                        raise ValueError(f'Incomplete frame {f}.')
                    image = mp.Image(image_format=mp.ImageFormat.SRGB,
                                     data=np.frombuffer(pixels,np.uint8).reshape(h,w,3))
                    result = detector.detect_for_video(image,ms).pose_landmarks
                    pts = {}
                    if len(result) == 1:
                        for i in INDEX:
                            a = result[0][i]
                            if 0 <= a.x < 1 and 0 <= a.y < 1:
                                pts[i] = (a.x*w,a.y*h,min(a.visibility or 0.,a.presence or 0.))
                    yield f, ms, len(result), pts
                if child.stdout.read(1) or child.wait(timeout=30):
                    raise ValueError('Decode failed.')
            finally:
                if child.poll() is None:
                    child.kill()


def screen(video:Path, model:Path, count=None):
    ensure_model(model)
    import mediapipe as mp
    if mp.__version__ != '0.10.21':
        raise ValueError('Use the tested MediaPipe environment.')
    if not video.is_file():
        raise ValueError('Supply a local video file.')
    w,h,ms = timing(video.resolve(),count)
    report = inspect(detect(mp,video.resolve(),model.resolve(),w,h,ms))
    report.update(model_sha256=LITE_SHA256, video_sha256=digest(video), width=w,height=h,
                  mediapipe=mp.__version__, first_frame=0,last_frame=len(ms)-1)
    return report
