from g3d import *

META = dict(category="terrain", ground=False)
SIZE, HEIGHT = 40, 9


def build(seed=0):
    hf = terrain.heightfield(res=48, seed=seed, scale=2.2, island=0.85, ridged=0.3, power=1.3)
    land = terrain.mesh(hf, size=SIZE, height=HEIGHT, seed=seed)
    # spawn points for instanced trees/rocks in three.js (exported as glTF extras)
    land["trees"] = terrain.points(hf, SIZE, HEIGHT, n=25, seed=seed, zmin=0.6, zmax=4.5)
    land["rocks"] = terrain.points(hf, SIZE, HEIGHT, n=10, seed=seed + 1, zmin=0.2,
                                   max_slope=1.2, min_dist=2)
    sea = terrain.water(size=SIZE, level=0.0)
    return [land, sea]
