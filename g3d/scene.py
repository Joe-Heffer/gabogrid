import bpy


def reset():
    """Empty scene, metric units, 24 fps."""
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.armatures, bpy.data.actions,
                 bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for b in list(coll):
            coll.remove(b)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 1.0
    s.render.fps = 24
    s.frame_start, s.frame_end = 0, 24
    s.frame_set(0)
    return s


def link(obj):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def new_mesh_object(name, mesh):
    return link(bpy.data.objects.new(name, mesh))
