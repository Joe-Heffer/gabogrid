"""Rigged low-poly characters from a joint graph.

A skeleton is {joint: (pos, radius, parent)}. Every joint except "root" makes a bone
from its parent to itself, NAMED AFTER THE JOINT (bone "thigh.L" = hip -> knee).
Joints ending in ".L" (+X side) are mirrored to ".R" automatically.
radius: float or (rx, ry). Blender's Skin modifier turns the graph into a closed
mesh; weights = nearest bone segments; result = Rig(mesh, arm, bones, kind).

The model faces -Y (front), stands on z=0, height in metres.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from . import color as _c
from .ops import apply_mods, join
from .scene import link
from .shapes import ball, box


class Rig:
    def __init__(self, mesh, arm, bones, kind):
        self.mesh, self.arm, self.bones, self.kind = mesh, arm, bones, kind

    def joint(self, bone):
        """World position of a bone's tail (the joint it is named after)."""
        return Vector(self.bones[bone][1])

    def __iter__(self):
        return iter([self.arm, self.mesh])


HUMANOID = {
    "root": ((0, 0, 0.95), (0.13, 0.10), None),
    "spine": ((0, 0, 1.17), (0.14, 0.10), "root"),
    "chest": ((0, 0, 1.40), (0.17, 0.11), "spine"),
    "neck": ((0, 0, 1.50), 0.055, "chest"),
    "head": ((0, 0, 1.56), 0.05, "neck"),
    "clavicle.L": ((0.17, 0, 1.42), 0.065, "chest"),
    "upperarm.L": ((0.25, 0.0, 1.17), 0.055, "clavicle.L"),
    "forearm.L": ((0.32, -0.02, 0.95), 0.045, "upperarm.L"),
    "hand.L": ((0.34, -0.02, 0.86), 0.05, "forearm.L"),
    "pelvis.L": ((0.1, 0, 0.9), 0.085, "root"),
    "thigh.L": ((0.11, 0, 0.5), 0.07, "pelvis.L"),
    "shin.L": ((0.11, 0, 0.1), 0.055, "thigh.L"),
    "foot.L": ((0.11, -0.13, 0.05), 0.05, "shin.L"),
}
HUMANOID_COLORS = {"head": "skin", "neck": "skin", "chest": "blue", "spine": "blue",
                   "clavicle": "blue", "upperarm": "blue", "forearm": "skin", "hand": "skin",
                   "root": "navy", "pelvis": "navy", "thigh": "navy", "shin": "navy",
                   "foot": "leather"}

QUADRUPED = {
    "root": ((0, 0.30, 0.72), (0.13, 0.14), None),
    "spine": ((0, 0.0, 0.74), (0.14, 0.15), "root"),
    "chest": ((0, -0.30, 0.76), (0.15, 0.17), "spine"),
    "neck": ((0, -0.48, 0.92), 0.08, "chest"),
    "head": ((0, -0.56, 1.02), 0.06, "neck"),
    "fhip.L": ((0.1, -0.30, 0.68), 0.07, "chest"),
    "fleg.L_up": ((0.11, -0.30, 0.36), 0.045, "fhip.L"),
    "fleg.L_low": ((0.11, -0.32, 0.04), 0.04, "fleg.L_up"),
    "bhip.L": ((0.1, 0.30, 0.66), 0.08, "root"),
    "bleg.L_up": ((0.11, 0.36, 0.38), 0.05, "bhip.L"),
    "bleg.L_low": ((0.11, 0.30, 0.04), 0.04, "bleg.L_up"),
    "tail": ((0, 0.72, 0.62), 0.04, "root"),
}
QUADRUPED_COLORS = {"*": "wood", "head": "wood_light", "tail": "wood_dark"}


def mirror_joints(joints):
    out = dict(joints)
    for k, (p, r, par) in joints.items():
        if k.endswith(".L") or ".L_" in k:
            rk = k.replace(".L", ".R")
            rpar = par.replace(".L", ".R") if par else par
            out[rk] = ((-p[0], p[1], p[2]), r, rpar)
    return out


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length


def _base(name):
    return name.split(".")[0]


