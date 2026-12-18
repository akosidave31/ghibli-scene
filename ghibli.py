"""Ghibli-inspired countryside for vork: writes /content/frame/ghibli.json (10 s, 24 fps per shot)."""
import json, math, random, os
import numpy as np
from style import C, PALETTE, STYLE, PROGRAMS

random.seed(11)
# Per-section random generators: each section draws from its own seeded
# generator so adding or removing content in one section never reshuffles
# the random numbers consumed by any later section.
rng_hills = random.Random(200)
rng_cottage = random.Random(201)
rng_door = random.Random(202)
rng_trees = random.Random(101)   # tree canopy clumps are fixed-position (no random calls yet); reserved
rng_bushes = random.Random(102)
rng_grass = random.Random(103)
rng_flowers = random.Random(104)
rng_details = random.Random(203)
rng_overgrowth = random.Random(204)
OUT = os.path.expanduser("~/ghibli-scene/output")
GEO = os.path.join(OUT, "geo")
os.makedirs(GEO, exist_ok=True)
CAM = np.array([0, 3.0, 15.0])
FPS = 24
DUR = 10
SHOT = os.environ.get("SHOT", "1")

# Indoor camera for SHOT 2
if SHOT == "2":
    CAM = np.array([0.7, 1.2, -0.5])  # Just inside front doorway, child eye height, slightly right

# Build programs from PROGRAMS (a copy, so a scene can override entries without changing style.py)
programs = dict(PROGRAMS)
materials, buffers, geometry, nodes, M = {}, {}, {}, [], {}

# ------------------------------------------------------------------ helpers
def toon(n, sun, shade, grain=5.0):
    materials[n] = {"program": "toon", "inputs": {"sun": C(sun), "shade": C(shade), "grain": grain}}
def flat(n, col, mist="ffffff", h=0.0):
    materials[n] = {"program": "flat", "inputs": {"col": C(col), "mist": C(mist), "mist_h": h}}
def clone(n, src, **extra):
    materials[n] = {"program": materials[src]["program"], "inputs": dict(materials[src]["inputs"], **extra)}

def tri(m, a, b, c, n=None):
    a, b, c = np.array(a, float), np.array(b, float), np.array(c, float)
    f = np.cross(b-a, c-a)
    if np.dot(f, CAM-a) < 0: b, c, f = c, b, -f
    n = f/(np.linalg.norm(f)+1e-12) if n is None else np.array(n, float)
    P, N = M.setdefault(m, ([], []))
    P.extend([a, b, c]); N.extend([n, n, n])

def poly(m, pts, n=None):
    for i in range(1, len(pts)-1): tri(m, pts[0], pts[i], pts[i+1], n)

def disc(m, x, y, z, rx, ry, k=14):
    poly(m, [(x+rx*math.cos(t*math.tau/k), y+ry*math.sin(t*math.tau/k), z) for t in range(k)])

def rect(m, x0, y0, x1, y1, z, n=None):
    poly(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], n)

def box(name, mat, size, pos, tilt=0.0):
    geometry[name] = {"std": "box", "size": size}
    nodes.append({"name": name, "type": "mesh", "geometry": name, "materials": [mat],
                  "translation": pos, "rotation": [0, 0, math.sin(tilt/2), math.cos(tilt/2)]})

def limb(pts, z, mat="wood"):
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        poly(mat, [(x0-w0, y0, z), (x0+w0, y0, z), (x1+w1, y1, z), (x1-w1, y1, z)])

def clump(cx, cy, cz, r, n, size, mat="leaf", rng=None):
    rng = rng or random
    done = 0
    while done < n:
        d = np.array([rng.gauss(0, 1) for _ in range(3)]); d /= np.linalg.norm(d)
        if d[2] < -0.25: continue
        p = np.array([cx, cy, cz])+d*r*rng.uniform(0.82, 1.1)
        a = rng.uniform(0, math.tau); s = size*rng.uniform(0.7, 1.3)
        u = np.array([math.cos(a), math.sin(a), 0])*s; v = np.array([-math.sin(a), math.cos(a), 0])*s*0.55
        poly(mat, [p-u, p-u*0.4-v*1.2, p+u*0.5-v, p+u, p+u*0.5+v, p-u*0.4+v*1.2], d)
        done += 1

# ------------------------------------------------------------------ materials
toon("wall", PALETTE["wall_sun"], PALETTE["wall_shade"], 3)
toon("roofA", PALETTE["roofA_sun"], PALETTE["roofA_shade"], 7)
toon("roofB", PALETTE["roofB_sun"], PALETTE["roofB_shade"], 7)
toon("roofD", PALETTE["roofD_sun"], PALETTE["roofD_shade"], 7)
toon("wood", PALETTE["wood_sun"], PALETTE["wood_shade"], 9)
toon("bark", PALETTE["bark_sun"], PALETTE["bark_shade"], 9)
# Wooden door planks
toon("door_plank1", PALETTE["door_plank1_sun"], PALETTE["door_plank1_shade"], 9)
toon("door_plank2", PALETTE["door_plank2_sun"], PALETTE["door_plank2_shade"], 9)
toon("door_plank3", PALETTE["door_plank3_sun"], PALETTE["door_plank3_shade"], 9)
toon("door_plank4", PALETTE["door_plank4_sun"], PALETTE["door_plank4_shade"], 9)
toon("door_plank5", PALETTE["door_plank5_sun"], PALETTE["door_plank5_shade"], 9)
# Door gaps and frame
toon("door_gap", PALETTE["door_gap_sun"], PALETTE["door_gap_shade"], 9)
toon("door_frame", PALETTE["door_frame_sun"], PALETTE["door_frame_shade"], 9)
toon("leaf", PALETTE["leaf_sun"], PALETTE["leaf_shade"], 3)
toon("leafHi", PALETTE["leafHi_sun"], PALETTE["leafHi_shade"], 4)
toon("leafDeep", PALETTE["leafDeep_sun"], PALETTE["leafDeep_shade"], 3)
toon("fg", PALETTE["fg_sun"], PALETTE["fg_shade"], 4)
toon("bush", PALETTE["bush_sun"], PALETTE["bush_shade"], 2)
toon("grassA", PALETTE["grassA_sun"], PALETTE["grassA_shade"], 2)
toon("grassB", PALETTE["grassB_sun"], PALETTE["grassB_shade"], 2)
# Grass blade colour ramp (5 materials, deep cool → warm sunlit)
toon("blade1", PALETTE["blade1_sun"], PALETTE["blade1_shade"], 2)
toon("blade2", PALETTE["blade2_sun"], PALETTE["blade2_shade"], 2)
toon("blade3", PALETTE["blade3_sun"], PALETTE["blade3_shade"], 2)
toon("blade4", PALETTE["blade4_sun"], PALETTE["blade4_shade"], 2)
toon("blade5", PALETTE["blade5_sun"], PALETTE["blade5_shade"], 2)
# Enable field streaks on grass blades
for n in ("blade1", "blade2", "blade3", "blade4", "blade5"):
    materials[n]["inputs"].update(field=1.0, band_sun=C(PALETTE["ground_band_sun"]), band_shade=C(PALETTE["ground_band_shade"]))
toon("stone", PALETTE["stone_sun"], PALETTE["stone_shade"], 8)
toon("cloth1", PALETTE["cloth1_sun"], PALETTE["cloth1_shade"])
toon("cloth2", PALETTE["cloth2_sun"], PALETTE["cloth2_shade"])
toon("cloth3", PALETTE["cloth3_sun"], PALETTE["cloth3_shade"])
toon("cat", PALETTE["cat_sun"], PALETTE["cat_shade"], 9)
toon("dress", PALETTE["dress_sun"], PALETTE["dress_shade"], 8)
toon("skin", PALETTE["skin_sun"], PALETTE["skin_shade"], 8)
toon("hair", PALETTE["hair_sun"], PALETTE["hair_shade"], 9)
toon("hat", PALETTE["hat_sun"], PALETTE["hat_shade"], 12)
flat("glow", PALETTE["glow"])
flat("trim", PALETTE["trim"])
flat("white", PALETTE["white"])
flat("yellow", PALETTE["yellow"])
flat("far", PALETTE["far_sun"], PALETTE["far_mist"], 6)
flat("mid", PALETTE["mid_sun"], PALETTE["mid_mist"], 4)
materials["ground"] = {"program": "ground", "inputs": {"g1": C(PALETTE["ground_g1"]), "g2": C(PALETTE["ground_g2"]),
                       "path": C(PALETTE["ground_path"]), "shade": C(PALETTE["ground_shade"]), "near": C(PALETTE["ground_near"]),
                       "band_sun": C(PALETTE["ground_band_sun"]), "band_shade": C(PALETTE["ground_band_shade"])}}
