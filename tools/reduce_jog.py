"""Reduce one pinned CC0 GLB to a 48-phase motion guide. No download or glTF execution."""
import hashlib
import json
import struct
import sys
import numpy as np
from pathlib import Path

GLB_SHA256 = 'f0c256c391a014cac5f88e0eef32d846a238697b66910621824af53c74161d90'


def decode(data):
    # This small reader is only for the named, tightly packed float32 animation.
    # Do not assume arbitrary GLB buffers share its layout or sampling grid.
    if hashlib.sha256(data).hexdigest() != GLB_SHA256:
        raise ValueError('Expected the v1.0 Run_jog_forwards.glb file.')
    n = struct.unpack_from('<I',data,12)[0]
    scene = json.loads(data[20:20+n])
    anim = scene['animations'][0]
    def get(k):
        a = scene['accessors'][k]
        view = scene['bufferViews'][a['bufferView']]
        array = np.frombuffer(data, dtype='<f4', count=view['byteLength']//4,
                              offset=28+n+view['byteOffset'])
        return array.reshape(a['count'], -1).astype(float)
    tracks = {}
    for c in anim['channels']:
        target = c['target']
        sampler = anim['samplers'][c['sampler']]
        times = get(sampler['input'])[:,0]
        if not np.allclose(times, np.arange(27)/30):
            raise ValueError('Unexpected sample times.')
        tracks[target['node'],target['path']] = get(sampler['output'])
    frames = []
    for f in range(len(next(iter(tracks.values())))):
        points = {}
        def visit(idx, world):
            node = scene['nodes'][idx]
            def at(name, default):
                return tracks[idx,name][f] if (idx,name) in tracks else node.get(name, default)
            x,y,z,w = at('rotation',[0,0,0,1])
            matrix = np.eye(4)
            matrix[:3, :3] = np.array([
                [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]) * at('scale',[1,1,1])
            matrix[:3, 3] = at('translation',[0,0,0])
            current = world @ matrix
            points[node['name']] = current[:3,3]
            for child in node.get('children',[]):
                visit(child,current)
        for idx in scene['scenes'][scene['scene']]['nodes']:
            visit(idx,np.eye(4))
        frames.append(points)
    return frames

def reduce_clip(data):
    # Exclude the closing key. Keep low periodic components rather than
    # importing the source skeleton's limb lengths or hard changes of direction.
    poses = decode(data)[:-1]
    def channel(trace, harmonics):
        # Evaluate the retained Fourier terms on the target grid, not doubled frames.
        f = np.arange(48)/48 + .5
        v = np.zeros(48)
        for h in harmonics:
            c = np.sum(trace*np.exp(-2j*np.pi*h*np.arange(26)/26))
            v += (c*np.exp(2j*np.pi*h*f)).real
        return v/max(abs(v))

    def depth(joint):
        return np.array([q[joint+'_r'][2]-q[joint+'_l'][2] for q in poses])

    def lift():
        return np.array([q['pelvis'][1] for q in poses])

    return np.stack([channel(lift(), [2,4]), channel(depth('upperarm'), [1,3]),
                     channel(depth('lowerarm'), [1,3]), channel(depth('calf'), [1,3])], axis=1)


def text(data):
    rows = reduce_clip(data)
    lines = ['  ['+', '.join(f'{v: .6f}' for v in row)+']' for row in rows]
    return '[\n'+',\n'.join(lines)+'\n]\n'


if __name__ == '__main__':
    sys.stdout.write(text(Path(sys.argv[1]).read_bytes()))
