"""Tiny vector layer. Coordinates refer to final pixels, not the oversampled raster."""
from math import cos, sin, tau
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

SS = 2


def ease(f, lo, hi):
    u = min(1.0, max(0.0, (f - lo) / (hi - lo)))
    return u * u * (3 - 2 * u)


def arc(x, y, w, h, a, n=56):
    c, s = cos(a), sin(a)
    return [(x + w * cos(t) * c - h * sin(t) * s,
             y + w * cos(t) * s + h * sin(t) * c)
            for t in [tau * i / n for i in range(n)]]


@lru_cache(maxsize=2)
def paper(top, base, seed):
    """Stationary, faint stock grain; not temporal noise to disguise holds."""
    h, w = 1080 * SS, 1920 * SS
    rows = np.linspace(top, base, h, dtype=np.float32)[:, None, :]
    noise = np.random.default_rng(seed).normal(0, 3, (h, w, 1)).astype('f')
    return Image.fromarray(np.clip(rows + noise, 0, 255).astype('uint8'))


class Paint:
    def __init__(self, source, origin=(0, 0), scale=1):
        self.im = source
        self.x, self.y = origin
        self.scale = scale
        self.d = ImageDraw.Draw(self.im)

    def xy(self, x, y):
        return (round(SS * (self.x + self.scale * x)),
                round(SS * (self.y + self.scale * y)))

    def oval(self, x, y, w, h, fill):
        self.d.ellipse([self.xy(x-w, y-h), self.xy(x+w, y+h)], fill)

    def dot(self, x, y, r, fill):
        self.oval(x, y, r, r, fill)

    def poly(self, points, fill):
        self.d.polygon([self.xy(*pt) for pt in points], fill)

    def line(self, points, fill, width=2):
        self.d.line([self.xy(*pt) for pt in points], fill,
                    max(1, round(SS * width * self.scale)), joint='curve')

    def box(self, x, y, width, height, r, fill):
        self.d.rounded_rectangle([self.xy(x, y), self.xy(x + width, y + height)],
                                 round(r * SS * self.scale), fill)

    def finish(self):
        return self.im.resize((1920, 1080), Image.Resampling.LANCZOS)