for n in ("leaf", "leafDeep", "bush", "grassA", "stone"): materials[n]["inputs"]["hi"] = 1.0
for n, a in [("leaf", 0.012), ("leafHi", 0.012), ("leafDeep", 0.01), ("bush", 0.01), ("fg", 0.015), ("grassA", 0.12), ("grassB", 0.12),
             ("blade1", 0.12), ("blade2", 0.12), ("blade3", 0.12), ("blade4", 0.12), ("blade5", 0.12)]:
    materials[n]["inputs"]["sway"] = a
for n in ("cloth1", "cloth2", "cloth3"):
    materials[n]["inputs"].update(sway=0.1, top=1.7)

geometry["ground"] = {"std": "grid", "size": [120, 120]}
nodes.append({"name": "ground", "type": "mesh", "geometry": "ground", "materials": ["ground"]})

if SHOT == "1":
    # ------------------------------------------------------------------ far hills
    for mat, z, base, amp, ph in [("far", -45, 5.2, 2.0, 1.0), ("mid", -24, 2.4, 1.2, 3.4)]:
        top = lambda x: base+amp*math.sin(x*0.13+ph)+0.35*amp*math.sin(x*0.41+ph*2)+rng_hills.uniform(-0.08, 0.08)
        xs = np.arange(-50, 50.1, 0.8); ys = [top(x) for x in xs]
        for i in range(len(xs)-1):
            poly(mat, [(xs[i], -1, z), (xs[i+1], -1, z), (xs[i+1], ys[i+1], z), (xs[i], ys[i], z)], (0, 0, 1))

    # ------------------------------------------------------------------ cottage
    box("house", "wall", [3.2, 2.2, 2.4], [2.8, 1.1, 0])
    box("chimney", "roofB", [0.42, 1.2, 0.42], [3.8, 3.5, 0.1], 0.06)
    def R(u, t, lift):
        x = (0.75+0.5*t)*(1-u)+(4.85-0.5*t)*u
        y = 2.12+1.55*t-0.17*math.sin(math.pi*u)*(0.3+0.7*t)
        return (x, y, 1.55*(1-t)+lift)
    for r in range(7):
        n, off = 14, 0.5*(r % 2)
        for i in range(n+1):
            u0, u1 = max(0, (i-off)/n), min(1, (i+1-off)/n)
            if u1 <= u0: continue
            j = rng_cottage.uniform(-0.014, 0.014)
            t0, t1, L = r/7, min(1.02, (r+1.3)/7), 0.012*r
            poly(rng_cottage.choice(["roofA", "roofA", "roofB", "roofD"]),
                 [R(u0, t0+0.025, L), R(u0*0.8+u1*0.2, t0-0.018+j, L), R((u0+u1)/2, t0-0.036+j, L),
                  R(u0*0.2+u1*0.8, t0-0.018+j, L), R(u1, t0+0.025, L), R(u1, t1, L), R(u0, t1, L)])
    tri("wall", (1.2, 2.2, 1.2), (1.2, 2.2, -1.2), (1.2, 3.55, 0))
    DOOR = [(0, 0), (0.8, 0), (0.8, 1.2), (0.67, 1.42), (0.4, 1.52), (0.13, 1.42), (0, 1.2)]
    flat("doorway", PALETTE["doorway"]); flat("knob", PALETTE["yellow"])
    poly("doorway", [(1.75+x, y, 1.22) for x, y in DOOR])      # warm light behind the door, at doorway plane (z=1.22) just in front of wall front face (z=1.2)

    # ---- wooden door: 5 vertical planks + 4 gaps + frame ----
    # Door width 0.8, height ~1.52 (arched top). Planks at local x in [0, 0.8]
    PLANK_W = 0.152  # (0.8 - 4*0.01) / 5
    GAP_W = 0.01
    # Build planks as vertical strips following the door outline
    def door_outline_y(x):
        """Return max y at given x for the door shape."""
        if x <= 0.13:
            return 1.2 + (1.52-1.2)*(1 - x/0.13)  # left arch
        elif x <= 0.4:
            return 1.52 - (1.52-1.42)*(x-0.13)/(0.4-0.13)  # arch peak down
        elif x <= 0.67:
            return 1.42 - (1.42-1.2)*(x-0.4)/(0.67-0.4)  # right arch down
        elif x <= 0.8:
            return 1.2  # straight top
        return 0
    # 5 planks with 4 gaps
    for i in range(5):
        x0 = i * (PLANK_W + GAP_W)
        x1 = x0 + PLANK_W
        # Clip to door outline
        y_top = min(door_outline_y(x0), door_outline_y(x1))
        # Build plank as a polygon following the door curve
        steps = 6
        pts = []
        for s in range(steps+1):
            x = x0 + (x1-x0)*s/steps
            y = door_outline_y(x)
            pts.append((x, y, 1.235))
        # bottom edge
        pts.extend([(x1, 0, 1.235), (x0, 0, 1.235)])
        poly(f"door_plank{i+1}", pts)
    # 4 gaps between planks
    for i in range(4):
        x0 = (i+1)*PLANK_W + i*GAP_W
        x1 = x0 + GAP_W
        y_top = min(door_outline_y(x0), door_outline_y(x1))
        steps = 6
        pts = []
        for s in range(steps+1):
            x = x0 + (x1-x0)*s/steps
            y = door_outline_y(x)
            pts.append((x, y, 1.235))
        pts.extend([(x1, 0, 1.235), (x0, 0, 1.235)])
        poly("door_gap", pts)
    # Frame around doorway (at local coordinates, will be translated by animation)
    # Make frame about twice as wide (0.08 instead of 0.04) for readability against cream wall
    # Left vertical frame
    rect("door_frame", -0.08, 0, 0, 1.52, 1.235)
    # Right vertical frame
    rect("door_frame", 0.8, 0, 0.88, 1.52, 1.235)
    # Top horizontal frame - follows the arch, 0.08 tall
    for s in range(20):
        x0 = s/20*0.8
        x1 = (s+1)/20*0.8
        y0 = door_outline_y(x0)
        y1 = door_outline_y(x1)
        rect("door_frame", x0, y0, x1, y0+0.08, 1.235)
    # Bottom frame, 0.08 tall
    rect("door_frame", -0.08, 0, 0.88, 0.08, 1.235)

    disc("knob", 0.67, 0.72, 1.245, 0.045, 0.045)
    for wx in (3.0, 3.75):
        rect("trim", wx-0.04, 0.79, wx+0.56, 1.54, 1.22); rect("glow", wx+0.03, 0.86, wx+0.49, 1.47, 1.23)
        rect("trim", wx+0.24, 0.86, wx+0.28, 1.47, 1.24); rect("trim", wx+0.03, 1.15, wx+0.49, 1.19, 1.24)
        rect("wood", wx-0.1, 0.62, wx+0.62, 0.8, 1.3)
        for i in range(14):
            disc(rng_door.choice(["cloth3", "leaf", "yellow"]), wx-0.06+i*0.052, 0.83+rng_door.uniform(-0.02, 0.05), 1.32, 0.05, 0.05, 7)

    # laundry line
    for px in (4.75, 6.95):
        rect("wood", px-0.04, 0, px+0.04, 1.75, 1.0)
    rope = lambda x: 1.7-0.14*math.sin(math.pi*(x-4.75)/2.2)
    for i in range(16):
        a, b = 4.75+i*0.1375, 4.75+(i+1)*0.1375
        poly("trim", [(a, rope(a), 1.01), (b, rope(b), 1.01), (b, rope(b)+0.018, 1.01), (a, rope(a)+0.018, 1.01)])
    for mat, x, w, h in [("cloth1", 4.95, 0.55, 0.75), ("cloth2", 5.62, 0.45, 0.55), ("cloth3", 6.2, 0.55, 0.65)]:
        poly(mat, [(x, rope(x), 1.03), (x+w, rope(x+w), 1.03), (x+w+0.09, rope(x+w)-h, 1.03),
                   (x+w*0.55, rope(x)-h+0.07, 1.03), (x+0.06, rope(x)-h-0.02, 1.03)], (-0.2, 0.3, 0.93))

    # ------------------------------------------------------------------ trees and bushes
    # Big tree on left: trunk with root flare, bends right then curves back, forks at y=2.3 into 3 main branches
    # Trunk: base at (-4.2, 0, z=0.2), root flare, leans right (toward cottage) to y=1.5, then curves back left
    limb([(-4.2, 0.0, 0.48), (-4.15, 0.5, 0.38), (-4.05, 1.0, 0.30), (-3.95, 1.5, 0.22), (-4.0, 2.0, 0.16), (-4.05, 2.3, 0.12)], 0.2, "bark")
    # Fork at y=2.3 (x=-4.05, w=0.12) — 3 main branches rise into canopy with gentle S-curves (2-3 segments each)
    # Main branch 1: sweeps left and up - gentle S-curve
    limb([(-4.05, 2.3, 0.12), (-4.4, 2.8, 0.09), (-4.8, 3.3, 0.07), (-5.3, 3.9, 0.05), (-5.7, 4.6, 0.03), (-5.9, 5.1, 0.02)], 0.21, "bark")
    # Main branch 2: sweeps up and slightly right (toward cottage) - gentle S-curve
    limb([(-4.05, 2.3, 0.12), (-3.7, 2.85, 0.09), (-3.3, 3.4, 0.07), (-2.9, 3.9, 0.05), (-2.6, 4.6, 0.03), (-2.4, 5.1, 0.02)], 0.21, "bark")
    # Main branch 3: sweeps up and back (toward camera / positive z) - gentle S-curve
    limb([(-4.05, 2.3, 0.12), (-3.9, 2.85, 0.09), (-3.7, 3.4, 0.07), (-3.5, 3.9, 0.05), (-3.4, 4.6, 0.03), (-3.35, 5.1, 0.02)], 0.22, "bark")
    # Side branch 1: lower left (from trunk at y=1.5) - gentle curve
    limb([(-3.95, 1.5, 0.22), (-4.25, 1.75, 0.14), (-4.6, 2.05, 0.09), (-4.9, 2.3, 0.06)], 0.21, "bark")
    # Side branch 2: lower right (from trunk at y=1.5) - gentle curve
    limb([(-3.95, 1.5, 0.22), (-3.65, 1.75, 0.14), (-3.3, 2.05, 0.09), (-3.0, 2.3, 0.06)], 0.21, "bark")
    # Side branch 3: mid left (from trunk at y=2.0) - gentle curve
    limb([(-4.0, 2.0, 0.16), (-4.3, 2.25, 0.11), (-4.65, 2.5, 0.07), (-4.95, 2.75, 0.05)], 0.21, "bark")
    # Outer canopy clumps (leaf material) - sun-facing (upper left) brightest, lower/right mid-tone
    # Positions: x (left to right), y (height), z (depth), scale
    for c in [(-4.2, 3.9, 0, 1.2), (-5.3, 3.25, 0.2, 0.9), (-3.1, 3.3, 0.3, 0.85), (-4.8, 4.8, -0.2, 0.85),
              (-3.4, 4.55, -0.1, 0.8), (-4.0, 3.0, 0.5, 0.75)]:
        clump(*c, n=int(1200*c[3]**2), size=0.11, rng=rng_trees)
    # Inner canopy clumps (leafDeep material) - slightly smaller, set further inside for depth
    # Deep cool green (2e5141 sun / 1c3530 shade) so inside reads dark
    # Camera at z=13.5: positive z = toward camera. Inner must be BEHIND (lower z) outer to be covered.
    for c in [(-4.1, 3.7, -0.15, 1.0), (-5.0, 3.1, 0.05, 0.75), (-3.3, 3.1, 0.15, 0.7), (-4.5, 4.5, -0.4, 0.7),
              (-3.5, 4.3, -0.2, 0.65), (-3.9, 2.9, 0.3, 0.6)]:
        clump(*c, n=int(1200*c[3]**2), size=0.09, mat="leafDeep", rng=rng_trees)
    limb([(7.6, 0, 0.2), (7.55, 2.0, 0.09)], -4)
    for c in [(7.6, 2.5, -4, 0.9), (6.9, 2.0, -3.9, 0.65), (8.3, 2.1, -3.9, 0.7)]:
        clump(*c, n=int(700*c[3]**2), size=0.12, rng=rng_trees)
    for gx, gz in [(-13, -13), (-8, -16), (-1.5, -18), (2, -11), (10, -14), (15, -10)]:
        for _ in range(rng_bushes.randint(3, 6)):
            r = rng_bushes.uniform(0.4, 1.5)
            clump(gx+rng_bushes.uniform(-2, 2), r*rng_bushes.uniform(0.6, 1.3), gz+rng_bushes.uniform(-1, 1), r, int(300*r), 0.15, "bush", rng=rng_bushes)

    # ------------------------------------------------------------------ FOREGROUND BUSH CLUMPS (frame bottom corners)
    # 35mm FOV: at f=0.4 (z≈8.9, ~4.6m ahead of cam start), frame half-width ≈ 2.38.
    # Left frame edge x≈-2.36, right edge x≈2.42. Stone path at z=8.9 is [-1.55, 0.11].
    # Place bushes at frame edges, low (y≈0.1-0.15), radius 0.25-0.45 for ≤20% frame coverage.
    # REMOVED: three foreground bush clumps at z=8.9 per request

    # ------------------------------------------------------------------ grass and flowers
    def blocked(x, z):
        if 1.0 < x < 4.6 and -1.4 < z < 1.5: return True
        s = min(1, max(0, (z-1.2)/9))
        return z > 1.2 and abs(x-(2.2-2.6*s+0.9*math.sin(s*4.7))) < 0.4+0.5*s
    made = 0
    # 5 blade materials: blade1 (deep cool blue-green) through blade5 (warm sunlit yellow-green)
    # REVERSED: camera at z=13.5, so near-camera (high z ~8-10) = darkest (blade1, blade2);
    # middle field (lower z ~-6 to 4) = lighter (blade4, blade5)
    blade_mats = ["blade1", "blade2", "blade3", "blade4", "blade5"]
    while made < 1100:
        x, z = rng_grass.uniform(-10, 10), rng_grass.uniform(-6, 10)
        if blocked(x, z): continue
        # Pick blade material based on z position: REVERSED - dark at high z (near camera), light at low z (far)
        # z ranges roughly -6 to 10, map to 0-4 index where 0=dark (blade1), 4=light (blade5)
        z_norm = (10 - z) / 16  # 0 at z=10 (near cam), 1 at z=-6 (far)
        mat_idx = max(0, min(4, int(z_norm * 4.5)))  # 0-4
        mat_idx = max(0, min(4, mat_idx))
        blade_mat = blade_mats[mat_idx]
        # Foreground denser: double blades for z > 8, taller (up to ~0.45)
        # Foreground blades (z > 8) use blade2 and blade3 (not blade1) to sit close to new ground colour
        if z > 8:
            n_blades = rng_grass.randint(12, 18)  # ~2x density
            h = rng_grass.uniform(0.08, 0.45) if rng_grass.random() < 0.4 else rng_grass.uniform(0.15, 0.35)
            blade_mat = rng_grass.choice(["blade2", "blade3"])
        else:
            n_blades = rng_grass.randint(6, 9)
            h = rng_grass.uniform(0.04, 0.30) if rng_grass.random() < 0.4 else rng_grass.uniform(0.08, 0.22)
        for _ in range(n_blades):
            # Spread foreground clumps: 2-3x radius for soft carpet (not tufts)
            spread = rng_grass.uniform(2.0, 3.0) if z > 8 else 1.0
            bx, bz = x+rng_grass.uniform(-0.12*spread, 0.12*spread), z+rng_grass.uniform(-0.07*spread, 0.07*spread)
            # Slight lean in wind direction (positive x)
            lean = h * rng_grass.uniform(0.15, 0.45)
            # Half as wide: 0.011 instead of 0.022
            tri(blade_mat, (bx-0.011, 0, bz), (bx+0.011, 0, bz), (bx+lean, h, bz), (-0.3, 0.8, 0.5))
        made += 1
    made = 0
    while made < 35:  # half as many (70 -> 35)
        x, z = rng_flowers.uniform(-8, 8), rng_flowers.uniform(0, 8.5)
        if blocked(x, z): continue
        mat = rng_flowers.choice(["white", "white", "yellow", "cloth3"])
        for _ in range(7):
            disc(mat, x+rng_flowers.uniform(-0.3, 0.3), rng_flowers.uniform(0.14, 0.27), z+rng_flowers.uniform(-0.15, 0.15), 0.0245, 0.021, 6)  # ~0.7x size
        made += 1


    # ------------------------------------------------------------------ FOREGROUND FLOWER CLUSTERS (toned down: half count, 0.7x size)
    # Use rng_flowers (seed 104) - no need for separate seed call

    # Dense flower patches in the near foreground
    flower_patches = [
        (-7.0, -4.0, 1.5, 12),  # half count
        (-3.8, -5.0, 1.2, 10),
        (0.0, -5.2, 1.4, 11),
        (4.0, -4.8, 1.4, 11),
        (7.0, -3.8, 1.5, 12),
    ]

    for cx, cz, radius, count in flower_patches:
        for _ in range(count):
            x = cx + rng_flowers.uniform(-radius, radius)
            z = cz + rng_flowers.uniform(-0.65, 0.65)

            if blocked(x, z):
                continue

            height = rng_flowers.uniform(0.28, 0.75)
            size = rng_flowers.uniform(0.055, 0.105) * 0.7  # 0.7x size

            # REVERSED: high z (near cam) = dark, low z (far) = light
            z_norm = (10 - z) / 16
            mat_idx = max(0, min(4, int(z_norm * 4.5)))
            mat_idx = max(0, min(4, mat_idx))
            stem_mat = blade_mats[mat_idx]
            lean = rng_flowers.uniform(-0.12, 0.12)

            tri(
                stem_mat,
                (x-0.011, 0, z),
                (x+0.011, 0, z),
                (x+lean, height, z),
                (-0.3, 0.8, 0.5)
            )

            flower_mat = rng_flowers.choice([
                "white", "white", "yellow", "cloth3"
            ])

            petals = rng_flowers.randint(6, 8)

            for k in range(petals):
                a = k * math.tau / petals
                disc(
                    flower_mat,
                    x + size*0.85*math.cos(a),
                height + size*0.85*math.sin(a),
                z + 0.015,
                size*0.58,
                size*0.48,
                8
            )

        disc(
            "yellow",
            x,
            height,
            z + 0.025,
            size*0.32,
            size*0.32,
            10
        )

    # ------------------------------------------------------------------ details
    for _ in range(38):   # leaf sprigs around the big tree
        a = rng_details.uniform(0, math.tau)
        clump(-4.2+1.85*math.cos(a)*rng_details.uniform(0.85, 1.1), 3.9+1.45*math.sin(a)*rng_details.uniform(0.85, 1.1),
              0.1, rng_details.uniform(0.16, 0.32), 45, 0.09)
    x = 1.2   # stone footing
    while x < 4.4:
        w = rng_details.uniform(0.09, 0.17)
        if not 1.7 < x+w < 2.65:
            disc("stone", x+w, rng_details.uniform(0.08, 0.13), 1.27, w, rng_details.uniform(0.09, 0.13), 9)
        x += w*1.8
    for bx in (1.2, 4.3):
        rect("wood", bx, 0.1, bx+0.1, 2.15, 1.25)
    rect("wood", 1.2, 1.68, 4.4, 1.76, 1.25)
    for _ in range(260):   # ivy
        t = rng_details.random()**1.4
        disc("leaf", 1.22+rng_details.uniform(-0.1, 0.42)*(1-t*0.6), t*1.9, 1.29+rng_details.random()*0.04, 0.06, 0.045, 6)

    # ------------------------------------------------------------------ cottage overgrowth (new rng_overgrowth)
    # Ivy on left wall (x=1.2): climbing band of small leaf clumps from ground up to just under roof edge,
    # thicker at bottom. Wall spans y=[0, 2.2], z=[-1.2, 1.2]. Roof edge at y≈2.2.
    for _ in range(120):
        # t=0 at ground, t=1 at roof edge. Bias toward bottom: t^0.5 gives more near ground.
        t = rng_overgrowth.random()**0.5
        y = t * 2.0  # up to just under roof (y=2.0)
        z = rng_overgrowth.uniform(-1.1, 1.1)  # across wall width
        # Slight offset from wall surface
        clump(1.22, y, z, 0.15, rng_overgrowth.randint(3, 6), 0.07, "leaf", rng=rng_overgrowth)

    # Low bushes and flowering plants hugging base of front wall on both sides of door
    # Door spans x=[1.75, 2.55] at z=1.22. Wall spans x=[1.2, 4.4] at z=1.2.
    # Bushes on left side of door (x=[1.2, 1.75]) and right side (x=[2.55, 4.4])
    # Keep at least 0.5 units from stone path center (x≈2.2) and door swing area
    for side in ("left", "right"):
        if side == "left":
            x_range = (1.35, 1.7)   # left of door, clear of path
        else:
            x_range = (2.7, 4.2)    # right of door, clear of path
        for _ in range(rng_overgrowth.randint(5, 8)):
            x = rng_overgrowth.uniform(*x_range)
            z = 1.35  # slightly in front of wall
            r = rng_overgrowth.uniform(0.2, 0.35)
            # Mix of bush and leafHi for variety
            mat = rng_overgrowth.choice(["bush", "leafHi"])
            clump(x, r*0.5, z, r, rng_overgrowth.randint(20, 35), 0.12, mat, rng=rng_overgrowth)
        # Add a few flowering plants among the bushes
        for _ in range(rng_overgrowth.randint(2, 4)):
            x = rng_overgrowth.uniform(*x_range)
            z = 1.4 + rng_overgrowth.uniform(-0.1, 0.1)
            h = rng_overgrowth.uniform(0.3, 0.6)
            # Stem from blade materials (reversed: near = darker)
            blade_mat = rng_overgrowth.choice(["blade2", "blade3"])
            lean = rng_overgrowth.uniform(-0.08, 0.08)
            tri(blade_mat, (x-0.011, 0, z), (x+0.011, 0, z), (x+lean, h, z), (-0.3, 0.8, 0.5))
            # Flower head
            flower_mat = rng_overgrowth.choice(["white", "yellow", "cloth3"])
            for k in range(rng_overgrowth.randint(5, 7)):
                a = k * math.tau / rng_overgrowth.randint(5, 7)
                disc(flower_mat, x + 0.06*math.cos(a), h + 0.06*math.sin(a), z + 0.015, 0.04, 0.03, 8)
            disc("yellow", x, h, z + 0.02, 0.02, 0.02, 8)

    # Small leafy plants at cottage corners (4 corners)
    # Corners: front-left (1.2, 1.2), front-right (4.4, 1.2), back-left (1.2, -1.2), back-right (4.4, -1.2)
    for cx, cz in [(1.2, 1.2), (4.4, 1.2), (1.2, -1.2), (4.4, -1.2)]:
        for _ in range(rng_overgrowth.randint(2, 4)):
            x = cx + rng_overgrowth.uniform(-0.3, 0.3)
            z = cz + rng_overgrowth.uniform(-0.3, 0.3)
            # Stay clear of door (front wall, x in [1.75, 2.55]) and path
            if cz == 1.2 and 1.7 < x < 2.7:
                continue
            r = rng_overgrowth.uniform(0.15, 0.25)
            clump(x, r*0.4, z, r, rng_overgrowth.randint(8, 15), 0.08, "leaf", rng=rng_overgrowth)

    # cat, right of the door; its head is separate so it can tilt
    CATX = 2.92
    disc("cat", CATX, 0.25, 1.75, 0.19, 0.25)
    for i in range(9):
        disc("cat", CATX+0.18+0.045*i, 0.08+0.004*i*i, 1.74, 0.05, 0.045, 8)
    clone("cathead", "cat"); clone("cateyes", "trim")
    disc("cathead", 0, 0.1, 1.77, 0.14, 0.12)                 # relative to the neck
    for dx in (-0.09, 0.09):
        tri("cathead", (dx-0.06, 0.17, 1.78), (dx+0.06, 0.17, 1.78), (dx*1.3, 0.32, 1.78))
    for dx in (-0.05, 0.05):
        disc("cateyes", dx, 0.12, 1.8, 0.015, 0.022, 8)
    for _ in range(260):   # tall grass in front
        x, z = rng_grass.uniform(-8, 8), rng_grass.uniform(4, 7.5)
        if blocked(x, z): continue
        # REVERSED: high z (near cam) = dark, low z (far) = light
        z_norm = (10 - z) / 16
        mat_idx = max(0, min(4, int(z_norm * 4.5)))
        mat_idx = max(0, min(4, mat_idx))
        blade_mat = blade_mats[mat_idx]
        for k in range(7):
            bx, h = x+rng_grass.uniform(-0.12, 0.12), rng_grass.uniform(0.12, 0.35)
            lean = h * rng_grass.uniform(0.15, 0.45)
            tri(blade_mat, (bx-0.011, 0, z), (bx+0.011, 0, z), (bx+lean, h, z), (-0.3, 0.8, 0.5))
    for cx, cy, cz, r in [(-4.8, 5.1, 0.7, 0.7), (-3.7, 4.8, 0.8, 0.55), (-5.4, 3.9, 0.9, 0.5),
                          (7.2, 2.9, -3.2, 0.45), (-9, 1.6, -12, 0.9)]:
        clump(cx, cy, cz, r, int(330*r), 0.09, "leafHi", rng=rng_trees)
    limb([(-8.6, 7.6, 0.14), (-7.2, 6.9, 0.08), (-6.2, 6.8, 0.02)], 1.0)   # overhanging branch
    for c in [(-7.8, 7.4, 1.1, 0.85), (-6.8, 7.55, 1.1, 0.6), (-7.6, 6.5, 1.2, 0.5), (-5.9, 7.0, 1.1, 0.38)]:
        clump(*c, n=int(520*c[3]), size=0.15, mat="fg", rng=rng_trees)
    for x0, x1 in [(-5.4, -3.0), (3.4, 5.4)]:   # corner plants
        for _ in range(130):
            x, z = rng_grass.uniform(x0, x1), rng_grass.uniform(5.8, 7.0)
            # REVERSED: high z (near cam) = dark, low z (far) = light
            z_norm = (10 - z) / 16
            mat_idx = max(0, min(4, int(z_norm * 4.5)))
            mat_idx = max(0, min(4, mat_idx))
            blade_mat = blade_mats[mat_idx]
            h, lean = rng_grass.uniform(0.35, 1.0), rng_grass.uniform(-0.3, 0.45)
            tri(blade_mat, (x-0.025, 0, z), (x+0.025, 0, z), (x+lean*h, h, z), (-0.3, 0.8, 0.5))
        for _ in range(16):
            x, z, h = rng_details.uniform(x0, x1), rng_details.uniform(6.0, 7.0), rng_details.uniform(0.55, 1.0)
            rect("fg", x-0.008, 0, x+0.008, h, z)
            col = rng_details.choice(["white", "yellow", "cloth3"])
            for k in range(6):
                disc(col, x+0.055*math.cos(k), h+0.04*math.sin(k), z+0.01, 0.042, 0.03, 8)
            disc("yellow", x, h, z+0.02, 0.025, 0.02, 8)
    for i in range(10):   # fence
        x, h, lean = -2.7+i*0.4, rng_details.uniform(0.55, 0.72), rng_details.uniform(-0.04, 0.04)
        poly("wood", [(x-0.045, 0, -1.5), (x+0.045, 0, -1.5), (x+0.045+lean, h, -1.5),
                      (x+lean, h+0.07, -1.5), (x-0.045+lean, h, -1.5)])
    for y in (0.25, 0.48):
        poly("wood", [(-2.8, y, -1.47), (1.0, y+0.04, -1.47), (1.0, y+0.1, -1.47), (-2.8, y+0.06, -1.47)])

