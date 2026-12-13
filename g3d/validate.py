import bmesh
import bpy

from .ops import bounds, objs

BUDGETS = {"prop": 500, "large_prop": 1500, "character": 3000, "creature": 3000,
           "tree": 800, "plant": 300, "building": 3000, "terrain": 8000, "scene": 30000}
OPEN_OK = {"terrain", "scene", "plant"}


def check(objects, meta):
    cat = meta.get("category", "prop")
    budget = meta.get("budget", BUDGETS.get(cat, 1000))
    warn = []
    tris = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs(objects):
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        bm = bmesh.new()
        bm.from_mesh(me)
        ev.to_mesh_clear()
        loose = sum(1 for v in bm.verts if not v.link_faces)
        open_e = sum(1 for e in bm.edges if e.is_boundary)
        nonman = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
        degen = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
        if loose:
            warn.append(f"{o.name}: {loose} loose verts")
        if degen:
            warn.append(f"{o.name}: {degen} zero-area faces")
        if nonman:
            warn.append(f"{o.name}: {nonman} non-manifold edges (overlapping/interior faces)")
        if open_e and cat not in OPEN_OK and not o.get("open_ok"):
            warn.append(f"{o.name}: {open_e} open edges (holes)")
        elif not open_e and bm.calc_volume(signed=True) < 0:
            warn.append(f"{o.name}: normals point inward")
        bm.free()
        if "Col" not in o.data.color_attributes:
            warn.append(f"{o.name}: no vertex colours")
        if o.parent is None and not o.animation_data and any(abs(s - 1) > 1e-4 for s in o.scale):
            warn.append(f"{o.name}: unapplied scale")
    lo, hi = bounds(objects)
    dims = [round(hi[i] - lo[i], 3) for i in range(3)]
    if tris > budget:
        warn.insert(0, f"over budget: {tris}/{budget} tris (decimate or simplify)")
    exp = meta.get("size")
    if exp:
        for i, a in enumerate("xyz"):
            if exp[i] and not (0.7 * exp[i] <= dims[i] <= 1.3 * exp[i]):
                warn.append(f"size {a}={dims[i]}m, expected ~{exp[i]}m")
    return {"tris": tris, "budget": budget, "dims": dims, "warn": warn}
