import json
import os
import shutil
import struct
import subprocess

import bpy

from .ops import objs


def glb(objects, path, anims=False):
    bpy.ops.object.select_all(action="DESELECT")
    sel = objs(objects)
    # include children (e.g. meshes parented to an armature)
    for o in list(sel):
        sel += [c for c in o.children_recursive if c not in sel]
    for o in sel:
        o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True,
        export_apply=True, export_extras=True, export_vertex_color="MATERIAL",
        export_animations=anims, export_animation_mode="NLA_TRACKS",
        export_anim_slide_to_zero=True, export_force_sampling=True,
        export_skins=True, export_morph=False, export_cameras=False, export_lights=False)
    return path


def read_glb_json(path):
    with open(path, "rb") as f:
        f.read(12)
        ln, _typ = struct.unpack("<II", f.read(8))
        return json.loads(f.read(ln))


def summary(path):
    """Cheap facts straight from the GLB JSON chunk."""
    g = read_glb_json(path)
    attrs = sorted({a for m in g.get("meshes", []) for p in m["primitives"] for a in p["attributes"]})
    return {"kb": round(os.path.getsize(path) / 1024, 1),
            "meshes": len(g.get("meshes", [])), "mats": len(g.get("materials", [])),
            "attrs": attrs, "skins": len(g.get("skins", [])),
            "anims": [a.get("name") for a in g.get("animations", [])]}


def ship(src, dst):
    """gltf-transform optimize (meshopt). three.js needs MeshoptDecoder (viewer has it)."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    npx = shutil.which("npx")
    if not npx:
        return {"ship": "skipped: npx not found"}
    r = subprocess.run([npx, "-y", "@gltf-transform/cli", "optimize", src, dst,
                        "--compress", "meshopt", "--simplify", "false",
                        "--texture-compress", "false"],
                       capture_output=True, text=True)
    if r.returncode:
        return {"ship": "failed: " + (r.stderr or r.stdout).strip().splitlines()[-1][:200]}
    return {"ship": dst, "ship_kb": round(os.path.getsize(dst) / 1024, 1)}