# ------------------------------------------------------------------ indoor scene (SHOT 2)
if SHOT == "2":
    # Room dimensions: 4 wide (-2 to 2), 3 deep (0 to -3), 2.5 tall (0 to 2.5)
    # Helper for quads in XZ plane (floor/ceiling)
    def rect_xz(m, x0, z0, x1, z1, y, n=None):
        poly(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], n)
    # Helper for quads in YZ plane (left/right walls)
    def rect_yz(m, y0, z0, y1, z1, x, n=None):
        poly(m, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], n)
    # Helper for quads in XY plane (back/front walls)
    def rect_xy(m, x0, y0, x1, y1, z, n=None):
        poly(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], n)

    # Warm wooden floor (XZ plane at y=0)
    flat("floor", PALETTE["room_floor"])
    rect_xz("floor", -2.0, 0.0, 2.0, -3.0, 0.0, (0, 1, 0))

    # Ceiling (XZ plane at y=2.5)
    flat("wall_cream", PALETTE["room_wall_cream"])
    rect_xz("wall_cream", -2.0, 0.0, 2.0, -3.0, 2.5, (0, -1, 0))

    # Back wall (XY plane at z=-3)
    rect_xy("wall_cream", -2.0, 0.0, 2.0, 2.5, -3.0, (0, 0, 1))

    # Left wall (YZ plane at x=-2) - with window opening y=0.7 to 1.2
    rect_yz("wall_cream", 1.2, 0.0, 2.5, -3.0, -2.0, (1, 0, 0))  # above window
    rect_yz("wall_cream", 0.0, 0.0, 0.7, -3.0, -2.0, (1, 0, 0))  # below window

    # Right wall (YZ plane at x=2)
    rect_yz("wall_cream", 0.0, 0.0, 2.5, -3.0, 2.0, (-1, 0, 0))

    # Window on left wall - glass pane at x=-2.01 (slightly in front of wall)
    flat("window_glass", PALETTE["white"])
    rect_yz("window_glass", 0.7, 0.0, 1.2, -3.0, -2.01, (1, 0, 0))

    # Window frame (trim) around the window opening
    flat("trim", PALETTE["trim"])
    # Left frame (vertical at z=0)
    rect_yz("trim", 0.7, 0.0, 1.2, -0.02, -2.02, (1, 0, 0))
    # Right frame (vertical at z=-3)
    rect_yz("trim", 0.7, -3.0, 1.2, -3.02, -2.02, (1, 0, 0))
    # Top frame (horizontal at y=1.2)
    rect_xy("trim", -2.0, 1.16, -2.0, 1.2, -3.0, (1, 0, 0))  # along back edge
    rect_xy("trim", -2.0, 1.16, -2.0, 1.2, 0.0, (1, 0, 0))   # along front edge
    # Bottom frame (horizontal at y=0.7)
    rect_xy("trim", -2.0, 0.7, -2.0, 0.74, -3.0, (1, 0, 0))
    rect_xy("trim", -2.0, 0.7, -2.0, 0.74, 0.0, (1, 0, 0))

    # Window glow (emissive) behind the glass - at x=-2.03
    flat("window_glow", PALETTE["room_window_glow"])
    rect_yz("window_glow", 0.7, 0.0, 1.2, -3.0, -2.03, (1, 0, 0))

    # Small wooden table in middle
    toon("table_top", PALETTE["wood_sun"], PALETTE["wood_shade"], 9)
    toon("table_leg", PALETTE["room_table_leg_sun"], PALETTE["room_table_leg_shade"], 9)
    # Table top
    box("table_top_geo", "table_top", [1.0, 0.05, 0.7], [0, 0.75, -1.5])
    # Table legs
    for lx, lz in [(-0.4, -1.85), (0.4, -1.85), (-0.4, -1.15), (0.4, -1.15)]:
        box(f"table_leg_{lx}_{lz}", "table_leg", [0.06, 0.7, 0.06], [lx, 0.35, lz])

    # Teapot on table
    toon("teapot", PALETTE["roofB_sun"], PALETTE["roofB_shade"], 7)
    box("teapot_body", "teapot", [0.2, 0.18, 0.2], [0, 0.95, -1.5])
    # Teapot spout
    box("teapot_spout", "teapot", [0.1, 0.04, 0.06], [0.25, 0.95, -1.5], 0.0)
    # Teapot handle
    box("teapot_handle", "teapot", [0.04, 0.1, 0.04], [-0.22, 1.0, -1.5])
    # Teapot lid
    box("teapot_lid", "teapot", [0.14, 0.04, 0.14], [0, 1.12, -1.5])

    # Camera for indoor scene - fixed, looking into room
    # (CAM already set at top)

