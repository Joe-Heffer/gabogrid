# gabogrid

A procedural low-poly 3D asset toolkit built for Claude Code. It uses headless Blender, exports GLB for three.js, and needs no GPU or paid APIs.

```sh
bin/g3d new lantern prop        # scaffold assets/lantern/build.py
bin/g3d build lantern           # → out/lantern.glb + out/lantern.png (contact sheet) + one JSON line
bin/g3d build tree_pine --variants 5   # compare seeds on one sheet
bin/g3d build knight --anim walk --frame 6
bin/g3d test                    # build every asset
bin/g3d inspect some.glb        # validate + render any GLB
bin/g3d serve                   # http://localhost:8765/viewer/  (orbit, animations, wireframe)
```

Requires Blender ≥ 5.0 on PATH. `--ship` also needs Node (`npx @gltf-transform/cli`) for meshopt compression.

- Examples are in `assets/`: crate, barrel, rock, tree_pine, tree_round, island (terrain + spawn points), slime (bounce animation), knight (rig, idle/walk/attack), wolf (quadruped).
- The library is in `g3d/`: shapes, ops, colour, nature, terrain, character, anim, validate, export, render.
- Agent docs are in `.claude/skills/3d-asset/`.
