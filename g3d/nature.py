"""Seeded low-poly nature. Every function returns ONE joined object on z=0."""
import math
import random

from mathutils import Vector

from . import color as _c
from .ops import jitter, join, move
from .shapes import ball, cone, cyl, tube


def _rnd(seed):
    return seed if isinstance(seed, random.Random) else random.Random(seed)


def rock(size=1.0, seed=0, sub=2, flat=0.6, color="stone", rough=0.18):
    """Faceted boulder. flat: vertical squash (0.3 slab .. 1 round)."""
    r = _rnd(seed)
    o = ball(0.5, sub=sub, scale=(1 + r.uniform(-.2, .2), 1 + r.uniform(-.2, .2), flat),
             rot=(0, 0, r.uniform(0, 360)), color=color)
    jitter(o, rough * 0.5, seed=r.randrange(1 << 30))
    for v in o.data.vertices:  # flatten the bottom so it sits
        v.co.z = max(v.co.z, -0.12 * flat)
    move(o, scale=size)
    _c.paint(o, color, vary_amt=0.12, seed=r.randrange(1 << 30))
    return o


def pine(height=4.0, tiers=3, seed=0, color="pine", trunk="bark", sides=7):
    """Stacked-cone conifer."""
    r = _rnd(seed)
    th = height * 0.22
    parts = [cyl(height * 0.045, th + 0.1, n=5, color=trunk)]
    z, w = th, height * 0.28
    step = (height - th) / (tiers + 0.6)
    for i in range(tiers):
        h = step * 1.7
        c = cone(w * (1 - i / (tiers + 1.5)) * r.uniform(0.9, 1.1), h, n=sides,
                 at=(0, 0, z), rot=(0, 0, r.uniform(0, 360)), color=color)
        jitter(c, height * 0.015, seed=r.randrange(1 << 30), axes=(1, 1, 0.3))
        _c.paint(c, color, vary_amt=0.1, seed=r.randrange(1 << 30))
        parts.append(c)
        z += step
    return join(*parts, name="pine")


def round_tree(height=3.5, seed=0, color="leaf", trunk="bark", blobs=3):
    """Deciduous tree: trunk + cluster of faceted canopy balls."""
    r = _rnd(seed)
    ch = height * 0.5
    lean = Vector((r.uniform(-.1, .1), r.uniform(-.1, .1), 1)).normalized()
    top = lean * ch
    parts = [tube([(0, 0, 0), top * 0.5, top], r=[height * .06, height * .045, height * .035],
                  n=5, color=trunk)]
    cr = height * 0.28
    for i in range(blobs):
        a = 2 * math.pi * i / blobs + r.uniform(-.5, .5)
        off = Vector((math.cos(a), math.sin(a), 0)) * cr * (0.55 if i else 0) + \
            Vector((0, 0, cr * (0.5 if i == 0 else r.uniform(0.0, 0.4))))
        b = ball(cr * (1.0 if i == 0 else r.uniform(0.65, 0.85)), at=top + off, sub=2,
                 color=color)
        jitter(b, cr * 0.12, seed=r.randrange(1 << 30))
        _c.paint(b, color, vary_amt=0.12, seed=r.randrange(1 << 30))
        parts.append(b)
    return join(*parts, name="tree")


def bush(size=0.8, seed=0, color="leaf_light", blobs=3):
    r = _rnd(seed)
    parts = []
    for i in range(blobs):
        a = 2 * math.pi * i / blobs + r.uniform(-.4, .4)
        b = ball(size * r.uniform(.35, .5), sub=2,
                 at=(math.cos(a) * size * .3, math.sin(a) * size * .3, size * .3),
                 scale=(1, 1, .8), color=color)
        jitter(b, size * .05, seed=r.randrange(1 << 30))
        _c.paint(b, color, vary_amt=0.12, seed=r.randrange(1 << 30))
        parts.append(b)
    return join(*parts, name="bush")


def grass(size=0.4, seed=0, blades=5, color="grass"):
    """Clump of thin 3-sided spikes (cheap: ~4 tris per blade)."""
    r = _rnd(seed)
    parts = []
    for i in range(blades):
        h = size * r.uniform(.6, 1.1)
        b = cone(size * .05, h, n=3, at=(r.uniform(-.3, .3) * size, r.uniform(-.3, .3) * size, 0),
                 rot=(r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 360)),
                 color=_c.vary(color, .12, r))
        parts.append(b)
    o = join(*parts, name="grass")
    o["open_ok"] = True
    return o


def mushroom(size=0.3, seed=0, cap="red", stem="white"):
    r = _rnd(seed)
    st = cyl(size * .12, size * .6, n=6, r2=size * .09, color=stem)
    cp = cyl(size * .4, size * .25, n=8, r2=size * .08, at=(0, 0, size * .55),
             rot=(r.uniform(-8, 8), r.uniform(-8, 8), 0), color=cap)
    return join(st, cp, name="mushroom")
