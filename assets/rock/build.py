from g3d import *

META = dict(category="prop")


def build(seed=0):
    return nature.rock(size=1.2, seed=seed, flat=0.65)
