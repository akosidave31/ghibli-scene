"""Jungle river scene for vork: writes /content/frame/jungle.json (10 s, 24 fps)."""
import json, math, random, os
import numpy as np
from style import C, PALETTE, STYLE, PROGRAMS

from kit import (
    toon, flat, clone,
    tri, poly, disc, rect, box, limb, clump,
    materials, buffers, geometry, nodes, M,
    write_scene, render_scene, tone, smooth, add_sound, write_wav, merge_audio_video,
)

# Random generators - one per section with its own seed
rng_ground = random.Random(300)
rng_river = random.Random(301)
rng_banks = random.Random(302)
rng_trees = random.Random(303)
rng_foliage = random.Random(304)
rng_details = random.Random(305)

OUT = os.path.expanduser("~/ghibli-scene/output")
GEO = os.path.join(OUT, "geo")
os.makedirs(GEO, exist_ok=True)
FPS = 24
DUR = 10

# ------------------------------------------------------------------ Feature toggles (layout step: only trees and canopy)
FEATURES = {
    "trees": True,
    "vines": False,
    "foreground_foliage": False,
    "flowers": False,
    "canopy": True,
}

# ------------------------------------------------------------------ Jungle palette & style overrides (do not change style.py)
JUNGLE_PALETTE = {
    # Ground
    "ground_g1":        "5d8a3e", "ground_g2":         "4a7a35",
    "ground_path":      "5d8a3e", "ground_shade":      "3a6b30",  # path same as ground to hide it
    "ground_near":      "2d5a2a",
    "ground_band_sun":  "7ab84a", "ground_band_shade": "3f6b35",
    # River water (water program: deep, shallow, sky reflection, sun glint)
    "river_deep":       "266666", "river_shallow":     "3aa8a8",
    "river_sky":        "a8d8e8", "river_glint":       "ffd878",
    # River banks
    "bank_earth":       "5d4e3a", "bank_earth_shade":  "3a2e22",
    # Jungle foliage
    "jungle_leaf_sun":  "6a9c3a", "jungle_leaf_shade": "3a5a2a",
    "jungle_leafHi_sun": "8bc34a", "jungle_leafHi_shade": "5a8c3a",
    "jungle_leafDeep_sun": "2a4a2a", "jungle_leafDeep_shade": "1a3a1a",
    "jungle_bark_sun":  "6b4a3a", "jungle_bark_shade": "3a2a22",
    "jungle_vine_sun":  "4a7a3a", "jungle_vine_shade": "2a4a2a",
    "jungle_fg_sun":    "5a8c3a", "jungle_fg_shade":   "3a5a2a",
    # Flower accents
    "jungle_white":     "fff8e8", "jungle_yellow":     "ffd23f", "jungle_pink":  "eda0a0",
    # Sky environment overrides
    "sky_top":          "1a4a5a", "sky_low":           "a8d8c8", "sky_white": "fffaf0", "sky_shade": "8abcc8",
}

JUNGLE_STYLE = {
    "sun_translation": [-10, 3, 6],   # lower, warmer sun
    "sun_energy": 3.5,                 # lower energy
}

# ------------------------------------------------------------------ Camera: low on left bank, looking along river curve
# CAM at (-12, 1.2, 4): on left bank, 1.2 high, >2 units from any object (nearest left bank ~3.8 units at t=0)
# TARGET at river center t=0.15: water fills lower-middle, curves away into distance
CAM = np.array([-12.0, 1.2, 4.0])
TARGET = np.array([-6.16, 0.5, -3.67])

# Build programs from PROGRAMS (a copy, so we can override without changing style.py)
programs = dict(PROGRAMS)

# Update kit's CAM for front-face culling
import kit
kit.CAM = CAM

# ------------------------------------------------------------------ Materials
# Ground (hide stone path by making path colour equal to ground colour)
toon("ground", JUNGLE_PALETTE["ground_g1"], JUNGLE_PALETTE["ground_shade"], 5)
materials["ground"] = {"program": "ground", "inputs": {
    "g1": C(JUNGLE_PALETTE["ground_g1"]), "g2": C(JUNGLE_PALETTE["ground_g2"]),
    "path": C(JUNGLE_PALETTE["ground_path"]), "shade": C(JUNGLE_PALETTE["ground_shade"]),
    "near": C(JUNGLE_PALETTE["ground_near"]),
    "band_sun": C(JUNGLE_PALETTE["ground_band_sun"]), "band_shade": C(JUNGLE_PALETTE["ground_band_shade"]),
}}

