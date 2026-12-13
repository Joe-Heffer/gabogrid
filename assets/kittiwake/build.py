"""Kittiwake: industrial ice-hauler barge for Cold Orbit.

Wide, flat, weathered cream hull with rust-red livery; a toothed scoop between two bow
pontoons, an open cargo well full of netted ice, radiator/pipe channels along both flanks,
twin red engine pods (2x2 nozzles each) and an aft bridge with antennas.
Built in metres: bow at -Y, stern at +Y, hull keel near z=0, then re-centred on the origin.
"""
from g3d import *

META = dict(category="large_prop", size=(30, 64, None), budget=5000, ground=False)

HULL = "#d9d0bd"
HULL_DK = "#b9b09c"
RED = "#a8473a"
DARK = "#3a3d42"
ICE = "#c9e0ee"
GLASS = "#2f5f66"
GLOW = "#8fe3f0"

DECK = 8.5     # dorsal deck height
FLOOR = 6.5    # cargo-well floor
BAY = (8.0, -15.0, 8.0)   # half-width, y start, y end of the cargo well


def slab(x0, x1, y0, y1, z0, z1, color=HULL, nose=None, **kw):
    """Axis-aligned block by extents. nose=(dz, dx) slopes the -Y end: top edge drops dz,
    outer (|x| larger) edge pulls in dx — gives the chamfered wedge look."""
    o = box((x1 - x0, y1 - y0, z1 - z0), at=((x0 + x1) / 2, (y0 + y1) / 2, z0), color=color, **kw)
    if nose:
        dz, dx = nose
        outer = x1 if abs(x1) > abs(x0) else x0

        def f(v):
            if v.y < (y0 + y1) / 2:
                if v.z > (z0 + z1) / 2:
                    v.z -= dz
                if abs(v.x - outer) < 1e-4:
                    v.x -= dx if outer > 0 else -dx
            return v
        bend(o, f)
    return o


def section(pts, y0, y1, color=HULL):
    """Front-view cross-section [(x, z)...] extruded from y0 to y1."""
    return prism(pts, depth=y1 - y0, at=(0, (y0 + y1) / 2, 0), color=color)


def hull():
    parts = []
    # lower hull: full beam, chamfered keel edges
    low = section([(-12, 0.3), (12, 0.3), (15, 2.0), (15, 3.0), (-15, 3.0), (-15, 2.0)], -18, 24)
    # upper core: narrower; the flank channels sit outside it
    core = section([(-12.5, 2.5), (12.5, 2.5), (12.5, FLOOR), (-12.5, FLOOR)], -18, 24)
    parts += [low, core]
    for s in (-1, 1):
        # side deck strips beside the well, and the deck plate in front of / behind it
        parts.append(slab(*sorted((s * BAY[0], s * 12.5)), -18, 12, FLOOR, DECK))
        # forward flank armour (in front of the radiator channel)
        parts.append(slab(*sorted((s * 12.4, s * 15)), -18, -9, 2.9, 7.6))
    parts.append(slab(-BAY[0], BAY[0], -18, BAY[1], FLOOR, DECK))
    parts.append(slab(-BAY[0], BAY[0], BAY[2], 12, FLOOR, DECK))
    # well floor (dark)
    parts.append(slab(-BAY[0], BAY[0], BAY[1], BAY[2], FLOOR - 0.1, FLOOR + 0.05, color=DARK))
    # aft superstructure block, chamfered top edges
    parts.append(section([(-15, 1.0), (15, 1.0), (15, 9.0), (13.5, 10.5), (-13.5, 10.5),
                          (-15, 9.0)], 12, 22))
    # ventral keel
    parts.append(section([(-8, -0.9), (8, -0.9), (10, 0.4), (-10, 0.4)], -14, 20, color=HULL_DK))
    o = join(*parts, name="hull")
    paint(o, HULL, vary_amt=0.05, seed=1)

    def livery(c, n, i):
        if abs(c.x) > 13.8 and (c.y < -12 or c.y > 13):          # red flank corners
            return RED
        if abs(c.x) > 12.45 and -9 < c.y < 12 and abs(n.x) > 0.9 and 2.5 < c.z < 6.6:
            return DARK                                          # back wall of flank channel
        if c.y < -17.9 and n.y < -0.9 and abs(c.x) < 6.6 and c.z > 1:
            return DARK                                          # back wall of bow intake
        return None
    paint_faces(o, livery)
    return o


