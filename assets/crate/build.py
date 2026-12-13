from g3d import *

META = dict(category="prop", size=(1, 1, 1))


def build(seed=0):
    body = box(0.9, at=(0, 0, 0.05), color="wood_light", bevel=0.02)
    parts = [body]
    for z in (0.0, 0.88):  # top/bottom frame bands
        parts.append(box((1, 1, 0.12), at=(0, 0, z), color="wood_dark", bevel=0.015))
    for x in (-0.44, 0.44):  # corner posts
        for y in (-0.44, 0.44):
            parts.append(box((0.12, 0.12, 1), at=(x, y, 0), color="wood_dark", bevel=0.015))
    # diagonal brace on front & back
    for y in (-0.47, 0.47):
        parts.append(box((0.1, 0.04, 1.15), at=(-0.36, y, 0.12), rot=(0, 45, 0), color="wood"))
    return join(*parts, name="crate")
