from g3d import *

META = dict(category="tree", size=(None, None, 4.0))


def build(seed=0):
    r = rng(seed)
    return nature.pine(height=r.uniform(3.6, 4.4), tiers=r.choice([3, 4]), seed=seed)
