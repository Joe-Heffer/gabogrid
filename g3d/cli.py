"""Entry point run inside Blender:  blender -b --python g3d/cli.py -- <cmd> ...
Prints only lines prefixed 'G3D> ' (bin/g3d filters everything else)."""
import argparse
import glob
import importlib.util
import inspect
import json
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from g3d import color, export, render, validate  # noqa: E402
from g3d.ops import bounds, objs  # noqa: E402
from g3d.scene import reset  # noqa: E402

OUT = os.path.join(ROOT, "out")


def say(x):
    print("G3D> " + (x if isinstance(x, str) else json.dumps(x, separators=(",", ":"))), flush=True)


def load_asset(name):
    path = name if name.endswith(".py") else os.path.join(ROOT, "assets", name, "build.py")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no asset script {path}")
    spec = importlib.util.spec_from_file_location("asset_" + os.path.basename(os.path.dirname(path)), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, path


def run_build(mod, seed):
    fn = mod.build
    res = fn(seed=seed) if "seed" in inspect.signature(fn).parameters else fn()
    out = objs(res)
    if not out:
        raise ValueError("build() returned nothing — return the object(s) / Rig")
    return out


def _roots(group):
    return [o for o in group if o.parent is None or o.parent not in group]


def post(group, meta):
    for o in group:
        if o.type == "MESH":
            color.setup(o)
            if o.parent is None and o.matrix_basis != Matrix.Identity(4):
                o.data.transform(o.matrix_basis)
                o.matrix_basis = Matrix.Identity(4)
    if meta.get("ground", True) and not any(o.type == "ARMATURE" for o in group):
        lo, hi = bounds(group)
        shift(group, Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))


def shift(group, v):
    for o in _roots(group):
        if o.type == "MESH" and not o.children:
            o.data.transform(Matrix.Translation(v))
            o.data.update()
        else:
            o.location += v
    bpy.context.view_layer.update()


def has_anim(group):
    return any(o.animation_data and o.animation_data.nla_tracks for o in group)


def update_manifest(name, info):
    p = os.path.join(OUT, "manifest.json")
    m = {}
    if os.path.exists(p):
        try:
            m = json.load(open(p))
        except Exception:
            m = {}
    m[name] = info
    json.dump(m, open(p, "w"), indent=1, sort_keys=True)


def cmd_build(a, quiet=False):
    t0 = time.time()
    reset()
    mod, _ = load_asset(a.name)
    meta = dict(getattr(mod, "META", {}))
    name = os.path.basename(os.path.dirname(a.name)) if a.name.endswith(".py") else a.name
    if a.variants > 1:
        return build_variants(a, mod, meta, name, t0)
    group = run_build(mod, a.seed)
    post(group, meta)
    rep = validate.check(group, meta)
    path = export.glb(group, os.path.join(OUT, name + ".glb"), anims=has_anim(group))
    info = export.summary(path)
    res = {"ok": True, "name": name, **rep, **info, "glb": os.path.relpath(path, ROOT)}
    if a.ship:
        res.update(export.ship(path, os.path.join(OUT, "ship", name + ".glb")))
    if not a.no_render:
        png = os.path.join(OUT, name + (f"-{a.anim}{a.frame}" if a.anim else "") + ".png")
        res["grid_m"] = render.sheet(group, png, tile=a.tile, frame=a.frame, anim=a.anim,
                                     views=a.views.split(",") if a.views else
                                     ("front", "right", "top", "three_q"))
        res["png"] = os.path.relpath(png, ROOT)
    update_manifest(name, {"category": meta.get("category", "prop"), "tris": rep["tris"],
                           "kb": info["kb"], "anims": info["anims"], "seed": a.seed,
                           "t": int(time.time())})
    res["sec"] = round(time.time() - t0, 1)
    if not res["warn"]:
        del res["warn"]
    if not quiet:
        say(res)
    return res


