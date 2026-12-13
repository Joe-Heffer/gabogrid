from g3d import *
from mathutils import Vector

META = dict(category="character", size=(None, None, 1.9))


def build(seed=0):
    rig = character.humanoid(
        height=1.8, head=1.1, thick=1.3, smooth=True,
        colors={"chest": "metal", "spine": "metal", "clavicle": "metal", "upperarm": "metal",
                "forearm": "iron", "hand": "leather", "root": "red", "pelvis": "red",
                "thigh": "iron", "shin": "metal", "foot": "iron", "head": "metal"})
    neck = rig.joint("neck")
    visor = box((0.2, 0.02, 0.03), at=neck + Vector((0, -0.12, 0.12)), color="black")
    plume = cone(0.04, 0.18, n=5, at=neck + Vector((0, 0.02, 0.26)), color="red")
    character.attach(rig, [visor, plume], "head")
    hand = rig.joint("hand.R")
    blade = prism([(-0.03, 0), (0.03, 0), (0.03, 0.75), (0, 0.85), (-0.03, 0.75)], 0.015,
                  at=hand + Vector((0, -0.04, 0.03)), rot=(70, 0, 0), color="metal")
    guard = box((0.16, 0.04, 0.03), at=hand + Vector((0, -0.04, 0.02)), color="gold")
    shield = cyl(0.2, 0.04, n=8, at=rig.joint("forearm.L") + Vector((0.06, 0, 0)),
                 rot=(0, 90, 0), color="red")
    boss = ball(0.05, at=rig.joint("forearm.L") + Vector((0.11, 0, 0)), sub=1, color="gold")
    character.attach(rig, [blade, guard], "hand.R")
    character.attach(rig, [shield, boss], "forearm.L")
    anim.idle(rig)
    anim.walk(rig)
    anim.attack(rig)
    return rig
