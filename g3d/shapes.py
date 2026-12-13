"""Low-poly primitives. All transforms are baked into the mesh (objects keep an
identity transform), so join/mirror/boolean never surprise.

Placement rule: box/cyl/cone/lathe/prism/tube GROW FROM `at` along local +Z
(box & cyl sit on `at`), then `rot` (degrees XYZ) rotates them about `at`.
ball() is centred on `at`. Blender axes: +Z up, -Y is the model's FRONT, +X its left side.
"""
import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from . import color as _c
from .scene import new_mesh_object

_count = [0]


def _name(n, base):
    if n:
        return n
    _count[0] += 1
    return f"{base}{_count[0]}"


def matrix(at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    if isinstance(scale, (int, float)):
        scale = (scale,) * 3
    r = Euler(tuple(math.radians(a) for a in rot), "XYZ").to_matrix().to_4x4()
    s = Matrix.Diagonal((*scale, 1))
    return Matrix.Translation(at) @ r @ s


def from_bmesh(bm, name, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), color="grey"):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.transform(matrix(at, rot, scale))
    if isinstance(scale, tuple) and sum(1 for s in scale if s < 0) % 2:
        me.flip_normals()
    obj = new_mesh_object(name, me)
    _c.paint(obj, color)
    return obj


def box(size=(1, 1, 1), at=(0, 0, 0), rot=(0, 0, 0), color="grey", bevel=0.0, name=None):
    """Box sitting on `at`. size=(x width, y depth, z height) or a float."""
    if isinstance(size, (int, float)):
        size = (size,) * 3
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, size[2] / 2), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
    return from_bmesh(bm, _name(name, "box"), at, rot, color=color)


def cyl(r=0.5, h=1.0, n=8, at=(0, 0, 0), rot=(0, 0, 0), r2=None, color="grey", caps=True,
        name=None):
    """Cylinder/frustum of n sides from `at` up +Z. r2=top radius (0 => cone)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=n, radius1=r,
                          radius2=r if r2 is None else max(r2, 0.0), depth=h)
    if r2 == 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    return from_bmesh(bm, _name(name, "cyl"), at, rot, color=color)


def cone(r=0.5, h=1.0, n=8, at=(0, 0, 0), rot=(0, 0, 0), color="grey", name=None):
    return cyl(r, h, n, at, rot, r2=0, color=color, name=_name(name, "cone"))


def ball(r=0.5, at=(0, 0, 0), sub=2, scale=(1, 1, 1), rot=(0, 0, 0), color="grey", uv=None,
         name=None):
    """Icosphere (sub=1: 20 tris, 2: 80, 3: 320) centred on `at`.
    uv=(segments, rings) for a UV sphere instead."""
    bm = bmesh.new()
    if uv:
        bmesh.ops.create_uvsphere(bm, u_segments=uv[0], v_segments=uv[1], radius=r)
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=max(1, sub), radius=r)
    return from_bmesh(bm, _name(name, "ball"), at, rot, scale, color)


def lathe(profile, n=12, at=(0, 0, 0), rot=(0, 0, 0), color="grey", name=None):
    """Revolve [(radius, z), ...] (bottom to top) around Z. radius 0 => pointed end;
    open ends are capped."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n),
                                        r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[i], b[0], a[j]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    if len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(bm, _name(name, "lathe"), at, rot, color=color)


def prism(points, depth=0.1, at=(0, 0, 0), rot=(0, 0, 0), color="grey", name=None):
    """Outline drawn in the FRONT view [(x, z), ...] extruded `depth` along Y (centred).
    Good for signs, blades, leaves, gables, letters."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, -depth / 2, z)) for x, z in points]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    moved = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(bm, _name(name, "prism"), at, rot, color=color)


def tube(points, r=0.1, n=6, color="grey", caps=True, name=None):
    """Tube along a 3D polyline. r: float, or list (one radius per point) for taper."""
    pts = [Vector(p) for p in points]
    rs = r if isinstance(r, (list, tuple)) else [r] * len(pts)
    bm = bmesh.new()
    rings = []
    prev_side = None
    for k, p in enumerate(pts):
        if k == 0:
            t = pts[1] - pts[0]
        elif k == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[k + 1] - pts[k]).normalized() + (pts[k] - pts[k - 1]).normalized()
        t.normalize()
        if prev_side is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            side = t.cross(ref).normalized()
        else:
            side = (prev_side - t * prev_side.dot(t)).normalized()
        prev_side = side
        up = t.cross(side).normalized()
        rings.append([bm.verts.new(p + rs[k] * (math.cos(2 * math.pi * i / n) * side +
                                                math.sin(2 * math.pi * i / n) * up))
                      for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if caps:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(bm, _name(name, "tube"), color=color)


def grid(size=(1, 1), divs=(1, 1), at=(0, 0, 0), rot=(0, 0, 0), color="grey", name=None):
    """Flat plane on XY centred on `at`."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=divs[0], y_segments=divs[1], size=0.5)
    bmesh.ops.scale(bm, vec=(size[0], size[1], 1), verts=bm.verts)
    return from_bmesh(bm, _name(name, "grid"), at, rot, color=color)
