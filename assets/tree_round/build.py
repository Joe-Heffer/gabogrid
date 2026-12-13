from g3d import *

META = dict(category="tree", size=(None, None, 3.5))


def build(seed=0):
    r = rng(seed)
    return nature.round_tree(height=r.uniform(3.2, 3.8), seed=seed, blobs=r.choice([3, 4]))