# ------------------------------------------------------------------ animation
times = [i/FPS for i in range(FPS*DUR+1)]
tracks = []
def track(node, prop, fn):
    tracks.append({"path": ["nodes", node, prop],
                   "keys": [[round(t, 5), [round(float(v), 5) for v in fn(t)]] for t in times]})

if SHOT == "1":
    # girl, built at the origin so she can walk
    clone("g_dress", "dress", sway=0.06, top=0.92); clone("g_skin", "skin")
    clone("g_hair", "hair"); clone("g_lock", "hair", sway=0.14, top=1.0)
    clone("g_hat", "hat"); clone("g_band", "dress"); clone("g_ribbon", "dress", sway=0.18, top=1.2)
    clone("g_armL", "skin"); clone("g_armR", "skin")
    for side, dx in (("L", -0.08), ("R", 0.08)):
        clone("g_leg"+side, "skin"); clone("g_shoe"+side, "hair")
        rect("g_leg"+side, dx-0.035, 0.08, dx+0.035, 0.4, 0)
        disc("g_shoe"+side, dx, 0.08, 0.01, 0.065, 0.05)
    poly("g_dress", [(-0.3, 0.32, 0.02), (0.32, 0.36, 0.02), (0.13, 0.92, 0.02), (-0.13, 0.92, 0.02)])
    for k, tag in ((-1, "L"), (1, "R")):   # arms are relative to the shoulder so they can swing
        poly("g_arm"+tag, [(0, 0.01, 0.01), (k*0.05, -0.01, 0.01), (k*0.19, -0.35, 0.01), (k*0.14, -0.37, 0.01)])
    disc("g_hair", 0, 1.05, 0.04, 0.17, 0.18)
    poly("g_lock", [(-0.08, 1.0, 0.05), (0.08, 1.0, 0.05), (0.03, 0.72, 0.05), (-0.06, 0.75, 0.05)])
    disc("g_hat", 0, 1.17, 0.06, 0.34, 0.11, 24)
    disc("g_hat", 0, 1.24, 0.07, 0.17, 0.13, 20)
    rect("g_band", -0.165, 1.19, 0.165, 1.235, 0.09)
    poly("g_ribbon", [(0.03, 1.18, 0.1), (0.09, 1.18, 0.1), (0.17, 0.99, 0.1), (0.11, 1.02, 0.1)])
    poly("g_ribbon", [(-0.01, 1.18, 0.1), (0.05, 1.18, 0.1), (0.07, 0.95, 0.1), (0.01, 0.99, 0.1)])

    # head/neck for g_skin
    disc("g_skin", 0, 0.95, 0.02, 0.11, 0.13)        # neck
    disc("g_skin", 0, 1.08, 0.03, 0.14, 0.12)        # head

    # girl's shadow: soft low-contrast flat disc
    flat("g_shadow", PALETTE["girl_shadow"])  # 2f5a2a
    disc("g_shadow", 0, 0.12, 0, 0.245, 0.084)

    def ease(t, a, b):
        u = min(1, max(0, (t-a)/(b-a)))
        return u*u*(3-2*u)
    def walk(t):
        e, s = ease(t, 0.5, 7.0), ease(t, 7.0, 9.0)   # to the door, then into the doorway (inside by 9s)
        # Walk phase mv: trapezoidal — ease in 0.6s, constant, ease out 0.8s before door
        if t < 0.5:
            mv_walk = 0.0
        elif t < 1.1:
            mv_walk = ease(t, 0.5, 1.1)
        elif t < 6.2:
            mv_walk = 1.0
        elif t < 7.0:
            mv_walk = 1.0 - ease(t, 6.2, 7.0)
        else:
            mv_walk = 0.0
        # Doorway phase mv: triangular (original shape)
        if t < 7.0:
            mv_entry = 0.0
        elif t < 9.0:
            v = (t - 7.0) / 2.0
            mv_entry = min(1.0, 9.0 * v * (1.0 - v))
        else:
            mv_entry = 0.0
        mv = max(mv_walk, mv_entry)
        # follow stone path centre line exactly: cx = 2.2 - 2.6*s + 0.9*sin(s*4.7) where s = clamp((z-1.2)/9, 0, 1)
        # Walk phase: z goes from 10.2 down to 1.28 at t=7.0 (was 1.2, now 1.28 to stand in front of doorway at z=1.22)
        # Hold at 1.28 from t=7.0 to 8.0, then cottage_entry() takes her inside
        if t < 7.0:
            z = 10.2 - 9.0*e - 0.27*s
        else:
            # At t >= 7.0, hold at 1.28 (cottage_entry adds negative offset to move inside after 8.0)
            z = 1.28
        sp = max(0.0, min(1.0, (z - 1.2) / 9.0))
        x = 2.2 - 2.6*sp + 0.9*math.sin(sp * 4.7)
        ph = (3.04*e + 0.27*s)/0.23*math.pi
        # Walking direction unit vector (forward = toward cottage)
        if t < 7.0:
            dx_dsp = -2.6 + 4.23*math.cos(sp * 4.7)
            dz_dsp = 9.0
            length = math.hypot(dx_dsp, dz_dsp)
            tx = -dx_dsp / length
            tz = -dz_dsp / length
        else:
            tx, tz = 0.0, -1.0
        return (x, z, ph, mv, tx, tz)
    def cottage_entry(t):
        # Move girl into cottage (negative z, away from camera) between 8.0-8.5
        return -1.0 * ease(t, 8.0, 8.5)

    def body(t):
        x, z, ph, mv, tx, tz = walk(t)
        # Body bob: ~0.025 twice per stride, highest when a leg passes under (ph=0,π)
        y_bob = 0.025 * abs(math.cos(ph)) * mv
        return (x, y_bob, z + cottage_entry(t))
    for part in ("dress", "skin", "hair", "lock", "hat", "band", "ribbon"):
        track("m_g_"+part, "translation", body)
    # girl's shadow follows x,z only
    track("m_g_shadow", "translation", lambda t: (body(t)[0], 0, body(t)[2]))
    for side, k in (("L", 1), ("R", -1)):
        def leg(t, k=k):
            x, z, ph, mv, tx, tz = walk(t)
            swing = max(0, k*math.sin(ph))      # 1 while this leg swings forward
            y_lift = 0.04 * swing * mv          # small lift only while foot swings forward
            fwd = 0.06 * k * math.sin(ph) * mv  # forward/back along walking direction, legs out of phase
            return (x + fwd*tx, y_lift, z + cottage_entry(t) + fwd*tz)
        track("m_g_leg"+side, "translation", leg)
        track("m_g_shoe"+side, "translation", leg)
    for tag, k in (("L", -1), ("R", 1)):
        def shoulder(t, k=k):
            x, y, z = body(t)
            return (x+k*0.12, y+0.87, z)
        def swing(t, k=k):
            x, z, ph, mv, tx, tz = walk(t)
            # ±18 degrees (0.314 rad), opposite to legs (k has opposite sign), slight lag (~0.15 rad)
            # Axis is horizontal and perpendicular to walking direction (tz, 0, -tx) so arms swing
            # forward and back instead of sideways (like wings).
            a = 0.314 * k * math.sin(ph - 0.15) * mv
            sa = math.sin(a/2)
            return (tz*sa, 0.0, -tx*sa, math.cos(a/2))
        track("m_g_arm"+tag, "translation", shoulder)
        track("m_g_arm"+tag, "rotation", swing)

    # --- secondary motion: hair, ribbon, dress ---
    # hair (m_g_hair) and hat ribbon (m_g_ribbon): soft sway lagging behind walk + slow wind sway
    # dress (m_g_dress): small side-to-side swing in time with steps
    # all rotations pivot around top of each part (origin at top); small angles (few degrees)
    def hair_sway(t):
        x, z, ph, mv, tx, tz = walk(t)
        # walk sway lags slightly (phase offset ~0.15 rad), scaled by mv; wind sway continues when stopped
        walk_sway = 0.035 * math.sin(ph - 0.15) * mv      # ~2 deg, lags walk
        wind_sway = 0.025 * math.sin(t * 0.7 + 1.3)        # ~1.4 deg, slow wind
        a = walk_sway + wind_sway
        return (0, 0, math.sin(a/2), math.cos(a/2))
    track("m_g_hair", "rotation", hair_sway)
    track("m_g_lock", "rotation", hair_sway)  # lock follows hair

    def ribbon_sway(t):
        x, z, ph, mv, tx, tz = walk(t)
        # ribbon has more sway, lags more, plus wind
        walk_sway = 0.05 * math.sin(ph - 0.25) * mv       # ~2.9 deg, lags more
        wind_sway = 0.035 * math.sin(t * 0.7 + 2.1)       # ~2 deg, slow wind, different phase
        a = walk_sway + wind_sway
        return (0, 0, math.sin(a/2), math.cos(a/2))
    track("m_g_ribbon", "rotation", ribbon_sway)
    track("m_g_band", "rotation", ribbon_sway)  # band follows ribbon

    def dress_sway(t):
        x, z, ph, mv, tx, tz = walk(t)
        # Gentle side-to-side rock of the dress and torso, ±2 degrees (0.035 rad), once per stride
        a = 0.035 * math.sin(ph) * mv   # ~2 deg, once per stride
        return (0, 0, math.sin(a/2), math.cos(a/2))
    track("m_g_dress", "rotation", dress_sway)


    # the door swings open and the cat tilts its head to watch; door closes behind her by 9.2s
    door_scale = lambda t: (1-0.78*ease(t, 5.7, 6.6) + 0.78*ease(t, 8.4, 9.2), 1, 1)
    # Door planks, gaps, and knob animate; door frame was built at hinge-relative local coords
    # so it needs fixed translation but NO scale (stays in doorway, never squashes)
    for part in ("m_door_plank1", "m_door_plank2", "m_door_plank3", "m_door_plank4", "m_door_plank5",
                 "m_door_gap", "m_knob"):
        track(part, "translation", lambda t: (1.75, 0, 0))
        track(part, "scale", door_scale)
    track("m_door_frame", "translation", lambda t: (1.75, 0, 0))
    def tilt(t):
        a = 0.35*ease(t, 5.9, 6.5)
        return (0, 0, math.sin(a/2), math.cos(a/2))
    for part in ("m_cathead", "m_cateyes"):
        track(part, "translation", lambda t: (CATX, 0.46, 0))
        track(part, "rotation", tilt)

    # smoke: overlapping puffs that fade into the sky
    geometry["puff"] = {"std": "sphere", "radius": 1}
    white, sky = C(PALETTE["puff_white"]), C(PALETTE["puff_sky"])
    for i in range(18):
        name = "puff%d" % i
        materials[name] = {"program": "flat", "inputs": {"col": white, "mist": white, "mist_h": 0.0}}
        nodes.append({"name": name, "type": "mesh", "geometry": "puff", "materials": [name],
                      "translation": [3.85, 4.15, 0.1], "visible_shadow": False})
        ph = lambda t, i=i: (t/5 + i/18) % 1
        track(name, "translation", lambda t, ph=ph, i=i:
              (3.82+1.1*ph(t)**1.3+0.09*math.sin(9*ph(t)+i), 4.15+1.8*ph(t), 0.1+0.02*(i % 3)))
        def size(t, ph=ph, i=i):
            p = ph(t); r = (0.09+0.25*p)*min(1, p*8, (1-p)*3)*(1+0.18*math.sin(i*2.3))
            return (max(0.001, r*1.15), max(0.001, r*0.85), max(0.001, r))
        track(name, "scale", size)
        tracks.append({"path": ["materials", name, "inputs", "col"],
                       "keys": [[round(t, 5), [round(a+(b-a)*ph(t)**1.5, 5) for a, b in zip(white, sky)]] for t in times]})

    # butterflies with flapping wings
    homes = [(-1.3, 1.5, 3.0), (-0.6, 2.2, 2.5), (0.9, 1.7, 3.5), (-2.6, 1.2, 3.2)]
    WING_COL = PALETTE["butterfly_wing"]   # saturated orange
    EDGE_COL = PALETTE["butterfly_edge"]   # darker orange edge
    DOT_COL = PALETTE["butterfly_dot"]     # dark orange-brown dot
    for k, (hx, hy, hz) in enumerate(homes):
        flat("bw%d" % k, WING_COL)
        materials["bw%d" % k]["program"] = "flat_pure"
        clone("bb%d" % k, "trim")
        # edge material for wing outline
        flat("bwe%d" % k, EDGE_COL)
        materials["bwe%d" % k]["program"] = "flat_pure"
        for side, tag in ((-1, "L"), (1, "R")):
            m = "bw%d%s" % (k, tag); clone(m, "bw%d" % k)
            me = "bwe%d%s" % (k, tag); clone(me, "bwe%d" % k)
            # wider wing (~0.2 long) scaled 1.5x, with darker edge behind
            # edge (slightly larger, drawn first) - scaled 0.5x
            poly(me, [(0, 0, 0), (side*0.054, 0.081, 0), (side*0.099, 0.054, 0), (side*0.054, 0.0, 0), (side*0.072, -0.054, 0), (side*0.027, -0.063, 0)])
            # main wing (0.5x scale)
            poly(m, [(0, 0, 0), (side*0.054, 0.081, 0), (side*0.099, 0.054, 0), (side*0.054, 0.0, 0), (side*0.072, -0.054, 0), (side*0.027, -0.063, 0)])
            # darker dot near wing root
            flat("bwdot%d%s" % (k, tag), DOT_COL)
            disc("bwdot%d%s" % (k, tag), side*0.09, 0.06, 0.001, 0.03, 0.03, 6)
        disc("bb%d" % k, 0, 0, 0.02, 0.022, 0.09, 8)
        def fly(t, k=k, hx=hx, hy=hy, hz=hz):
            return (hx+0.6*math.sin(0.8*t+k*1.7), hy+0.25*math.sin(1.9*t+k)+0.05*math.sin(11*t+k), hz)
        for part in ("m_bb%d" % k, "m_bw%dL" % k, "m_bw%dR" % k, "m_bwe%dL" % k, "m_bwe%dR" % k):
            track(part, "translation", fly)
        for tag in ("L", "R"):
            track("m_bw%d%s" % (k, tag), "scale", lambda t, k=k: (0.24+0.96*abs(math.cos(10*t+k)), 1.2, 1.2))
            track("m_bwe%d%s" % (k, tag), "scale", lambda t, k=k: (0.24+0.96*abs(math.cos(10*t+k)), 1.2, 1.2))
            track("m_bwdot%d%s" % (k, tag), "translation", fly)
            track("m_bwdot%d%s" % (k, tag), "scale", lambda t: (1.2, 1.2, 1.2))

    def push(t):
        u = t/DUR; u = u*u*(3-2*u)
        # Camera back so girl starts ~3 units ahead: start z=13.5, end z=12.3
        return (-0.3 + 0.1*u, 1.15 - 0.05*u, 13.5 - 1.2*u)
    track("cam", "translation", push)