# River water (water program: deep center, shallow edges, sky reflection, sun glint)
from style import C as _C
# Center strip: edge = 0.0 (deep)
materials["river_deep"] = {"program": "water", "inputs": {
    "deep": _C(JUNGLE_PALETTE["river_deep"]),
    "shallow": _C(JUNGLE_PALETTE["river_shallow"]),
    "sky": _C(JUNGLE_PALETTE["river_sky"]),
    "glint": _C(JUNGLE_PALETTE["river_glint"]),
    "edge": 0.0,
}}
# Edge strips: edge = 1.0 (shallow)
materials["river_edge"] = {"program": "water", "inputs": {
    "deep": _C(JUNGLE_PALETTE["river_deep"]),
    "shallow": _C(JUNGLE_PALETTE["river_shallow"]),
    "sky": _C(JUNGLE_PALETTE["river_sky"]),
    "glint": _C(JUNGLE_PALETTE["river_glint"]),
    "edge": 1.0,
}}

# River banks
toon("bank_earth", JUNGLE_PALETTE["bank_earth"], JUNGLE_PALETTE["bank_earth_shade"], 6)

# Jungle foliage materials
toon("jungle_leaf", JUNGLE_PALETTE["jungle_leaf_sun"], JUNGLE_PALETTE["jungle_leaf_shade"], 3)
toon("jungle_leafHi", JUNGLE_PALETTE["jungle_leafHi_sun"], JUNGLE_PALETTE["jungle_leafHi_shade"], 4)
toon("jungle_leafDeep", JUNGLE_PALETTE["jungle_leafDeep_sun"], JUNGLE_PALETTE["jungle_leafDeep_shade"], 3)
toon("jungle_bark", JUNGLE_PALETTE["jungle_bark_sun"], JUNGLE_PALETTE["jungle_bark_shade"], 9)
toon("jungle_vine", JUNGLE_PALETTE["jungle_vine_sun"], JUNGLE_PALETTE["jungle_vine_shade"], 3)
toon("jungle_fg", JUNGLE_PALETTE["jungle_fg_sun"], JUNGLE_PALETTE["jungle_fg_shade"], 4)

# Flower accents
flat("jungle_white", JUNGLE_PALETTE["jungle_white"])
flat("jungle_yellow", JUNGLE_PALETTE["jungle_yellow"])
flat("jungle_pink", JUNGLE_PALETTE["jungle_pink"])

# Sway for foliage
for n, a in [("jungle_leaf", 0.012), ("jungle_leafHi", 0.012), ("jungle_leafDeep", 0.01),
             ("jungle_vine", 0.015), ("jungle_fg", 0.015)]:
    materials[n]["inputs"]["sway"] = a

# Highlight for foliage
for n in ("jungle_leaf", "jungle_leafHi", "jungle_leafDeep", "jungle_vine", "jungle_fg"):
    materials[n]["inputs"]["hi"] = 1.0

# ------------------------------------------------------------------ Ground geometry
geometry["ground"] = {"std": "grid", "size": [160, 160]}
nodes.append({"name": "ground", "type": "mesh", "geometry": "ground", "materials": ["ground"]})

# ------------------------------------------------------------------ River: winding curve from near camera curving away into distance
# River path: starts near camera (z ~ 2) on left, curves right and away (negative z)
# Width: 2.5 to 3.5 units
# We'll build the river as THREE smooth strips per segment: center (deep), left edge (shallow), right edge (shallow)
# The water shader uses rest_position.x as distance from center (0 at center, ~1 at edges)

def river_centerline(t):
    """River centerline parameterized by t in [0, 1].
    Returns (x, z) for the center of the river at parameter t.
    t=0 near camera, t=1 far distance."""
    # Start on left bank near camera, curve rightward and away
    x = -6.0 + 8.0 * t - 3.0 * math.sin(t * math.pi)  # curves from -6 to +2, with sine wobble
    z = 2.0 - 28.0 * t - 4.0 * math.sin(t * 2.5)       # goes from +2 to -26, with wobble
    return x, z

def river_width(t):
    """River width at parameter t: 2.5 to 3.5 units."""
    return 2.5 + 1.0 * t  # widens slightly as it goes away

# Build river surface and banks as polygon strips
num_segments = 80
# River: three strips - center (deep), left edge (shallow), right edge (shallow)
prev_center_left = None
prev_center_right = None
prev_left_edge_left = None
prev_left_edge_right = None
prev_right_edge_left = None
prev_right_edge_right = None
prev_left_bank = None
prev_right_bank = None
bank_height = 0.35  # gently raised banks

