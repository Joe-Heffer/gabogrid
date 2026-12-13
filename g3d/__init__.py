"""g3d — tiny procedural low-poly toolkit for Blender (headless). `from g3d import *`."""
from .color import PALETTE, rgb, vary, mix, paint, paint_faces
from .shapes import box, cyl, cone, ball, lathe, prism, tube, grid
from .ops import (join, move, copy, array, radial, mirror, boolean, bevel, jitter, bend,
                  subdivide, decimate, tri_count, flat, smooth, bounds, scatter, apply_mods)
from . import terrain, nature, character, anim
import random as _random


def rng(seed=0):
    return _random.Random(seed)


__all__ = ["PALETTE", "rgb", "vary", "mix", "paint", "paint_faces",
           "box", "cyl", "cone", "ball", "lathe", "prism", "tube", "grid",
           "join", "move", "copy", "array", "radial", "mirror", "boolean", "bevel", "jitter",
           "bend", "subdivide", "decimate", "tri_count", "flat", "smooth", "bounds", "scatter",
           "apply_mods", "terrain", "nature", "character", "anim", "rng"]
