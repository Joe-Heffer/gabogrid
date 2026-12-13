from g3d import *

META = dict(category="prop", size=(None, None, 2.0))


def build(seed=0):
    r = rng(seed)
    post = cyl(0.07, 2.0, n=6, color="wood_dark")
    paint(post, "wood_dark", vary_amt=0.08, seed=seed)
    cap = cone(0.09, 0.12, n=6, at=(0, 0, 2.0), color="wood_dark")
    signs = []
    for i, (z, yaw, flip) in enumerate([(1.7, 15, 1), (1.4, -25, -1), (1.1, 60, 1)]):
        w = r.uniform(0.6, 0.8)
        # arrow-shaped board pointing along +X (flip mirrors it), drawn in front view
        pts = [(0, -0.1), (w, -0.1), (w + 0.12, 0.0), (w, 0.1), (0, 0.1)]
        if flip < 0:
            pts = [(-x, z_) for x, z_ in reversed(pts)]
        b = prism(pts, depth=0.04, at=(0, -0.08, z), color="wood_light")
        paint(b, "wood_light", vary_amt=0.06, seed=seed + i)
        move(b, rot=(0, 0, yaw))
        signs.append(b)
    base = nature.rock(size=0.35, seed=seed, flat=0.5)
    return join(post, cap, *signs, base, name="signpost")
