# gabogrid — agent-driven low-poly 3D asset toolkit

- Target: stylized low-poly GLB for three.js. Fully procedural and offline (Blender 5.3 headless, no AI mesh APIs).
- For any 3D asset work, use the `3d-asset` skill (`.claude/skills/3d-asset/SKILL.md`).
- Assets are code: `assets/<name>/build.py` is the source of truth. `out/` is generated and gitignored. Never hand-edit GLBs.
- Build with `bin/g3d build NAME`, which prints one JSON line and writes `out/NAME.png`. Read the PNG once per iteration.
- Library code is in `g3d/`, imported inside Blender. Run `bin/g3d test` after changing it.
- Conventions: metres, +Z up, model front faces -Y, one vertex-coloured material, triangle budgets per category (see `g3d/validate.py`).
- Check uncertain Blender 5.3 Python API with a quick `blender -b --factory-startup --python-expr ...` probe rather than guessing.
