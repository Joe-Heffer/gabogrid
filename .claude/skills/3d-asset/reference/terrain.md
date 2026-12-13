# Terrain

```python
META = dict(category="terrain", ground=False)   # keep sea level at z=0
hf = terrain.heightfield(res=48, seed=0, scale=2.5, octaves=5, ridged=0.0, island=0.0,
                         terrace=0, warp=0.0, power=1.2)        # (res+1)^2 array in 0..1
land = terrain.mesh(hf, size=40, height=8, bands=None, sea=0.1, vary=0.06, seed=0,
                    skirt=True, rock_slope=0.62)                # z = (h - sea) * height
sea = terrain.water(size=40, level=0.0)
```
Triangle count is about 2·res² (plus the skirt). res=48 gives about 4.6k triangles, res=64 about 8.2k. Keep res ≤ 60 for one tile.

## Shaping the heightfield
| Parameter | Effect |
|---|---|
| `scale` | Number of features across the map: 1.5 broad, 4 busy |
| `island` | 0..1 drops the edges into the sea |
| `ridged` | 0..1 adds sharp mountain ridges |
| `terrace` | N gives stepped mesas |
| `warp` | 0.5–1.5 makes organic, swirly shapes |
| `power` | >1 flattens lowlands into plains, <1 gives plateaus |

## Colours
- Bands are `[(max_normalised_height, colour), ...]`. The default is sand, grass, grass_dark, stone, then snow.
- Faces steeper than `rock_slope` (normal.z) are stone. Other examples:
  - Desert: `[(.3,"sand"),(.7,"#d9b26f"),(9,"#b5835a")]`
  - Snowy: `[(.1,"stone"),(.5,"snow")...]`

## Placement
- `terrain.points(hf, size, height, n, seed, zmin, zmax, max_slope=.45, min_dist=1.5)` returns `[(x,y,z)]`.
- `terrain.sample(hf, size, height, x, y)` returns the z height at one point.
- There are two ways to place objects:
  - **Instanced at runtime (preferred for the web):** `land["trees"] = pts`. This exports as extras, and three.js places InstancedMesh copies.
  - **Baked into the GLB:** `[move(nature.pine(seed=i), at=p) for i, p in enumerate(pts)]`. Watch the triangle count and use category `"scene"`.

## Streaming tiles
`terrain.chunks(hf, k)` returns k×k sub-arrays that share edges. Mesh each tile with `size/k` and offset it with `move`, or make one asset per tile.