# Center strip half-width (deep water), edge strips fill to banks
center_frac = 0.5  # center strip is inner 50% of half-width

for i in range(num_segments + 1):
    t = i / num_segments
    cx, cz = river_centerline(t)
    w = river_width(t) / 2.0  # half-width

    # Perpendicular direction (rotate tangent by 90 degrees)
    if i < num_segments:
        cx2, cz2 = river_centerline((i + 0.5) / num_segments)
    else:
        cx2, cz2 = river_centerline((i - 0.5) / num_segments)
    tx = cx2 - cx
    tz = cz2 - cz
    length = math.hypot(tx, tz)
    if length > 0:
        tx, tz = tx / length, tz / length
    # Normal (perpendicular): (-tz, tx) points to left of flow
    nx, nz = -tz, tx

    # River strip edges (three strips: left edge, center, right edge)
    # Center strip: inner 50% of half-width
    cw = w * center_frac
    center_left_x = cx - nx * cw
    center_left_z = cz - nz * cw
    center_right_x = cx + nx * cw
    center_right_z = cz + nz * cw
    # Left edge strip: from center edge to left bank
    left_edge_left_x = cx - nx * w
    left_edge_left_z = cz - nz * w
    left_edge_right_x = center_left_x
    left_edge_right_z = center_left_z
    # Right edge strip: from center edge to right bank
    right_edge_left_x = center_right_x
    right_edge_left_z = center_right_z
    right_edge_right_x = cx + nx * w
    right_edge_right_z = cz + nz * w

    # Bank edges (extended outward)
    bank_extend = 1.5
    left_bank_x = cx - nx * (w + bank_extend)
    left_bank_z = cz - nz * (w + bank_extend)
    right_bank_x = cx + nx * (w + bank_extend)
    right_bank_z = cz + nz * (w + bank_extend)

    y_river = 0.02  # just above ground
    y_bank = bank_height

    if i > 0:
        # Center strip (deep water) - edge = 0.0
        poly("river_deep",
             [(prev_center_left[0], y_river, prev_center_left[1]),
              (prev_center_right[0], y_river, prev_center_right[1]),
              (center_right_x, y_river, center_right_z),
              (center_left_x, y_river, center_left_z)])

        # Left edge strip (shallow water) - edge = 1.0
        poly("river_edge",
             [(prev_left_edge_left[0], y_river, prev_left_edge_left[1]),
              (prev_left_edge_right[0], y_river, prev_left_edge_right[1]),
              (left_edge_right_x, y_river, left_edge_right_z),
              (left_edge_left_x, y_river, left_edge_left_z)])

        # Right edge strip (shallow water) - edge = 1.0
        poly("river_edge",
             [(prev_right_edge_left[0], y_river, prev_right_edge_left[1]),
              (prev_right_edge_right[0], y_river, prev_right_edge_right[1]),
              (right_edge_right_x, y_river, right_edge_right_z),
              (right_edge_left_x, y_river, right_edge_left_z)])

        # Left bank quad (raised) - use left_edge_left_* as river edge
        poly("bank_earth",
             [(prev_left[0], 0, prev_left[1]),
              (left_edge_left_x, 0, left_edge_left_z),
              (left_edge_left_x, y_bank, left_edge_left_z),
              (prev_left[0], y_bank, prev_left[1])])
        poly("bank_earth",
             [(prev_left[0], y_bank, prev_left[1]),
              (left_edge_left_x, y_bank, left_edge_left_z),
              (left_bank_x, y_bank, left_bank_z),
              (prev_left_bank[0], y_bank, prev_left_bank[1])])
        # Left bank outer slope
        poly("bank_earth",
             [(prev_left_bank[0], y_bank, prev_left_bank[1]),
              (left_bank_x, y_bank, left_bank_z),
              (left_bank_x, 0, left_bank_z),
              (prev_left_bank[0], 0, prev_left_bank[1])])

        # Right bank quad (raised) - use right_edge_right_* as river edge
        poly("bank_earth",
             [(prev_right[0], 0, prev_right[1]),
              (right_edge_right_x, 0, right_edge_right_z),
              (right_edge_right_x, y_bank, right_edge_right_z),
              (prev_right[0], y_bank, prev_right[1])])
        poly("bank_earth",
             [(prev_right[0], y_bank, prev_right[1]),
              (right_edge_right_x, y_bank, right_edge_right_z),
              (right_bank_x, y_bank, right_bank_z),
              (prev_right_bank[0], y_bank, prev_right_bank[1])])
        # Right bank outer slope
        poly("bank_earth",
             [(prev_right_bank[0], y_bank, prev_right_bank[1]),
              (right_bank_x, y_bank, right_bank_z),
              (right_bank_x, 0, right_bank_z),
              (prev_right_bank[0], 0, prev_right_bank[1])])

    prev_center_left = (center_left_x, center_left_z)
    prev_center_right = (center_right_x, center_right_z)
    prev_left_edge_left = (left_edge_left_x, left_edge_left_z)
    prev_left_edge_right = (left_edge_right_x, left_edge_right_z)
    prev_right_edge_left = (right_edge_left_x, right_edge_left_z)
    prev_right_edge_right = (right_edge_right_x, right_edge_right_z)
    # For banks, use the full river edges
    prev_left = (left_edge_left_x, left_edge_left_z)
    prev_right = (right_edge_right_x, right_edge_right_z)
    prev_left_bank = (left_bank_x, left_bank_z)
    prev_right_bank = (right_bank_x, right_bank_z)

