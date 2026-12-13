# g3d API (signatures)

Colours: PALETTE name | "#rrggbb" | (r,g,b) sRGB 0-1. A 4-tuple is treated as LINEAR RGBA (internal).

## shapes (all return a new mesh object, transforms baked)
- `box(size=(1,1,1)|float, at=(0,0,0), rot=(0,0,0), color="grey", bevel=0.0, name=None)` — sits on `at`
- `cyl(r=.5, h=1, n=8, at, rot, r2=None, color, caps=True, name)` — r2 = top radius, 0 → cone
- `cone(r=.5, h=1, n=8, at, rot, color, name)`
- `ball(r=.5, at, sub=2, scale=(1,1,1), rot, color, uv=None, name)` — sub 1/2/3 = 20/80/320 tris; uv=(seg, rings)
- `lathe(profile=[(r, z), ...], n=12, at, rot, color, name)` — revolve around Z; r=0 → pointed end
- `prism(points=[(x, z), ...], depth=.1, at, rot, color, name)` — front-view outline extruded along Y (centred)
- `tube(points=[(x,y,z), ...], r=.1 | [r per point], n=6, color, caps=True, name)`
- `grid(size=(w,d), divs=(nx,ny), at, rot, color, name)` — flat plane centred on `at`

## ops
- `join(*objs, name=None)` → first object
- `move(o, at, rot, scale, pivot=(0,0,0))` — transform geometry in place
- `copy(o, at, rot, scale, pivot)` → new object
- `array(o, count, offset=(1,0,0), rot=(0,0,0))` → joined
- `radial(o, count, axis_pivot=(0,0,0))` → joined copies around Z
- `mirror(o, axis="X", merge=0.001)` — across world plane through 0
- `boolean(o, cutter, op="DIFFERENCE"|"UNION"|"INTERSECT", keep=False)`
- `bevel(o, width=.02, segments=1)`, `subdivide(o, cuts=1, smooth=0)`
- `jitter(o, amount=.05, seed=0, axes=(1,1,1))` — faceted organic look
- `bend(o, fn)` — fn(Vector) -> Vector per vertex (taper, twist, droop)
- `decimate(o, ratio=.5, tris=None)`, `tri_count(o)`, `flat(o)`, `smooth(o, angle=35)`
- `paint(o, color, vary_amt=0, seed=0)`, `paint_faces(o, fn(center, normal, index) -> color|None)`
- `vary(color, amount, rnd)`, `mix(c1, c2, t)`, `rgb(c)` → linear RGBA
- `bounds(objs)` → (lo Vector, hi Vector)
- `scatter(make(i, rnd) -> obj, n, area=(w,d), seed, min_dist, at, rot_z=True, scale=(.8,1.2), height=fn(x,y))` → list
- `rng(seed)` → random.Random

## nature (seeded, one joined object on z=0)
`rock(size, seed, sub=2, flat=.6, color, rough=.18)`, `pine(height=4, tiers=3, seed, color, trunk, sides=7)`,
`round_tree(height=3.5, seed, color, trunk, blobs=3)`, `bush(size=.8, seed, color, blobs=3)`,
`grass(size=.4, seed, blades=5, color)`, `mushroom(size=.3, seed, cap, stem)`

## terrain — see terrain.md
## character / anim — see characters.md

## build.py contract
```python
from g3d import *
META = dict(category="prop", size=(None, None, 1.0), budget=None, ground=True)
def build(seed=0):
    ...
    return obj | [objs] | rig
```
Object custom props (`o["spawns"] = [[x,y,z], ...]`) export as glTF extras → three.js `userData`
(Blender (x,y,z) = three (x, z, -y)).
