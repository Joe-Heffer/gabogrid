---
name: 3d-asset
description: Make or edit low-poly 3D game assets (props, trees, rocks, terrain, rigged+animated characters/creatures) as GLB for three.js, using the repo's headless-Blender toolkit (bin/g3d + g3d library). Use for any request to model, generate, tweak, rig, animate, validate or render a 3D model in this repo.
---

# 3D assets with g3d

Every asset is a short Python script `assets/<name>/build.py` (source of truth). One command
builds → validates → exports `out/<name>.glb` → renders a contact sheet `out/<name>.png`,
and prints ONE JSON line. Never open Blender's GUI; never hand-edit GLBs.

## Loop (aim for ≤3 iterations)
1. `bin/g3d new NAME CATEGORY` (or copy the closest example in `assets/`).
2. Write `build(seed=0)` with the `g3d` API; return the object(s) or a Rig.
3. `bin/g3d build NAME` → read JSON. Fix any `error` (traceback points at your line).
4. Read `out/NAME.png` ONCE per iteration. 2×2 sheet: **front | right(+X side) / top | 3/4**.
   Floor checker squares = `grid_m` metres. Then fix `warn`s and visual problems.
5. Characters: check an animation with `--anim walk --frame 6`.
6. Finish with `bin/g3d test` (all assets still build).

Flags: `--seed N`, `--variants K` (one sheet comparing seeds; writes `NAME-<seed>.glb`),
`--no-render` (fast check), `--views front,three_q`, `--tile 256` (cheaper image),
`--ship` (meshopt-compressed `out/ship/`, needs npx). `bin/g3d inspect file.glb` checks
any external GLB. `bin/g3d serve` → three.js viewer at `/viewer/?a=NAME` (for the user).

## Rules
- Units metres; +Z up; model FRONT faces **-Y**; its left side is +X. Export converts to glTF Y-up (+Z forward).
- Primitives **grow from `at`** along +Z (box/cyl/cone/lathe sit on `at`); `ball` is centred. `rot` is degrees XYZ about `at`.
- All transforms are baked: objects stay identity, so `join`/`mirror`/`boolean` just work.
- Colour = per-face vertex colours on ONE shared material; use PALETTE names
  (`wood stone metal iron gold leaf pine grass sand skin red blue cloth leather …`), `#hex`, or sRGB tuples.
  Low-poly look: `paint(o, c, vary_amt=0.08)` + `jitter` for organic parts; flat shading is default.
- Budgets (tris): prop 500, large_prop 1500, tree 800, plant 300, character/creature 3000,
  building 3000, terrain 8000, scene 30000. Override with `META["budget"]`.
- `META = dict(category=..., size=(w, d, h) or None per axis, ground=True)`; `size` adds a sanity warning.
  The build is auto-centred on x/y and dropped onto z=0 (except rigs, or `ground=False`).
- Prefer few, chunky shapes and strong silhouettes over detail; exaggerate proportions.
- Overlapping closed parts are fine (no booleans needed). Avoid zero-thickness faces except on `plant`/`terrain`.

## API (from g3d import *)
Full signatures: `reference/api.md`. Recipes: `reference/characters.md`, `reference/terrain.md`.
- Shapes: `box(size, at, rot, color, bevel)`, `cyl(r, h, n, at, rot, r2)`, `cone`, `ball(r, at, sub=2, scale)`,
  `lathe([(r,z)...], n)`, `prism([(x,z)...], depth)` (front-view outline), `tube(points, r|[r...], n)`, `grid`.
- Ops: `join(*objs, name)`, `move(o, at, rot, scale, pivot)`, `copy`, `array(o, n, offset)`, `radial(o, n)`,
  `mirror(o, "X")`, `boolean(o, cutter, "DIFFERENCE")`, `bevel`, `jitter(o, amt, seed)`, `bend(o, fn)`,
  `subdivide`, `decimate(o, ratio|tris=)`, `paint`, `paint_faces(o, fn(center, normal, i))`, `scatter`, `rng(seed)`.
- `nature.rock/pine/round_tree/bush/grass/mushroom(seed=…)`.
- `terrain.heightfield → terrain.mesh, water, points, sample, chunks`.
- `character.humanoid/quadruped/build(joints)`, `character.attach(rig, objs, bone)`, `rig.joint(bone)`;
  `anim.idle/walk/attack(rig)`, `anim.hop/spin(obj)`, `anim.cycle(target, name, frames, pose)`.
