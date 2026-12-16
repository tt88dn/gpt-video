"""Screen one human shot with a local MediaPipe model. No network or tracking across cuts."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from lab.posture.human import screen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('--model',type=Path,help='Local Pose Landmarker Lite float16 v1 task')
    parser.add_argument('--frames',type=int,help='Only the first N frames')
    p = parser.parse_args()
    try:
        report = screen(p.video,p.model,p.frames)
    except (ImportError, OSError, ValueError, TypeError, LookupError, OverflowError,
            AttributeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(json.dumps({'status':'UNAVAILABLE','reason':str(exc)}))
        return 2
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    return 0 if report['status'] == 'NO_FLAGS' else 1


if __name__ == '__main__':
    sys.exit(main())
