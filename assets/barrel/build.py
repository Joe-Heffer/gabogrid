from g3d import *

META = dict(category="prop", size=(0.7, 0.7, 0.9))


def build(seed=0):
    staves = lathe([(0.28, 0), (0.34, 0.22), (0.36, 0.45), (0.34, 0.68), (0.28, 0.9)],
                   n=10, color="wood")
    paint(staves, "wood", vary_amt=0.08, seed=seed)
    bands = [lathe([(r + 0.012, z - 0.03), (r + 0.012, z + 0.03)], n=10, color="iron")
             for r, z in ((0.29, 0.06), (0.35, 0.3), (0.35, 0.6), (0.29, 0.84))]
    lid = cyl(0.25, 0.02, n=10, at=(0, 0, 0.885), color="wood_dark")
    return join(staves, *bands, lid, name="barrel")
