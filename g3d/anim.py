"""Procedural looping animations -> named glTF animations (one NLA track each).

cycle(target, name, frames, pose) where pose(t) for t in [0,1) returns a dict:
  {bone_name: {"rot": [(world_axis, degrees), ...], "loc": (x, y, z) world offset}}
For a plain object (no armature) use key "self" with "rot"/"loc"/"scale".
World axes: "X" (model's left/right axis: pitch fwd/back), "Y" (front/back: roll), "Z" (yaw).
NEGATIVE X swings a downward-pointing limb FORWARD (toward -Y, the model's front);
+Y raises the right arm (-X side) outward, -Y raises the left arm.
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

AX = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


def _arm(target):
    return getattr(target, "arm", target)


def _push(obj, name, act, frames):
    ad = obj.animation_data
    tr = ad.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, 0, act)
    st.name = name
    ad.action = None
    return tr


def cycle(target, name, frames=24, pose=None, step=2, loop=True):
    obj = _arm(target)
    is_arm = obj.type == "ARMATURE"
    if obj.animation_data is None:
        obj.animation_data_create()
    obj.animation_data.action = None
    act = bpy.data.actions.new(name)
    obj.animation_data.action = act
    touched = set()
    fs = list(range(0, frames + 1, step))
    if fs[-1] != frames:
        fs.append(frames)
    for f in fs:
        t = f / frames  # poses must satisfy pose(0) == pose(1) to loop seamlessly
        spec = pose(t)
        for key, d in spec.items():
            if is_arm and key != "self":
                pb = obj.pose.bones[key]
                pb.rotation_mode = "QUATERNION"
                rest = (obj.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3()).normalized()
                inv = rest.inverted()
                q = Quaternion()
                for axis, deg in d.get("rot", []):
                    a = AX[axis] if isinstance(axis, str) else Vector(axis)
                    q = Quaternion(inv @ a, math.radians(deg)) @ q
                pb.rotation_quaternion = q
                pb.location = inv @ Vector(d.get("loc", (0, 0, 0)))
                pb.keyframe_insert("rotation_quaternion", frame=f, group=key)
                pb.keyframe_insert("location", frame=f, group=key)
                touched.add(key)
            else:
                o = obj
                o.rotation_mode = "XYZ"
                o.rotation_euler = [math.radians(sum(dg for ax, dg in d.get("rot", []) if ax == c))
                                    for c in "XYZ"]
                o.location = d.get("loc", (0, 0, 0))
                o.scale = d.get("scale", (1, 1, 1))
                for p in ("rotation_euler", "location", "scale"):
                    o.keyframe_insert(p, frame=f)
    if is_arm:  # key untouched bones at rest so actions don't leak into each other
        for pb in obj.pose.bones:
            if pb.name not in touched:
                pb.rotation_quaternion = Quaternion()
                pb.location = (0, 0, 0)
                for f in (0, frames):
                    pb.keyframe_insert("rotation_quaternion", frame=f, group=pb.name)
                    pb.keyframe_insert("location", frame=f, group=pb.name)
    _push(obj, name, act, frames)
    # reset pose
    if is_arm:
        for pb in obj.pose.bones:
            pb.rotation_quaternion = Quaternion()
            pb.location = (0, 0, 0)
    else:
        obj.rotation_euler, obj.location, obj.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    return act


def s(t, phase=0.0, freq=1):
    """sin wave helper: s(t) in [-1,1], one cycle per loop (freq cycles)."""
    return math.sin(2 * math.pi * (t * freq + phase))


# ---------- presets (use rig.kind: humanoid | quadruped) ----------

def idle(rig, frames=48, amp=1.0):
    def pose(t):
        b = s(t) * amp
        d = {"root": {"loc": (0, 0, 0.012 * b)},
             "spine": {"rot": [("X", 1.5 * b)]},
             "head": {"rot": [("X", -1.5 * b), ("Z", 4 * s(t, 0.25) * amp)]}}
        if rig.kind == "humanoid":
            for side, sg in (("L", 1), ("R", -1)):
                d[f"upperarm.{side}"] = {"rot": [("Y", -sg * 3 * b)]}
        if rig.kind == "quadruped":
            d["tail"] = {"rot": [("Z", 12 * s(t, 0, 2) * amp)]}
        return {k: v for k, v in d.items() if k in rig.bones}
    return cycle(rig, "idle", frames, pose)


def walk(rig, frames=24, stride=1.0):
    st = stride
    if rig.kind == "quadruped":
        def pose(t):
            d = {"root": {"loc": (0, 0, 0.02 * abs(s(t, 0, 1)) * st)}}
            for leg, ph in (("fleg.L", 0), ("bleg.R", 0), ("fleg.R", .5), ("bleg.L", .5)):
                d[leg + "_up"] = {"rot": [("X", 25 * st * s(t, ph))]}
                d[leg + "_low"] = {"rot": [("X", -20 * st * max(0, s(t, ph + .25)))]}
            d["tail"] = {"rot": [("Z", 10 * s(t, 0, 2))]}
            d["head"] = {"rot": [("X", 3 * s(t, 0, 2))]}
            return {k: v for k, v in d.items() if k in rig.bones}
        return cycle(rig, "walk", frames, pose)

    def pose(t):
        d = {"root": {"loc": (0, 0, -0.025 * st * abs(s(t, .25)))},
             "spine": {"rot": [("Z", 5 * st * s(t))]},
             "chest": {"rot": [("Z", -8 * st * s(t))]},
             "head": {"rot": [("Z", 3 * st * s(t))]}}
        for side, ph in (("L", 0), ("R", .5)):
            d[f"thigh.{side}"] = {"rot": [("X", 28 * st * s(t, ph))]}
            # knee bends (negative X = shin swings back) while the leg swings forward
            d[f"shin.{side}"] = {"rot": [("X", -35 * st * max(0, s(t, ph + .25)))]}
            d[f"foot.{side}"] = {"rot": [("X", 10 * st * s(t, ph))]}
            d[f"upperarm.{side}"] = {"rot": [("X", -24 * st * s(t, ph))]}
            d[f"forearm.{side}"] = {"rot": [("X", 15 * st + 8 * st * s(t, ph))]}
        return {k: v for k, v in d.items() if k in rig.bones}
    return cycle(rig, "walk", frames, pose)


def attack(rig, frames=20, side="R"):
    """Overhead swing with one arm (sword hand)."""
    def pose(t):
        # wind-up 0-0.35, strike 0.35-0.55, recover
        if t < 0.35:
            k = t / 0.35
            a = 130 * math.sin(k * math.pi / 2)
        elif t < 0.55:
            k = (t - 0.35) / 0.2
            a = 130 - 170 * k
        else:
            k = (t - 0.55) / 0.45
            a = -40 * (1 - k)
        d = {f"upperarm.{side}": {"rot": [("X", a)]},
             f"forearm.{side}": {"rot": [("X", max(0, a) * 0.3)]},
             "chest": {"rot": [("Z", (-1 if side == "R" else 1) * a * 0.12), ("X", -a * 0.05)]}}
        return {k: v for k, v in d.items() if k in rig.bones}
    return cycle(rig, "attack", frames, pose, loop=False)


def hop(target, frames=24, height=0.3, squash=0.25):
    """Squash-and-stretch bounce for a plain object (slimes, props, pickups)."""
    def pose(t):
        z = height * math.sin(math.pi * t)
        k = 1 - squash * math.cos(2 * math.pi * t)  # squashed on landing, stretched mid-air
        return {"self": {"loc": (0, 0, z), "scale": (1 / math.sqrt(k), 1 / math.sqrt(k), k)}}
    return cycle(target, "hop", frames, pose)


def spin(target, frames=48, bob=0.1):
    """Pickup-style rotate + bob for a plain object."""
    return cycle(target, "spin", frames,
                 lambda t: {"self": {"rot": [("Z", 360 * t)], "loc": (0, 0, bob * (1 + s(t)) / 2)}})
