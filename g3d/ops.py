"""Mesh operations. Each takes/returns objects; geometry stays baked in world space."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import color as _c
from .shapes import matrix
from .scene import link


def objs(x):
    if x is None:
        return []
    if isinstance(x, (list, tuple)):
        out = []
        for i in x:
            out += objs(i)
        return out
    if hasattr(x, "mesh") and hasattr(x, "arm"):  # character Rig
        return [x.arm, x.mesh]
    return [x]


def _override(active, selected):
    return bpy.context.temp_override(active_object=active, object=active,
                                     selected_objects=selected,
                                     selected_editable_objects=selected)


def join(*parts, name=None):
    """Merge meshes into the first one. Returns the joined object."""
    parts = [o for o in objs(list(parts)) if o.type == "MESH"]
    if len(parts) == 1:
        o = parts[0]
    else:
        o = parts[0]
        with _override(o, parts):
            bpy.ops.object.join()
    if name:
        o.name = o.data.name = name
    return o


def apply_mods(obj):
    """Bake all modifiers into the mesh (works headless)."""
    if not obj.modifiers:
        return obj
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True,
                                         depsgraph=dg)
    old = obj.data
    obj.modifiers.clear()
    obj.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return obj


def move(obj, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), pivot=(0, 0, 0)):
    """Transform geometry about `pivot` (rot in degrees)."""
    p = Vector(pivot)
    obj.data.transform(Matrix.Translation(p) @ matrix(at, rot, scale) @ Matrix.Translation(-p))
    if isinstance(scale, tuple) and sum(1 for s in scale if s < 0) % 2:
        obj.data.flip_normals()
    obj.data.update()
    return obj


def copy(obj, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), pivot=(0, 0, 0)):
    o = obj.copy()
    o.data = obj.data.copy()
    link(o)
    return move(o, at, rot, scale, pivot)


def array(obj, count, offset=(1, 0, 0), rot=(0, 0, 0)):
    """count copies, each shifted by offset (and rotated by rot more). Joined."""
    parts = [obj]
    for i in range(1, count):
        parts.append(copy(obj, tuple(i * v for v in offset), tuple(i * a for a in rot)))
    return join(*parts)


def radial(obj, count, axis_pivot=(0, 0, 0)):
    """count copies rotated around Z through pivot. Joined."""
    parts = [obj] + [copy(obj, rot=(0, 0, 360 * i / count), pivot=axis_pivot)
                     for i in range(1, count)]
    return join(*parts)


def mirror(obj, axis="X", merge=0.001):
    """Mirror across the world plane through 0 (axis X: left<->right). Merges seam."""
    m = obj.modifiers.new("mirror", "MIRROR")
    m.use_axis = [a == axis for a in "XYZ"]
    m.use_mirror_merge = merge > 0
    m.merge_threshold = max(merge, 1e-6)
    return apply_mods(obj)


def boolean(obj, cutter, op="DIFFERENCE", keep=False):
    """op: DIFFERENCE | UNION | INTERSECT. Cutter is deleted unless keep."""
    m = obj.modifiers.new("bool", "BOOLEAN")
    m.operation = op
    m.object = cutter
    m.solver = "EXACT"
    apply_mods(obj)
    if not keep:
        bpy.data.objects.remove(cutter)
    return obj


def bevel(obj, width=0.02, segments=1):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=width, segments=segments, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def jitter(obj, amount=0.05, seed=0, axes=(1, 1, 1)):
    """Random vertex offsets — the classic faceted low-poly look for rocks/foliage."""
    rnd = random.Random(seed)
    for v in obj.data.vertices:
        v.co += Vector(tuple(rnd.uniform(-amount, amount) * a for a in axes))
    obj.data.update()
    return obj


def bend(obj, fn):
    """Arbitrary vertex function: fn(co: Vector) -> Vector."""
    for v in obj.data.vertices:
        v.co = Vector(fn(v.co.copy()))
    obj.data.update()
    return obj


def subdivide(obj, cuts=1, smooth=0.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, smooth=smooth, use_grid_fill=True)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def decimate(obj, ratio=0.5, tris=None):
    """Collapse-decimate by ratio, or to approx `tris` triangles."""
    if tris:
        ratio = min(1.0, tris / max(tri_count(obj), 1))
    if ratio >= 1:
        return obj
    m = obj.modifiers.new("dec", "DECIMATE")
    m.ratio = ratio
    return apply_mods(obj)


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def flat(obj):
    obj.data.shade_flat()
    return obj


def smooth(obj, angle=35):
    obj.data.shade_auto_smooth(angle=math.radians(angle)) if hasattr(obj.data, "shade_auto_smooth") \
        else obj.data.shade_smooth()
    return obj


def bounds(objects):
    """(min Vector, max Vector) of world-space bbox over objects."""
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs(objects):
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def scatter(make, n, area=(10, 10), seed=0, min_dist=0.0, at=(0, 0, 0), rot_z=True,
            scale=(0.8, 1.2), height=None):
    """Place n objects from make(i, rnd) in a rectangle centred on `at`.
    height(x, y) -> z optionally drops them onto terrain. Returns list (not joined)."""
    rnd = random.Random(seed)
    placed, out = [], []
    tries = 0
    while len(out) < n and tries < n * 50:
        tries += 1
        x = at[0] + rnd.uniform(-area[0] / 2, area[0] / 2)
        y = at[1] + rnd.uniform(-area[1] / 2, area[1] / 2)
        if min_dist and any((x - px) ** 2 + (y - py) ** 2 < min_dist ** 2 for px, py in placed):
            continue
        placed.append((x, y))
        o = make(len(out), rnd)
        s = rnd.uniform(*scale)
        z = height(x, y) if height else at[2]
        move(o, at=(x, y, z), rot=(0, 0, rnd.uniform(0, 360) if rot_z else 0), scale=s)
        out.append(o)
    return out


def recolor(obj, fn):
    return _c.paint_faces(obj, fn)