def bow():
    parts = []
    for s in (-1, 1):
        # pontoon prongs either side of the intake, sloped and tapered at the nose
        p = slab(*sorted((s * 6.5, s * 14.5)), -29, -17, 1.0, 8.0, nose=(2.2, 2.5))
        paint(p, HULL, vary_amt=0.05, seed=3 + s)
        paint_faces(p, lambda c, n, i: RED if (c.y < -24 or n.z > 0.5 and c.y < -20) else None)
        parts.append(p)
        # radiator grille on the pontoon's front face
        gx = s * 10.0
        parts.append(box((4.2, 0.4, 3.2), at=(gx, -29.1, 2.0), color=DARK))
        for k in range(5):
            parts.append(box((0.22, 0.3, 2.8), at=(gx - 1.6 + k * 0.8, -29.35, 2.2), color="metal"))
        # inner armour cheek: inner faces of the intake mouth
        parts.append(slab(*sorted((s * 6.0, s * 6.8)), -30.5, -18, 0.8, 8.2, color=HULL_DK))
        # RCS twin-nozzle block on the outer side
        parts.append(box((0.8, 2.0, 1.6), at=(s * 13.6, -15.5, 4.0), color=HULL_DK))
        for dz in (0.4, 1.2):
            parts.append(cyl(0.3, 0.5, n=6, at=(s * 14.0, -15.5, 4.0 + dz), rot=(0, s * 90, 0),
                             color=DARK))
        # deck chevrons
        for k in range(2):
            y = -16.5 + k * 1.6
            parts.append(box((3.0, 0.5, 0.05), at=(s * 10.0, y, DECK), rot=(0, 0, s * 35), color=RED))
    # scoop lip with teeth
    lip = slab(-6.0, 6.0, -31, -18, 0.6, 2.2, color=HULL_DK, nose=(0.9, 0))
    parts.append(lip)
    for k in range(6):
        x = -5.0 + k * 2.0
        parts.append(cone(0.7, 3.2, n=4, at=(x, -30.6, 1.4), rot=(90, 0, 45), color="metal"))
    # vented grates on the lip
    for k in range(3):
        parts.append(box((2.6, 1.6, 0.12), at=(-3.5 + k * 3.5, -26.0, 1.3), color=DARK))
    # roof over the intake with comb tines
    parts.append(slab(-6.0, 6.0, -25.5, -18, 7.0, DECK, color=HULL))
    for k in range(5):
        parts.append(box((0.6, 2.4, 0.5), at=(-4.4 + k * 2.2, -26.4, 7.3), color="metal"))
    # icicles under the lip
    for k, x in enumerate((-4.2, -1.1, 2.3, 4.8)):
        parts.append(cone(0.25, 1.0 + 0.3 * (k % 2), n=4, at=(x, -29.5 + k * 0.7, 0.7),
                          rot=(180, 0, 0), color="snow"))
    return join(*parts, name="bow")


def cargo(seed):
    r = rng(seed)
    parts = []
    hx, y0, y1 = BAY
    cols, rows = 4, 5
    for i in range(cols):
        for j in range(rows):
            x = -hx + (i + 0.5) * (2 * hx / cols) + r.uniform(-0.6, 0.6)
            y = y0 + (j + 0.5) * ((y1 - y0) / rows) + r.uniform(-0.5, 0.5)
            size = r.uniform(5.0, 6.0)
            ice = mix(ICE, "#9fc4dc", r.uniform(0, 0.8))
            rk = nature.rock(size=size, seed=r.randrange(1 << 20), sub=1, flat=0.7, color=ice,
                             rough=0.25)
            centre = 1.0 if i in (1, 2) else 0.0
            move(rk, at=(x, y, FLOOR + 1.5 + centre * 0.6))
            parts.append(rk)
    # cargo net: crossing tubes draped over the ice dome
    def dome(x, y):
        u = x / (hx + 0.6)
        v = (2 * y - (y0 + y1)) / (y1 - y0 + 1.2)
        return DECK + 0.7 + 2.1 * max(0.0, 1 - u * u) * max(0.0, 1 - v * v) ** 0.5
    rope = "#6f6656"
    n = 7
    for x in (-5.5, -2.0, 2.0, 5.5):
        ys = [y0 - 0.6 + t * (y1 - y0 + 1.2) / n for t in range(n + 1)]
        parts.append(tube([(x, y, dome(x, y)) for y in ys], r=0.09, n=3, color=rope))
    for y in (-12.0, -7.5, -3.0, 1.5, 5.5):
        xs = [-hx - 0.6 + t * (2 * hx + 1.2) / 6 for t in range(7)]
        parts.append(tube([(x, y, dome(x, y)) for x in xs], r=0.09, n=3, color=rope))
    # tie-down lugs on the rim
    for x in (-5.5, -2.0, 2.0, 5.5):
        for y in (y0 - 0.9, y1 + 0.9):
            parts.append(box((0.9, 0.9, 0.6), at=(x, y, DECK), color="iron"))
    for y in (-12.0, -7.5, -3.0, 1.5, 5.5):
        for s in (-1, 1):
            parts.append(box((0.9, 0.9, 0.6), at=(s * (hx + 0.9), y, DECK), color="iron"))
    return join(*parts, name="cargo")