# ------------------------------------------------------------------ Jungle trees and foliage along river banks
# Large jungle trees with buttress roots, vines, dense canopy
# Place trees along both banks

def place_jungle_tree(cx, cz, scale=1.0, rng=None):
    """Place a large jungle tree at (cx, cz) with given scale."""
    rng = rng or random
    # Buttress roots at base - use poly directly for 3D roots
    for angle in [0, 1.5, 3.0, 4.5]:
        rx = cx + math.cos(angle) * 0.8 * scale
        rz = cz + math.sin(angle) * 0.8 * scale
        poly("jungle_bark", [(cx - 0.3*scale, 0, cz - 0.3*scale), (cx + 0.3*scale, 0, cz + 0.3*scale),
                              (rx + 0.15*scale, 0.5, rz + 0.15*scale), (rx - 0.15*scale, 0.5, rz - 0.15*scale)])

    # Main trunk - slight lean, using limb (which works in XY at constant z)
    # We'll build trunk segments at different z depths
    lean_x = rng.uniform(-0.3, 0.3) * scale
    lean_z = rng.uniform(-0.3, 0.3) * scale
    # Trunk base at z=cz, top at z=cz (vertical trunk at fixed z for limb)
    trunk_pts = [
        (cx, 0, 0.4*scale),
        (cx + lean_x*0.2, 2.0*scale, 0.25*scale),
        (cx + lean_x*0.5, 4.5*scale, 0.15*scale),
        (cx + lean_x, 7.0*scale, 0.08*scale),
    ]
    limb(trunk_pts, cz, "jungle_bark")

    # Canopy clumps - outer (lighter) and inner (darker)
    if FEATURES["canopy"]:
        canopy_base_y = 7.0 * scale
        canopy_radius = 3.5 * scale
        n_outer = int(800 * scale**2)
        n_inner = int(500 * scale**2)

        clump(cx, canopy_base_y, cz, canopy_radius, n_outer, 0.25*scale, "jungle_leaf", rng=rng)
        clump(cx, canopy_base_y + 0.5*scale, cz, canopy_radius*0.8, n_inner, 0.2*scale, "jungle_leafDeep", rng=rng)
        clump(cx, canopy_base_y + 1.5*scale, cz, canopy_radius*0.6, int(300*scale**2), 0.15*scale, "jungle_leafHi", rng=rng)

    # Vines hanging from canopy - use poly directly for 3D vines
    if FEATURES["vines"]:
        for _ in range(int(30*scale)):
            vx = cx + rng.uniform(-canopy_radius*0.9, canopy_radius*0.9)
            vz = cz + rng.uniform(-canopy_radius*0.9, canopy_radius*0.9)
            vy_start = canopy_base_y + rng.uniform(-1.0, 1.5)*scale
            vine_len = rng.uniform(3.0, 6.0)*scale
            # Build vine as a series of connected quads in 3D
            vx1 = vx + rng.uniform(-0.2, 0.2)*scale
            vz1 = vz + rng.uniform(-0.2, 0.2)*scale
            vy1 = vy_start - vine_len*0.5
            vx2 = vx + rng.uniform(-0.3, 0.3)*scale
            vz2 = vz + rng.uniform(-0.3, 0.3)*scale
            vy2 = vy_start - vine_len
            w0, w1, w2 = 0.02*scale, 0.015*scale, 0.01*scale
            poly("jungle_vine", [(vx-w0, vy_start, vz-w0), (vx+w0, vy_start, vz+w0),
                                  (vx1+w1, vy1, vz1+w1), (vx1-w1, vy1, vz1-w1)])
            poly("jungle_vine", [(vx1-w1, vy1, vz1-w1), (vx1+w1, vy1, vz1+w1),
                                  (vx2+w2, vy2, vz2+w2), (vx2-w2, vy2, vz2-w2)])