# ------------------------------------------------------------------ write scene
for mat, (P, N) in M.items():
    for key, arr, typ in [("p", np.array(P, np.float32), "vec3"), ("n", np.array(N, np.float32), "vec3"),
                          ("i", np.arange(len(P), dtype=np.uint32), "u32")]:
        arr.tofile(os.path.join(GEO, f"{mat}_{key}.bin"))
        buffers[f"{mat}_{key}"] = {"file": f"geo/{mat}_{key}.bin", "type": typ, "count": len(arr)}
    geometry["m_"+mat] = {"attributes": {"POSITION": f"{mat}_p", "NORMAL": f"{mat}_n"}, "indices": f"{mat}_i"}
    node = {"name": "m_"+mat, "type": "mesh", "geometry": "m_"+mat, "materials": [mat]}
    if mat in ("leaf", "leafHi", "fg", "bush", "grassA", "grassB", "far", "mid"): node["visible_shadow"] = False
    nodes.append(node)

if SHOT == "1":
    nodes += [
     {"name": "sun", "type": "light", "shape": "sun", "translation": STYLE["sun_translation"], "target": [0, 0, 0],
      "energy": STYLE["sun_energy"], "angle": 0.01},
     {"name": "sky", "type": "light", "shape": "environment", "energy": 1,
      "material": {"program": "sky", "inputs": {"top": C(PALETTE["sky_top"]), "low": C(PALETTE["sky_low"]),
                   "white": C(PALETTE["sky_white"]), "shade": C(PALETTE["sky_shade"])}}},
     {"name": "cam", "type": "camera", "translation": [-0.3, 1.15, 13.5], "target": [0.5, 1.0, 2.0],
      "material": {"program": "std/camera", "inputs": {"lens": 35}}}]