def build_variants(a, mod, meta, name, t0):
    groups, x = [], 0.0
    for i in range(a.variants):
        seed = a.seed + i
        before = set(bpy.data.objects)
        group = run_build(mod, seed)
        group += [o for o in bpy.data.objects if o not in before and o not in group and
                  any(o in g.children_recursive for g in group)]
        post(group, meta)
        p = export.glb(group, os.path.join(OUT, f"{name}-{seed}.glb"), anims=has_anim(group))
        rep = validate.check(group, meta)
        lo, hi = bounds(group)
        shift(group, Vector((x - lo.x, 0, 0)))
        x += (hi.x - lo.x) * 1.25 + 0.1
        groups.append({"seed": seed, "tris": rep["tris"], "dims": rep["dims"],
                       "glb": os.path.relpath(p, ROOT), **({"warn": rep["warn"]} if rep["warn"] else {})})
    allobj = [o for o in bpy.data.objects if o.type in ("MESH", "ARMATURE")]
    png = os.path.join(OUT, name + "-variants.png")
    n = a.variants
    render.sheet(allobj, png, views=("three_q", "front"), tile=a.tile // 2 + 64,
                 tile_w=min(1536, (a.tile // 2 + 64) * n) // 1, cols=1)
    say({"ok": True, "name": name, "variants": groups, "png": os.path.relpath(png, ROOT),
         "note": "png rows: 3/4 view, front view; left->right = seed order",
         "sec": round(time.time() - t0, 1)})


def cmd_test(a):
    names = sorted(os.path.basename(os.path.dirname(p))
                   for p in glob.glob(os.path.join(ROOT, "assets", "*", "build.py")))
    fails = 0
    for n in names:
        a.name = n
        try:
            r = cmd_build(a, quiet=True)
            ok = os.path.exists(os.path.join(ROOT, r["glb"]))
            w = r.get("warn", [])
            say(f"{'ok  ' if ok else 'FAIL'} {n}: {r['tris']}/{r['budget']} tris {r['kb']}kb"
                f" anims={r['anims']}" + (f" WARN {w}" if w else ""))
            fails += not ok
        except Exception as e:
            fails += 1
            say(f"FAIL {n}: {short_tb(e)}")
    say(f"{len(names) - fails}/{len(names)} passed")
    return fails


def cmd_inspect(a):
    reset()
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(a.name))
    group = [o for o in bpy.data.objects if o.type in ("MESH", "ARMATURE")]
    rep = validate.check(group, {"category": a.category})
    info = export.summary(os.path.abspath(a.name))
    stem = os.path.splitext(os.path.basename(a.name))[0]
    png = os.path.join(OUT, f"inspect-{stem}.png")
    res = {"ok": True, **rep, **info}
    if not a.no_render:
        res["grid_m"] = render.sheet(group, png, tile=a.tile)
        res["png"] = os.path.relpath(png, ROOT)
    say(res)


def short_tb(e):
    tb = traceback.extract_tb(e.__traceback__)
    frames = [f for f in tb if "/assets/" in f.filename or "/g3d/" in f.filename][-3:]
    where = " <- ".join(f"{os.path.relpath(f.filename, ROOT)}:{f.lineno} {f.line}" for f in reversed(frames))
    return f"{type(e).__name__}: {e} @ {where}"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="g3d")
    sub = p.add_subparsers(dest="cmd", required=True)
    for c in ("build", "test", "inspect"):
        s = sub.add_parser(c)
        if c != "test":
            s.add_argument("name")
        s.add_argument("--seed", type=int, default=0)
        s.add_argument("--variants", type=int, default=1)
        s.add_argument("--ship", action="store_true")
        s.add_argument("--no-render", action="store_true")
        s.add_argument("--tile", type=int, default=384)
        s.add_argument("--frame", type=int, default=0)
        s.add_argument("--views", default="")
        s.add_argument("--anim", default=None, help="pose this animation at --frame in the render")
        s.add_argument("--category", default="prop")
    a = p.parse_args(argv)
    try:
        if a.cmd == "build":
            cmd_build(a)
        elif a.cmd == "test":
            sys.exit(1 if cmd_test(a) else 0)
        elif a.cmd == "inspect":
            cmd_inspect(a)
    except SystemExit:
        raise
    except Exception as e:
        say({"ok": False, "error": short_tb(e)})
        sys.exit(1)


main()
