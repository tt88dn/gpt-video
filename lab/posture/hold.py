"""Add an authored trunk direction to the existing offline, single-shot screen."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from lab.posture import human
from lab.posture.target import evaluate, validate


def inspect(rows,phase,hidden=()):
    """Do not grant coverage to predicted shoulders/hips behind an occluder."""
    angles = []
    def visible():
        for f,ms,people,raw in rows:
            blocked = any(a<=f<=z for a,z in hidden)
            usable = raw if not blocked else {i:v for i,v in raw.items() if i not in (11,12,23,24)}
            angle = human.project(usable)[2].get('trunk') if people==1 else None
            angles.append(angle)
            yield f,ms,people,usable

    motion = human.inspect(visible())
    for a,z in hidden:
        if not (type(a) is type(z) is int and 0<=a<=z<len(angles)):
            raise ValueError('Invalid hidden interval.')
    match = evaluate(angles,phase)
    status = motion['status']
    if match['status']=='UNKNOWN':
        status = 'INSUFFICIENT_EVIDENCE'
    elif match['status']=='MISS' and status=='NO_FLAGS':
        status = 'REVIEW'
    return dict(status=status, hold=match, continuity=motion, hidden_ranges=list(hidden),
                scope='One projected trunk direction relative to this shot, not a pose prescription.')


def screen(video,model,phase,hidden):
    human.ensure_model(model)
    import mediapipe as mp
    if mp.__version__!='0.10.21' or not video.is_file():
        raise ValueError('Use the tested detector environment and an existing video.')
    w,h,ms = human.timing(video.resolve(),None)
    validate(phase,len(ms))
    rows = human.detect(mp,video.resolve(),model.resolve(),w,h,ms)
    report = inspect(rows,phase,hidden)
    report.update(model_sha256=human.LITE_SHA256,video_sha256=human.digest(video),
                  width=w,height=h,mediapipe=mp.__version__)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('--model',type=Path,required=True)
    parser.add_argument('--phase',nargs=2,type=int,metavar=('FIRST','LAST'),required=True)
    parser.add_argument('--angle',type=float,required=True,help='clockwise from screen up, degrees')
    parser.add_argument('--tolerance',type=float,required=True,help='maximum error in degrees')
    parser.add_argument('--hidden',action='append',nargs=2,type=int,default=[],
                        metavar=('FIRST','LAST'),help='withhold torso for an occlusion (repeatable)')
    p = parser.parse_args()
    phase = dict(first=p.phase[0],last=p.phase[1],angle_deg=p.angle,tolerance_deg=p.tolerance)
    try:
        report = screen(p.video,p.model,phase,p.hidden)
    except (ImportError,OSError,ValueError,TypeError,LookupError,OverflowError,
            AttributeError,RuntimeError,subprocess.SubprocessError) as exc:
        print(json.dumps(dict(status='UNAVAILABLE',reason=str(exc))))
        return 2
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    return 0 if report['status']=='NO_FLAGS' else 1


if __name__=='__main__':
    sys.exit(main())