else:
    # Indoor lighting and camera
    flat("window_light", PALETTE["room_window_glow"])
    # Warm light from window
    nodes += [
     {"name": "window_light", "type": "light", "shape": "rectangle", "translation": [-2.1, 0.95, -1.5], "target": [0, 0.95, -1.5],
      "energy": 4.0, "size": 1.0},
     {"name": "ambient", "type": "light", "shape": "environment", "energy": 0.3,
      "material": {"program": "flat_pure", "inputs": {"col": C(PALETTE["white"])}}},
     {"name": "cam", "type": "camera", "translation": [0.7, 1.2, -0.5], "target": [-0.5, 0.95, -2.0],
      "material": {"program": "std/camera", "inputs": {"lens": 32}}}]

json.dump({"version": 2, "programs": programs, "materials": materials, "buffers": buffers,
           "geometry": geometry, "nodes": nodes, "animation": [{"name": "wind", "tracks": tracks}],
           "render": {"resolution": [1280, 720], "duration": DUR, "fps": FPS},
           "composition": {"space": "3d", "view": {"program": "std/standard"}}},
          open(os.path.join(OUT, "ghibli.json"), "w"))
print("scene written", flush=True)

# ------------------------------------------------------------------ render
import subprocess, wave
VORK = os.environ.get("VORK_BIN")

