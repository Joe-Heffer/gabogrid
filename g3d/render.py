"""Workbench contact sheets: one small PNG shows the asset from several sides.
Layout (2x2): front | right / top | 3/4. Floor checker tiles = `grid` metres."""
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

from .ops import bounds, objs
from .shapes import grid as _grid
from . import color as _c

VIEWS = {  # direction from target to camera (Blender axes; front of model faces -Y)
    "front": Vector((0, -1, 0)), "back": Vector((0, 1, 0)),
    "right": Vector((1, 0, 0)), "left": Vector((-1, 0, 0)),
    "top": Vector((0, -1e-4, 1)),
    "three_q": Vector((0.75, -1, 0.7)), "three_q_back": Vector((-0.75, 1, 0.7)),
}


def _nice_step(extent):
    for s in (0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 50, 100):
        if extent / s <= 14:
            return s
    return 200


def _setup(scene):
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "VERTEX"
    sh.show_shadows = True
    sh.shadow_intensity = 0.35
    sh.show_cavity = True
    sh.cavity_type = "WORLD"
    sh.show_object_outline = True
    sh.object_outline_color = (0.05, 0.05, 0.05)
    scene.display.shadow_focus = 0.2
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.62, 0.66, 0.72)
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_percentage = 100


def _floor(lo, hi):
    ext = max(hi.x - lo.x, hi.y - lo.y, 0.2)
    step = _nice_step(ext * 1.6)
    n = max(2, int(math.ceil(ext * 1.6 / step)))
    n += n % 2
    cx = round(((lo.x + hi.x) / 2) / step) * step
    cy = round(((lo.y + hi.y) / 2) / step) * step
    f = _grid((n * step, n * step), (n, n), at=(cx, cy, lo.z - 0.003), name="__floor")
    a, b = _c.rgb((0.80, 0.80, 0.80)), _c.rgb((0.70, 0.70, 0.70))

    def chk(ctr, nrm, i):
        return a if (math.floor((ctr.x - cx) / step + 1e-6) + math.floor((ctr.y - cy) / step + 1e-6)) % 2 else b
    _c.paint_faces(f, chk)
    return f, step


def _frame_camera(cam, d, lo, hi, aspect):
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    c = (lo + hi) / 2
    d = d.normalized()
    rot = (-d).to_track_quat("-Z", "Y")
    right = rot @ Vector((1, 0, 0))
    up = rot @ Vector((0, 1, 0))
    xs = [(p - c).dot(right) for p in corners]
    ys = [(p - c).dot(up) for p in corners]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    off = right * (max(xs) + min(xs)) / 2 + up * (max(ys) + min(ys)) / 2
    radius = (hi - lo).length
    cam.location = c + off + d * (radius * 2 + 1)
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = rot
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(w, h * aspect, 0.05) * 1.12
    cam.data.clip_end = radius * 5 + 10


def _load_px(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def sheet(objects, path, views=("front", "right", "top", "three_q"), tile=384, cols=2,
          tile_w=None, frame=0, anim=None):
    """Render views into one PNG. Returns floor grid step (metres).
    anim: name of an NLA track (animation) to pose at `frame`; default = rest pose."""
    scene = bpy.context.scene
    _setup(scene)
    scene.frame_set(frame)
    tracks = [t for o in bpy.data.objects if o.animation_data for t in o.animation_data.nla_tracks]
    muted = [t.mute for t in tracks]
    for t in tracks:  # show rest pose (or one animation), not a blend of every action
        t.mute = t.name != anim
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    lo, hi = bounds(objects)
    floor, step = _floor(lo, hi)
    cam = bpy.data.objects.new("__cam", bpy.data.cameras.new("__cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    tw, th = tile_w or tile, tile
    scene.render.resolution_x, scene.render.resolution_y = tw, th
    tmp = tempfile.mkdtemp(prefix="g3d")
    tiles = []
    # hide anything not in the asset (except floor) from render
    keep = set(o.name for o in objs(objects)) | {floor.name, cam.name}
    for o in objs(objects):
        keep |= {c.name for c in o.children_recursive}
    hidden = [o for o in scene.objects if o.name not in keep and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    for v in views:
        _frame_camera(cam, VIEWS[v], lo, hi, tw / th)
        scene.render.filepath = os.path.join(tmp, v + ".png")
        bpy.ops.render.render(write_still=True)
        tiles.append(_load_px(scene.render.filepath))
    rows = math.ceil(len(tiles) / cols) if len(tiles) > 1 else 1
    cols = min(cols, len(tiles))
    out = np.full((rows * th, cols * tw, 4), 0.15, dtype=np.float32)
    out[..., 3] = 1
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        y0 = (rows - 1 - r) * th
        out[y0:y0 + th, c * tw:c * tw + tw] = t
        out[y0:y0 + th, c * tw:c * tw + 1, :3] = 0.15  # separators
        out[y0:y0 + 1, c * tw:c * tw + tw, :3] = 0.15
    img = bpy.data.images.new("__sheet", cols * tw, rows * th, alpha=False)
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save()
    bpy.data.images.remove(img)
    for o in hidden:
        o.hide_render = False
    for t, m in zip(tracks, muted):
        t.mute = m
    bpy.data.objects.remove(cam)
    bpy.data.objects.remove(floor)
    return step