def flanks():
    parts = []
    for s in (-1, 1):
        # radiator panels tilted outward along the top of the channel
        for k in range(5):
            y = -7.5 + k * 3.9
            parts.append(box((2.8, 3.5, 0.25), at=(s * 13.7, y, 6.9), rot=(0, s * 18, 0),
                             color="#4b5058"))
            parts.append(box((2.4, 0.15, 0.06), at=(s * 13.75, y, 7.25), rot=(0, s * 18, 0),
                             color="#6c727b"))
        # pipe bundle below
        for k, (z, c) in enumerate(((3.2, "metal"), (4.1, "copper"), (5.0, "metal"),
                                     (5.8, "#7d8288"))):
            xo = s * (13.2 + 0.4 * (k % 2))
            parts.append(tube([(xo, -9.2, z), (xo, 12.2, z)], r=0.32, n=6, color=c))
        # junction boxes on the pipes
        for y in (-3.0, 5.0):
            parts.append(box((0.9, 1.6, 1.2), at=(s * 14.1, y, 3.6), color=HULL_DK))
    return join(*parts, name="flanks")


def engines():
    parts, exits = [], []
    pod_x = 11.3
    oct_ = [(-3.6, 0), (3.6, 0), (4.6, 1.0), (4.6, 7.0), (3.6, 8.0), (-3.6, 8.0), (-4.6, 7.0),
            (-4.6, 1.0)]
    for s in (-1, 1):
        pod = prism(oct_, depth=10.0, at=(s * pod_x, 26.5, 1.2), color=RED)
        paint(pod, RED, vary_amt=0.06, seed=7 + s)
        # a cream band around the pod
        paint_faces(pod, lambda c, n, i: HULL if c.y < 23 else None)
        parts.append(pod)
        # rear plate
        parts.append(prism([(x * 0.9, z * 0.9 + 0.4) for x, z in oct_], depth=0.4,
                           at=(s * pod_x, 31.6, 1.2), color=DARK))
        for dx in (-1.9, 1.9):
            for dz in (2.6, 6.2):
                x, z = s * pod_x + dx, 1.2 + dz
                bell = lathe([(1.0, 0), (1.25, 0.8), (1.55, 1.7)], n=8, at=(x, 31.7, z),
                             rot=(-90, 0, 0), color="iron")
                glow = cyl(1.2, 0.05, n=8, at=(x, 33.42, z), rot=(-90, 0, 0), color=GLOW)
                parts += [bell, glow]
                exits.append([x, 33.5, z])
        # coolant pipe U-bend over the hatch block
        parts.append(tube([(s * 6.7, 27.0, 9.0), (s * 6.7, 30.6, 9.0), (s * 3.6, 30.6, 9.0),
                           (s * 3.6, 30.6, 5.0), (s * 1.6, 30.6, 5.0)], r=0.35, n=6, color="metal"))
    # central hatch block between the pods
    hb = section([(-6.7, 1.6), (6.7, 1.6), (6.7, 8.6), (5.5, 9.8), (-5.5, 9.8), (-6.7, 8.6)],
                 21.5, 30.0)
    paint(hb, HULL, vary_amt=0.05, seed=11)
    parts.append(hb)
    parts.append(box((5.0, 0.3, 4.6), at=(0, 30.1, 3.0), color=HULL_DK))      # hatch door
    parts.append(box((0.8, 0.4, 1.4), at=(-3.8, 30.1, 3.0), color=DARK))       # side vents
    parts.append(box((0.8, 0.4, 1.4), at=(3.8, 30.1, 3.0), color=DARK))
    return join(*parts, name="engines"), exits