# Place trees along river banks (left and right) - set back at least 1.5 units from water
if FEATURES["trees"]:
    # Left bank trees (camera side)
    for i in range(12):
        t = 0.05 + i * 0.075
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        # Perpendicular to river
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        # Place on left bank (outside river), at least 1.5 units from water
        tree_x = cx - nx * (w + 2.0 + rng_trees.uniform(0, 3.0))
        tree_z = cz - nz * (w + 2.0 + rng_trees.uniform(0, 3.0))
        place_jungle_tree(tree_x, tree_z, rng_trees.uniform(0.7, 1.3), rng=rng_trees)

    # Right bank trees
    for i in range(10):
        t = 0.1 + i * 0.09
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        # Place on right bank, at least 1.5 units from water
        tree_x = cx + nx * (w + 2.0 + rng_trees.uniform(0, 3.0))
        tree_z = cz + nz * (w + 2.0 + rng_trees.uniform(0, 3.0))
        place_jungle_tree(tree_x, tree_z, rng_trees.uniform(0.7, 1.3), rng=rng_trees)

    # Far background trees (smaller, darker)
    for i in range(15):
        t = 0.5 + i * 0.03
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        side = rng_trees.choice([-1, 1])
        tree_x = cx + side * nx * (w + 5.0 + rng_trees.uniform(0, 8.0))
        tree_z = cz + side * nz * (w + 5.0 + rng_trees.uniform(0, 8.0))
        place_jungle_tree(tree_x, tree_z, rng_trees.uniform(0.4, 0.7), rng=rng_trees)

# ------------------------------------------------------------------ Foreground foliage on left bank (camera side)
# Dense undergrowth, ferns, large leaves near camera
if FEATURES["foreground_foliage"]:
    for i in range(40):
        # Near camera on left bank
        t = rng_foliage.uniform(0.0, 0.15)
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        # On left bank, between camera and river
        fx = cx - nx * (w + rng_foliage.uniform(-1.0, 4.0))
        fz = cz - nz * (w + rng_foliage.uniform(-1.0, 4.0))

        # Clump of large foreground leaves
        clump(fx, rng_foliage.uniform(0.1, 0.5), fz,
              rng_foliage.uniform(0.5, 1.2),
              rng_foliage.randint(15, 30),
              rng_foliage.uniform(0.15, 0.35),
              "jungle_fg", rng=rng_foliage)

# ------------------------------------------------------------------ Flower accents along banks
if FEATURES["flowers"]:
    for i in range(60):
        t = rng_details.uniform(0.0, 0.8)
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        side = rng_details.choice([-1, 1])
        fx = cx + side * nx * (w + 0.5 + rng_details.uniform(0, 2.0))
        fz = cz + side * nz * (w + 0.5 + rng_details.uniform(0, 2.0))

        # Small flower cluster
        mat = rng_details.choice(["jungle_white", "jungle_yellow", "jungle_pink"])
        for _ in range(rng_details.randint(3, 6)):
            disc(mat,
                 fx + rng_details.uniform(-0.15, 0.15),
                 rng_details.uniform(0.1, 0.35),
                 fz + rng_details.uniform(-0.15, 0.15),
                 0.025, 0.02, 6)

# ------------------------------------------------------------------ Lighting: jungle mood (overridden from STYLE)
nodes.append({
    "name": "sun",
    "type": "light",
    "shape": "sun",
    "translation": JUNGLE_STYLE["sun_translation"],
    "target": [0, 0, 0],
    "energy": JUNGLE_STYLE["sun_energy"],
    "angle": 0.01,
})

nodes.append({
    "name": "sky",
    "type": "light",
    "shape": "environment",
    "energy": 1,
    "material": {"program": "sky", "inputs": {
        "top": C(JUNGLE_PALETTE["sky_top"]),
        "low": C(JUNGLE_PALETTE["sky_low"]),
        "white": C(JUNGLE_PALETTE["sky_white"]),
        "shade": C(JUNGLE_PALETTE["sky_shade"]),
    }}}
)

