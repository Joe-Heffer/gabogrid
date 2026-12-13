from g3d import *
from mathutils import Vector

META = dict(category="creature")


def build(seed=0):
    rig = character.quadruped(length=1.1, thick=1.0,
                              colors={"*": "grey", "head": "grey", "tail": "stone_dark",
                                      "fleg": "stone_dark", "bleg": "stone_dark"})
    h = rig.joint("head")
    ears = [cone(0.045, 0.1, n=4, at=h + Vector((x, 0.02, 0.1)), color="stone_dark")
            for x in (-0.06, 0.06)]
    snout = box((0.1, 0.14, 0.08), at=h + Vector((0, -0.22, -0.07)), color="stone_light")
    nose = box((0.04, 0.03, 0.03), at=h + Vector((0, -0.3, 0.0)), color="black")
    eyes = [ball(0.018, at=h + Vector((x, -0.18, 0.04)), sub=1, color="yellow")
            for x in (-0.07, 0.07)]
    character.attach(rig, [*ears, snout, nose, *eyes], "head")
    anim.idle(rig)
    anim.walk(rig)
    return rig