STILL = os.environ.get("STILL")
if STILL:
    subprocess.run([VORK, "render", os.path.join(OUT, "ghibli.json"), "--profile", "std/final", "--at", STILL, "--set", "resolution=960x540", "--out", "/content/still.png"], check=True)
    print("STILL DONE", flush=True)
    raise SystemExit(0)

if VORK:
    subprocess.run([VORK, "render", os.path.join(OUT, "ghibli.json"), "--profile", "std/final",
                    "--out", os.path.join(OUT, "ghibli_silent.mp4")], check=True)
else:
    print("Scene generated. Rendering skipped: VORK_BIN is not set.", flush=True)
    raise SystemExit(0)

if SHOT == "1":
    # ------------------------------------------------------------------ sound (all synthesised, original melody)
    SR = 44100
    N = SR*DUR
    mix = np.zeros((N, 2))
    rng = np.random.default_rng(5)

    def add(sig, at, pan=0.0, gain=1.0):
        i = int(at*SR); sig = sig[:max(0, N-i)]
        mix[i:i+len(sig), 0] += sig*gain*(1-pan)*0.5
        mix[i:i+len(sig), 1] += sig*gain*(1+pan)*0.5

    def smooth(x, n):
        return np.convolve(x, np.ones(n)/n, mode="same")

    def tone(midi, length, decay, harmonics=((1, 1.0), (2, 0.25), (3, 0.08))):
        t = np.arange(int(length*SR))/SR
        f = 440*2**((midi-69)/12)
        s = sum(a*np.sin(2*np.pi*f*h*t) for h, a in harmonics)
        env = np.minimum(1, t/0.012)*np.exp(-t/decay)*np.minimum(1, (length-t)/0.08)
        return s*env

    t = np.arange(N)/SR
    for ch in (0, 1):   # wind, swelling slowly
        w = smooth(smooth(rng.standard_normal(N), 40), 90)
        w /= np.abs(w).max()
        mix[:, ch] += w*(0.07+0.04*np.sin(2*np.pi*0.21*t+ch))

    for at, pan in [(0.2, -0.7), (1.7, 0.6), (3.3, -0.4), (4.6, 0.8), (7.6, -0.6)]:   # birds
        for k in range(int(rng.integers(2, 5))):
            u = np.arange(int(0.09*SR))/SR
            f = rng.uniform(2600, 3600) + 9000*u*rng.choice([-1, 1])
            chirp = np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*u/0.09)**2
            add(chirp, at+k*0.13, pan, 0.09)

    # footsteps: soft, short grass thump with light rustle (~0.15s each)
    # play at each step using walk() phase timing
    last_step = -1
    for i in range(DUR*1000):
        x, z, ph, mv, tx, tz = walk(i/1000)
        step_idx = int(ph / math.pi)
        if step_idx != last_step and mv > 0.05 and step_idx >= 0:
            u = np.arange(int(0.15*SR))/SR  # 0.15s per step
            # low gentle thump (60-80 Hz) with light rustle
            thump = np.sin(2*np.pi*70*u) * np.exp(-u/0.03)
            rustle = smooth(rng.standard_normal(len(u)), 8) * np.exp(-u/0.05) * 0.3
            step_sound = (thump + rustle) * np.sin(np.pi*u/0.15)**2
            add(step_sound, i/1000, x/5, 0.12)  # low volume, panned by x position
            last_step = step_idx

    # door creak open (5.7-6.6s)
    u = np.arange(int(0.9*SR))/SR
    creak = np.sin(2*np.pi*np.cumsum(180+120*u+25*np.sin(2*np.pi*23*u))/SR)
    creak_env = smooth(creak*(0.6+0.4*np.sin(2*np.pi*31*u)), 4) * np.sin(np.pi*u/0.9)**2
    add(creak_env, 5.7, 0.3, 0.10)

    # door close click (8.4-9.2s) - soft wooden click
    u = np.arange(int(0.12*SR))/SR
    click = np.sin(2*np.pi*220*u) * np.exp(-u/0.015)
    click_env = click * np.sin(np.pi*u/0.12)**2
    add(click_env, 8.4, 0.3, 0.08)

    for at, note in [(0.3, 74), (0.8, 79), (1.3, 83), (2.1, 81), (2.6, 79), (3.1, 76), (3.9, 74), (4.4, 76),
                     (4.9, 79), (5.5, 81), (6.4, 83), (6.8, 86), (7.2, 91), (7.8, 86)]:   # music box
        add(tone(note, 1.6, 0.5), at, 0.15, 0.2)
    for at, chord in [(0.0, (55, 62, 71)), (2.0, (52, 59, 67)), (4.0, (48, 55, 64)), (5.6, (50, 57, 66)),
                      (6.8, (55, 62, 71, 74))]:   # soft pad
        for note in chord:
            add(tone(note, 2.2, 1.4, ((1, 1.0), (2, 0.12))), at, 0.0, 0.07)

    fade = np.minimum(1, t/0.3)*np.minimum(1, (DUR-t)/0.9)
    mix *= fade[:, None]
    mix *= 0.8/np.abs(mix).max()
    with wave.open(os.path.join(OUT, "sound.wav"), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((mix*32767).astype(np.int16).tobytes())

else:
    # ------------------------------------------------------------------ indoor sound (gentle ambient)
    SR = 44100
    N = SR*DUR
    mix = np.zeros((N, 2))
    rng = np.random.default_rng(5)

    def add(sig, at, pan=0.0, gain=1.0):
        i = int(at*SR); sig = sig[:max(0, N-i)]
        mix[i:i+len(sig), 0] += sig*gain*(1-pan)*0.5
        mix[i:i+len(sig), 1] += sig*gain*(1+pan)*0.5

    def smooth(x, n):
        return np.convolve(x, np.ones(n)/n, mode="same")

    def tone(midi, length, decay, harmonics=((1, 1.0), (2, 0.25), (3, 0.08))):
        t = np.arange(int(length*SR))/SR
        f = 440*2**((midi-69)/12)
        s = sum(a*np.sin(2*np.pi*f*h*t) for h, a in harmonics)
        env = np.minimum(1, t/0.012)*np.exp(-t/decay)*np.minimum(1, (length-t)/0.08)
        return s*env

    t = np.arange(N)/SR
    # Gentle room ambience - soft wind through window
    for ch in (0, 1):
        w = smooth(smooth(rng.standard_normal(N), 80), 120)
        w /= np.abs(w).max()
        mix[:, ch] += w * 0.03 * (0.8 + 0.2*np.sin(2*np.pi*0.1*t+ch))

    # Occasional subtle creaks
    for at in [2.1, 5.4, 8.7]:
        u = np.arange(int(0.4*SR))/SR
        creak = np.sin(2*np.pi*np.cumsum(120+80*u)/SR)
        creak_env = smooth(creak, 4) * np.sin(np.pi*u/0.4)**2 * 0.05
        add(creak_env, at, 0.0, 0.08)

    # Soft music box melody (quieter, more intimate)
    for at, note in [(1.0, 72), (2.5, 76), (4.0, 79), (5.5, 77), (7.0, 74), (8.5, 76)]:
        add(tone(note, 2.0, 0.8), at, 0.0, 0.12)

    fade = np.minimum(1, t/0.5)*np.minimum(1, (DUR-t)/1.0)
    mix *= fade[:, None]
    mix *= 0.6/np.abs(mix).max()
    with wave.open(os.path.join(OUT, "sound.wav"), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((mix*32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "ghibli_silent.mp4"), "-i", os.path.join(OUT, "sound.wav"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(OUT, f"ghibli_shot{SHOT}.mp4")], check=True)
print(f"DONE: /content/ghibli_shot{SHOT}.mp4")
