from g3d import *

META = dict(category="creature", size=(0.8, 0.8, 0.6))


def build(seed=0):
    body = ball(0.4, sub=3, scale=(1, 1, 0.75), at=(0, 0, 0.3), color="slime")
    for v in body.data.vertices:  # flat sitting base
        v.co.z = max(v.co.z, 0.04)
    paint(body, "slime", vary_amt=0.05, seed=seed)
    eyes = [ball(0.07, at=(x, -0.33, 0.38), sub=2, color="white") for x in (-0.12, 0.12)]
    pupils = [ball(0.035, at=(x, -0.39, 0.38), sub=1, color="black") for x in (-0.12, 0.12)]
    o = join(body, *eyes, *pupils, name="slime")
    anim.hop(o, frames=24, height=0.35)
    return o