def bridge():
    parts = []
    # raised platform
    parts.append(slab(-6.5, 6.5, 12.5, 22.5, 10.4, 11.2, color=HULL_DK))
    # cab: chamfered octagon in plan (outline given as (x, -y) because of the 90° tilt)
    def plan(pts, z0, z1, color, grow=0.0):
        o = prism([(x * (1 + grow), -y) for x, y in pts], depth=z1 - z0,
                  at=(0, 0, (z0 + z1) / 2), rot=(90, 0, 0), color=color)
        return o
    cab_pts = [(-2.0, 13.0), (2.0, 13.0), (3.6, 14.6), (3.6, 19.5), (-3.6, 19.5), (-3.6, 14.6)]
    cab_pts_c = [(x, y + (0.1 if y < 15 else 0)) for x, y in cab_pts]
    cab_lo = plan(cab_pts, 11.2, 12.9, HULL)
    win = plan([(x * 1.03, y - (0.06 if y < 15 else 0)) for x, y in cab_pts], 12.9, 14.0, GLASS)
    roof = plan([(x * 0.94, y + (0.3 if y < 15 else 0)) for x, y in cab_pts_c], 14.0, 14.6, HULL)
    parts += [cab_lo, win, roof]
    # rear equipment house
    parts.append(slab(-3.2, 3.2, 19.5, 22.0, 11.2, 13.8, color=HULL))
    parts.append(box((1.2, 0.2, 2.0), at=(0, 22.0, 11.2), color=HULL_DK))      # door
    # antennas, dish, lamp
    parts.append(cyl(0.07, 3.2, n=4, at=(1.6, 21.0, 13.8), color="metal"))
    parts.append(cyl(0.07, 2.4, n=4, at=(2.4, 20.6, 13.8), color="metal"))
    parts.append(cyl(0.07, 2.6, n=4, at=(-1.8, 18.8, 14.6), color="metal"))
    parts.append(box((1.0, 0.12, 0.12), at=(1.6, 21.0, 16.2), color="metal"))
    parts.append(box((0.8, 0.12, 0.12), at=(1.6, 21.0, 15.6), color="metal"))
    parts.append(cyl(0.12, 0.5, n=4, at=(-1.0, 15.2, 14.6), color="metal"))
    parts.append(ball(0.45, at=(-1.0, 15.2, 15.3), sub=1, scale=(1, 1, 0.5), color="metal"))
    parts.append(ball(0.25, at=(1.3, 15.0, 14.75), sub=1, color=GLOW))
    # railing around the platform
    zr = 12.2
    ring = [(-6.3, 12.7), (6.3, 12.7), (6.3, 22.3), (-6.3, 22.3), (-6.3, 12.7)]
    for (xa, ya), (xb, yb) in zip(ring, ring[1:]):
        parts.append(tube([(xa, ya, zr), (xb, yb, zr)], r=0.06, n=4, color="metal"))
    for x, y in ring[:-1] + [(0, 12.7), (0, 22.3), (-6.3, 17.5), (6.3, 17.5)]:
        parts.append(cyl(0.06, 1.0, n=3, at=(x, y, 11.2), color="metal"))
    o = join(*parts, name="bridge")
    move(o, scale=(1.3, 1.3, 1.3), pivot=(0, 17.5, 10.4))
    # ladder up the front face of the aft block (not scaled)
    rungs = [cyl(0.07, 2.2, n=3, at=(9.0 + s * 0.4, 11.85, DECK), color="metal") for s in (-1, 1)]
    rungs += [box((0.8, 0.1, 0.1), at=(9.0, 11.85, DECK + 0.4 + k * 0.5), color="metal")
              for k in range(4)]
    return join(o, *rungs)


def build(seed=0):
    eng, exits = engines()
    ship = join(hull(), bow(), cargo(seed), flanks(), eng, bridge(), name="kittiwake")
    # centre on the origin (ground=False keeps it where we put it)
    lo, hi = bounds([ship])
    c = (lo + hi) / 2
    move(ship, at=(-c.x, -c.y, -c.z))
    ship["engines"] = [[x - c.x, y - c.y, z - c.z] for x, y, z in exits]
    return ship
