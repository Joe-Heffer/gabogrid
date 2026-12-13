"""Palette + vertex colours. Every mesh carries one corner colour attribute "Col"
and shares one material "Palette" that reads it, so a GLB has one material and
COLOR_0 (three.js GLTFLoader enables vertexColors automatically)."""
import bpy
import random

PALETTE = {
    "wood": "#9c6b3f", "wood_dark": "#6b4423", "wood_light": "#c49a6c",
    "stone": "#8a8d91", "stone_dark": "#5f6368", "stone_light": "#b4b7ba",
    "metal": "#a7adb5", "iron": "#4a4e55", "gold": "#e0b13a", "copper": "#b87333",
    "grass": "#6ab04c", "grass_dark": "#3f7d32", "leaf": "#4e9a3a", "leaf_light": "#86c34f",
    "pine": "#2f6b3a", "bark": "#5b3a24", "sand": "#e3cf8f", "dirt": "#8b6a45",
    "snow": "#f2f5f7", "water": "#3f8fd2", "water_deep": "#2a5f9e",
    "skin": "#f1c27d", "skin_dark": "#8d5524", "hair": "#4a3020",
    "red": "#c0392b", "orange": "#e67e22", "yellow": "#f1c40f", "green": "#27ae60",
    "blue": "#2e6fd8", "navy": "#1f3a68", "purple": "#7d5ba6", "pink": "#e88aa8",
    "white": "#f5f5f5", "grey": "#9e9e9e", "black": "#222222",
    "cloth": "#7d5ba6", "leather": "#7a4b2a", "rope": "#c8a96b", "slime": "#5fd16b",
}


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(c):
    """Name, '#hex' or (r,g,b[,a]) sRGB 0-1 tuple -> linear RGBA tuple."""
    if isinstance(c, str):
        c = PALETTE.get(c, c)
        h = c.lstrip("#")
        if len(h) != 6:
            raise ValueError(f"unknown colour {c!r}; use a PALETTE name or #rrggbb")
        c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    r, g, b = (_lin(x) for x in c[:3])
    return (r, g, b, c[3] if len(c) > 3 else 1.0)


def vary(c, amount=0.06, rnd=None):
    """Random brightness/hue wobble of a colour (returns linear RGBA)."""
    rnd = rnd or random
    r, g, b, a = _as_lin(c)
    k = 1 + rnd.uniform(-amount, amount)
    h = lambda: 1 + rnd.uniform(-amount, amount) / 3
    return (min(r * k * h(), 1), min(g * k, 1), min(b * k * h(), 1), a)


def mix(c1, c2, t):
    a, b = _as_lin(c1), _as_lin(c2)
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(4))


def _as_lin(c):
    return c if (isinstance(c, tuple) and len(c) == 4) else rgb(c)


def material():
    m = bpy.data.materials.get("Palette")
    if m:
        return m
    m = bpy.data.materials.new("Palette")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    return m


def _attr(mesh):
    a = mesh.color_attributes.get("Col")
    if a is None:
        a = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    mesh.color_attributes.active_color = a
    mesh.color_attributes.render_color_index = mesh.color_attributes.find("Col")
    return a


def setup(obj):
    """Ensure Palette material + Col attribute on a mesh object."""
    me = obj.data
    if "Col" not in me.color_attributes:
        paint(obj, "grey")
    if not me.materials or me.materials[0] is None or me.materials[0].name != "Palette":
        me.materials.clear()
        me.materials.append(material())
    for p in me.polygons:
        p.material_index = 0
    return obj


def paint(obj, c, vary_amt=0.0, seed=0):
    """Fill whole object with one colour (optional per-face variation)."""
    if vary_amt:
        rnd = random.Random(seed)
        return paint_faces(obj, lambda ctr, n, i: vary(c, vary_amt, rnd))
    col = _as_lin(c)
    a = _attr(obj.data)
    a.data.foreach_set("color", col * len(a.data))
    _mat(obj)
    return obj


def paint_faces(obj, fn):
    """fn(center: Vector, normal: Vector, index) -> colour or None (keep)."""
    me = obj.data
    a = _attr(me)
    for p in me.polygons:
        c = fn(p.center, p.normal, p.index)
        if c is None:
            continue
        c = _as_lin(c)
        for li in p.loop_indices:
            a.data[li].color = c
    _mat(obj)
    return obj


def _mat(obj):
    me = obj.data
    if not me.materials:
        me.materials.append(material())