# ------------------------------------------------------------------ Camera
nodes.append({
    "name": "cam",
    "type": "camera",
    "translation": CAM.tolist(),
    "target": TARGET.tolist(),
    "material": {"program": "std/camera", "inputs": {"lens": 35}},
})

# ------------------------------------------------------------------ Animation tracks
times = [i/FPS for i in range(FPS*DUR+1)]
tracks = []

def track(node, prop, fn):
    tracks.append({
        "path": ["nodes", node, prop],
        "keys": [[round(t, 5), [round(float(v), 5) for v in fn(t)]] for t in times]
    })

# Gentle camera drift along river
def cam_drift(t):
    # Slow drift forward along river curve
    u = t / DUR
    u = u * u * (3 - 2*u)  # smoothstep
    # Move from start position slightly forward
    progress = u * 3.0  # move ~3 units along river
    # Sample river centerline at progress
    cx, cz = river_centerline(progress / 28.0)  # normalize
    return [cx - 2.0, 1.2 + 0.1 * math.sin(t * 0.5), cz + 1.0]

track("cam", "translation", cam_drift)

# Subtle target drift
def target_drift(t):
    u = t / DUR
    u = u * u * (3 - 2*u)
    progress = u * 3.0
    cx, cz = river_centerline(progress / 28.0)
    return [cx + 2.0, 1.0, cz - 10.0]

track("cam", "target", target_drift)

# ------------------------------------------------------------------ Write scene
write_scene(OUT, GEO, programs, materials, buffers, geometry, nodes, tracks, DUR, FPS, [1280, 720])

# ------------------------------------------------------------------ Render / sound modes
VORK = os.environ.get("VORK_BIN")
STILL = os.environ.get("STILL")

if not VORK:
    print("Scene generated. Rendering skipped: VORK_BIN is not set.", flush=True)
    raise SystemExit(0)

if STILL:
    # STILL quick-render at 960x540
    render_scene(VORK, OUT, profile="std/final", resolution="960x540", at=STILL, out_file="/content/still.png")
    raise SystemExit(0)

# Full render at scene resolution (1280x720)
silent_mp4 = render_scene(VORK, OUT, profile="std/final")

# ------------------------------------------------------------------ Sound: soft river-and-birds ambience
SR = 44100
N = SR * DUR
mix = np.zeros((N, 2))
rng = np.random.default_rng(7)

t_arr = np.arange(N) / SR
for ch in (0, 1):
    # Gentle river flow - low frequency rumble
    w = smooth(smooth(rng.standard_normal(N), 60), 100)
    w /= np.abs(w).max() + 1e-9
    mix[:, ch] += w * 0.05 * (0.7 + 0.3 * np.sin(2*np.pi*0.15*t_arr + ch))

    # Wind through jungle canopy
    w2 = smooth(smooth(rng.standard_normal(N), 80), 150)
    w2 /= np.abs(w2).max() + 1e-9
    mix[:, ch] += w2 * 0.03 * (0.8 + 0.2 * np.sin(2*np.pi*0.08*t_arr + ch))

# Bird calls - occasional, soft
for at, pan in [(1.2, -0.5), (3.8, 0.6), (5.5, -0.3), (7.1, 0.4), (8.9, -0.6)]:
    for k in range(int(rng.integers(1, 4))):
        u = np.arange(int(0.12*SR))/SR
        f = rng.uniform(1800, 2800) + 4000*u*rng.choice([-1, 1])
        chirp = np.sin(2*np.pi*np.cumsum(f)/SR) * np.sin(np.pi*u/0.12)**2
        add_sound(mix, chirp, at + k*0.18, pan, 0.07, SR)

# Water droplets / splashes - occasional
for at in [0.8, 2.3, 4.1, 6.7, 9.2]:
    u = np.arange(int(0.08*SR))/SR
    drop = np.sin(2*np.pi*800*u) * np.exp(-u/0.02) * np.sin(np.pi*u/0.08)**2
    add_sound(mix, drop, at, rng.uniform(-0.4, 0.4), 0.05, SR)

fade = np.minimum(1, t_arr/0.5) * np.minimum(1, (DUR-t_arr)/1.0)
mix *= fade[:, None]
write_wav(mix, os.path.join(OUT, "sound.wav"), SR)

merge_audio_video(silent_mp4, os.path.join(OUT, "sound.wav"), os.path.join(OUT, "ghibli_shot1.mp4"))