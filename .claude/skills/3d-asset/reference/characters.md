# Characters & animation

## Presets
```python
rig = character.humanoid(height=1.8, head=1.0, thick=1.0, width=1.0, colors={...},
                         head_shape="box"|"ball"|"none", smooth=False)
rig = character.quadruped(length=1.0, height=1.0, thick=1.0, colors={...}, head_shape="box")
```
- Humanoid bones: `root spine chest neck head`, `clavicle upperarm forearm hand` `.L/.R`,
  `pelvis thigh shin foot` `.L/.R`.
- Quadruped bones: `root spine chest neck head tail`, `fhip fleg.L_up fleg.L_low`, `bhip bleg.L_up bleg.L_low` (+ `.R`).
- `colors` keys: bone name, or base name without the side (`"thigh"`), `"*"` = default. Faces are coloured by the nearest bone.
- `smooth=True` applies one subsurf level, giving rounder limbs at about 3× the triangles. The default is chunkier and more "low-poly".
- `thick` scales every limb radius; `width` widens the torso and spaces the arms.

## Custom skeletons
`character.build(joints, kind, colors, scale=1, thick=1, smooth=False, name)`.
`joints = {name: ((x, y, z), radius | (rx, ry), parent)}`, with exactly one `"root"` that has parent None.
- Each joint makes a bone from its parent to itself, named after the joint.
- Joints named `*.L` or `*.L_*` on the +X side are mirrored to `.R` automatically.
- Use kind `"humanoid"` or `"quadruped"` so `anim.walk/idle` know which bones to drive.
  For other kinds, write your own `anim.cycle`.

## Props and accessories
```python
h = rig.joint("neck")   # world position of a bone's tail
hat = cone(.15, .3, at=h + Vector((0, 0, .25)), color="purple")   # from mathutils import Vector
character.attach(rig, [hat, ...], "head")   # rigid weight 1.0 to that bone, merged into the body
```
- A held weapon attaches to `hand.R` at `rig.joint("hand.R")`.
- A shield attaches to `forearm.L`.
- `rot=(70,0,0)` tips an item that grows along +Z forward.

## Animation
- Presets: `anim.idle(rig)`, `anim.walk(rig, frames=24, stride=1)`, `anim.attack(rig, side="R")`.
  Object-only presets: `anim.hop(obj)` (squash bounce), `anim.spin(obj)` (pickup).
- Each call adds one named glTF animation, which three.js picks up as `AnimationMixer` clips.
- Custom animation:
```python
anim.cycle(rig, "wave", frames=24, pose=lambda t: {
    "upperarm.R": {"rot": [("Y", 150)]},
    "forearm.R": {"rot": [("X", 30 * anim.s(t, 0, 2))]},  # s(t, phase, freq) = sin wave
    "root": {"loc": (0, 0, 0.02 * anim.s(t))},
})
```
- Rotations are about WORLD axes, in degrees, applied in rest pose.
  - X pitches a limb: NEGATIVE swings a hanging limb forward (toward -Y), positive swings it back.
  - Y rolls it sideways: `upperarm.R` +Y and `upperarm.L` -Y raise the arms out to the sides.
  - Z yaws (twists).
- Loops need pose(0) == pose(1), so use `anim.s()` waves.
- Plain objects use the key `"self"` with `rot`/`loc`/`scale`.
- Check a pose with `bin/g3d build NAME --anim walk --frame 6`.
