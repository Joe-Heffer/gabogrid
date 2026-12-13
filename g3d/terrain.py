"""Low-poly terrain: noise heightfield -> faceted triangle mesh coloured by height/slope.

hf = heightfield(res=48, seed=1, island=True)      # 2D numpy array, values ~0..1
t  = mesh(hf, size=40, height=8)                  # one object, centred, z=0 is sea level
w  = water(size=40, level=0.12*8)                 # optional
pts = points(hf, size=40, height=8, n=30, seed=1, zmin=1.5, max_slope=0.5)
     -> [(x, y, z), ...] for scatter (drop trees) or t["scatter_trees"] = pts (glTF extras)
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

from . import color as _c
from .scene import new_mesh_object

BANDS = [  # (max normalised height, colour) — first match wins
    (0.10, "sand"), (0.45, "grass"), (0.70, "grass_dark"), (0.86, "stone"), (9, "snow")]


def heightfield(res=48, seed=0, scale=2.5, octaves=5, ridged=0.0, island=0.0, terrace=0,
                warp=0.0, power=1.2):
    """(res+1)x(res+1) array in ~[0,1].
    scale: features across the map; ridged 0..1 blends in sharp ridges; island 0..1 sinks
    the edges into the sea; terrace N quantises into N steps; power>1 flattens lowlands."""
    noise.seed_set(seed)
    off = Vector((seed * 13.17 % 97, seed * 7.31 % 89, 0))
    n = res + 1
    hf = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        for i in range(n):
            p = Vector((i / res * scale, j / res * scale, 0)) + off
            if warp:
                p += Vector((noise.noise(p * 0.7 + Vector((5.2, 1.3, 0))),
                             noise.noise(p * 0.7 + Vector((1.7, 9.2, 0))), 0)) * warp
            h = noise.fractal(p, 1.0, 2.0, octaves, noise_basis="PERLIN_ORIGINAL")
            if ridged:
                rv = noise.ridged_multi_fractal(p * 0.8, 1.0, 2.0, octaves, 1.0, 2.0,
                                                noise_basis="PERLIN_ORIGINAL")
                h = h * (1 - ridged) + (rv - 0.5) * ridged
            hf[j, i] = h
    hf = (hf - hf.min()) / max(hf.max() - hf.min(), 1e-9)
    if island:
        y, x = np.mgrid[0:n, 0:n] / res * 2 - 1
        d = np.clip(np.sqrt(x * x + y * y), 0, 1)
        fall = 1 - d ** 2
        hf = hf * (1 - island) + hf * fall * island - island * 0.25 * d ** 3
        hf = (hf - hf.min()) / max(hf.max() - hf.min(), 1e-9)
    hf = hf ** power
    if terrace:
        hf = np.round(hf * terrace) / terrace * 0.7 + hf * 0.3
    return hf


def mesh(hf, size=40.0, height=8.0, bands=None, sea=0.1, vary=0.06, seed=0, skirt=True,
         name="terrain", rock_slope=0.62):
    """Faceted terrain mesh centred on the origin; z = (h - sea) * height so sea level = 0.
    Faces coloured by bands (normalised height) and steepness (rock_slope = normal.z below
    which a face becomes stone). skirt adds side walls + bottom so tiles look solid."""
    bands = bands or BANDS
    n = hf.shape[0]
    res = n - 1
    step = size / res
    zs = (hf - sea) * height
    verts = [((i * step - size / 2), (j * step - size / 2), float(zs[j, i]))
             for j in range(n) for i in range(n)]
    faces = []
    for j in range(res):
        for i in range(res):
            a, b = j * n + i, j * n + i + 1
            c, d = (j + 1) * n + i + 1, (j + 1) * n + i
            if (i + j) % 2:
                faces += [(a, b, c), (a, c, d)]
            else:
                faces += [(a, b, d), (b, c, d)]
    if skirt:
        base = float(zs.min()) - height * 0.08
        ring = ([j * 0 + i for i in range(n)] + [i * n + res for i in range(1, n)] +
                [res * n + i for i in range(res - 1, -1, -1)] + [i * n for i in range(res - 1, 0, -1)])
        start = len(verts)
        for k in ring:
            x, y, _ = verts[k]
            verts.append((x, y, base))
        m = len(ring)
        for k in range(m):
            k2 = (k + 1) % m
            faces.append((ring[k2], ring[k], start + k, ))
            faces.append((ring[k2], start + k, start + k2))
        faces.append(tuple(start + k for k in range(m - 1, -1, -1)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = new_mesh_object(name, me)
    rnd = random.Random(seed)
    lo = -sea * height

    def col(ctr, nrm, idx):
        if nrm.z < 0.2:
            return _c.vary("dirt", vary, rnd)
        h = (ctr.z - lo) / height
        if nrm.z < rock_slope and h > bands[0][0]:
            return _c.vary("stone_dark" if h > 0.5 else "stone", vary, rnd)
        for mx, c in bands:
            if h <= mx:
                return _c.vary(c, vary, rnd)
        return _c.vary(bands[-1][1], vary, rnd)
    _c.paint_faces(obj, col)
    return obj


def water(size=40.0, level=0.0, color="water", name="water"):
    from .shapes import grid
    w = grid((size * 0.999, size * 0.999), (1, 1), at=(0, 0, level), color=color, name=name)
    w["open_ok"] = True
    return w


def sample(hf, size, height, x, y, sea=0.1):
    """Terrain z at world (x, y) — bilinear."""
    n = hf.shape[0] - 1
    fx = min(max((x + size / 2) / size * n, 0), n - 1e-6)
    fy = min(max((y + size / 2) / size * n, 0), n - 1e-6)
    i, j = int(fx), int(fy)
    tx, ty = fx - i, fy - j
    h = (hf[j, i] * (1 - tx) * (1 - ty) + hf[j, i + 1] * tx * (1 - ty) +
         hf[j + 1, i] * (1 - tx) * ty + hf[j + 1, i + 1] * tx * ty)
    return float((h - sea) * height)


def points(hf, size, height, n=30, seed=0, zmin=0.5, zmax=1e9, max_slope=0.45, min_dist=1.5,
           sea=0.1, margin=0.05):
    """Random (x, y, z) spots on the terrain satisfying height/slope limits."""
    rnd = random.Random(seed)
    out, tries = [], 0
    e = size / (hf.shape[0] - 1)
    while len(out) < n and tries < n * 200:
        tries += 1
        x = rnd.uniform(-size / 2 * (1 - margin), size / 2 * (1 - margin))
        y = rnd.uniform(-size / 2 * (1 - margin), size / 2 * (1 - margin))
        z = sample(hf, size, height, x, y, sea)
        if not (zmin <= z <= zmax):
            continue
        gx = sample(hf, size, height, x + e, y, sea) - sample(hf, size, height, x - e, y, sea)
        gy = sample(hf, size, height, x, y + e, sea) - sample(hf, size, height, x, y - e, sea)
        if math.hypot(gx, gy) / (2 * e) > max_slope:
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < min_dist ** 2 for a, b, _ in out):
            continue
        out.append((round(x, 3), round(y, 3), round(z, 3)))
    return out


def chunks(hf, k):
    """Split a heightfield into k x k tiles that share edge rows (seamless)."""
    n = hf.shape[0] - 1
    s = n // k
    return [[hf[j * s:(j + 1) * s + 1, i * s:(i + 1) * s + 1] for i in range(k)] for j in range(k)]