def build(joints, kind="custom", colors=None, scale=1.0, thick=1.0, smooth=False,
          name="character"):
    """Generic: skin-modifier body + armature + weights. Returns Rig."""
    J = mirror_joints(joints)
    names = list(J)
    pos = {k: Vector(J[k][0]) * scale for k in names}
    # --- skin mesh
    me = bpy.data.meshes.new(name + "_skel")
    idx = {k: i for i, k in enumerate(names)}
    edges = [(idx[J[k][2]], idx[k]) for k in names if J[k][2]]
    me.from_pydata([pos[k] for k in names], edges, [])
    sk = link(bpy.data.objects.new(name + "_skel", me))
    mod = sk.modifiers.new("skin", "SKIN")
    mod.branch_smoothing = 0.3
    mod.use_smooth_shade = False
    for k in names:
        r = J[k][1]
        r = (r, r) if isinstance(r, (int, float)) else r
        sv = me.skin_vertices[0].data[idx[k]]
        sv.radius = (r[0] * scale * thick, r[1] * scale * thick)
        sv.use_root = (k == "root")
    if smooth:
        sub = sk.modifiers.new("sub", "SUBSURF")
        sub.levels = sub.render_levels = 1
    apply_mods(sk)
    bm = bmesh.new()
    bm.from_mesh(sk.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(sk.data)
    bm.free()
    body = sk
    body.name = body.data.name = name
    # ground it
    minz = min(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:
        v.co.z -= minz
    for k in pos:
        pos[k].z -= minz
    # --- armature
    ad = bpy.data.armatures.new(name + "_rig")
    arm = link(bpy.data.objects.new(name + "_rig", ad))
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = {}
    eb = ad.edit_bones.new("root")
    eb.head = pos["root"] - Vector((0, 0, 0.12 * scale))
    eb.tail = pos["root"]
    bones["root"] = (tuple(eb.head), tuple(eb.tail))
    for k in names:  # parents precede children in a dict built top-down
        par = J[k][2]
        if not par:
            continue
        b = ad.edit_bones.new(k)
        b.head, b.tail = pos[par], pos[k]
        if (b.tail - b.head).length < 1e-4:
            b.tail = b.head + Vector((0, 0, 0.02))
        bones[k] = (tuple(b.head), tuple(b.tail))
    for k in names:
        par = J[k][2]
        if par and k in ad.edit_bones:
            ad.edit_bones[k].parent = ad.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    # --- weights (nearest bone segments, blended near joints)
    segs = {k: (Vector(h), Vector(t)) for k, (h, t) in bones.items() if k != "root"}
    groups = {k: body.vertex_groups.new(name=k) for k in segs}
    for v in body.data.vertices:
        ds = sorted((_seg_dist(v.co, a, b), k) for k, (a, b) in segs.items())
        (d1, k1), (d2, k2) = ds[0], ds[1]
        if d2 < d1 * 1.35:
            w1, w2 = 1 / (d1 + 1e-4) ** 4, 1 / (d2 + 1e-4) ** 4
            groups[k1].add([v.index], w1 / (w1 + w2), "REPLACE")
            groups[k2].add([v.index], w2 / (w1 + w2), "REPLACE")
        else:
            groups[k1].add([v.index], 1.0, "REPLACE")
    body.parent = arm
    am = body.modifiers.new("armature", "ARMATURE")
    am.object = arm
    # --- colours by dominant bone
    cols = colors or {}
    default = cols.get("*", "grey")

    def face_col(ctr, n, i):
        k = min(segs, key=lambda b: _seg_dist(ctr, *segs[b]))
        return cols.get(k, cols.get(_base(k), default))
    _c.paint_faces(body, face_col)
    return Rig(body, arm, bones, kind)


def attach(rig, obj, bone):
    """Glue a mesh (hat, sword, eyes...) rigidly to a bone and merge it into the body."""
    for o in (obj if isinstance(obj, (list, tuple)) else [obj]):
        _c.setup(o)
        g = o.vertex_groups.new(name=bone)
        g.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        join(rig.mesh, o)
    return rig


def humanoid(height=1.8, head=1.0, thick=1.0, width=1.0, colors=None, head_shape="box",
             smooth=False, name="humanoid"):
    """Human-ish rig (bones: root spine chest neck head clavicle/upperarm/forearm/hand.L/R
    pelvis/thigh/shin/foot.L/R). head: size multiplier. head_shape: box | ball | none."""
    s = height / 1.8
    J = {k: (v[0], v[1], v[2]) for k, v in HUMANOID.items()}
    for k in ("root", "spine", "chest"):
        p, r, par = J[k]
        r = (r[0] * width, r[1])
        J[k] = (p, r, par)
    for k in ("clavicle.L", "upperarm.L", "forearm.L", "hand.L"):
        p, r, par = J[k]
        J[k] = ((p[0] * width, p[1], p[2]), r, par)
    cols = dict(HUMANOID_COLORS, **(colors or {}))
    rig = build(J, "humanoid", cols, scale=s, thick=thick, smooth=smooth, name=name)
    if head_shape != "none":
        hc = rig.joint("neck")
        hs = 0.13 * s * head
        c = cols.get("head", "skin")
        if head_shape == "ball":
            h = ball(hs * 1.05, at=hc + Vector((0, 0, hs * 0.9)), sub=2, color=c)
        else:
            h = box((hs * 1.7, hs * 1.6, hs * 1.8), at=hc + Vector((0, 0, hs * 0.05)), color=c,
                    bevel=hs * 0.12)
        attach(rig, h, "head")
    return rig


def quadruped(length=1.0, height=1.0, thick=1.0, colors=None, head_shape="box", name="quadruped"):
    """Four-legged rig (bones: root spine chest neck head tail fhip/fleg.L_up/fleg.L_low,
    bhip/bleg.L_up/bleg.L_low and .R). Faces -Y."""
    J = {}
    for k, (p, r, par) in QUADRUPED.items():
        J[k] = ((p[0], p[1] * length, p[2] * height if p[2] > 0.3 else p[2]), r, par)
    cols = dict(QUADRUPED_COLORS, **(colors or {}))
    rig = build(J, "quadruped", cols, thick=thick, name=name)
    if head_shape != "none":
        hc = rig.joint("head")
        c = cols.get("head", cols.get("*", "grey"))
        h = box((0.2 * thick, 0.24, 0.18 * thick), at=hc + Vector((0, -0.06, -0.07)), color=c,
                bevel=0.03)
        attach(rig, h, "head")
    return rig
