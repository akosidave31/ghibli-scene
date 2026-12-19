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
    # River banks - natural sloped banks with irregular waterline
    "bank_mud_sun":     "4a3a2a", "bank_mud_shade":    "2a1e16",  # dark wet mud brown at waterline
    "bank_moss_sun":    "5a7a4a", "bank_moss_shade":   "3a5a2a",  # mossy green higher up
    "bank_rock_sun":    "4a5a4a", "bank_rock_shade":   "2a3a2a",  # dark grey-green rock
    "bank_rock_moss":   "5a7a4a", "bank_rock_moss_shade": "3a5a2a",  # mossy top on rocks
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

# ------------------------------------------------------------------ Camera: low near water on left bank, looking upstream
# CAM at (-6.5, 0.6, 4.0): on left bank, 0.6 high, ~1.5 units from river at t=0
# TARGET at river center t=0.12 (upstream): river enters bottom centre-right, narrows to vanishing point left of centre
CAM = np.array([-6.5, 0.6, 4.0])
TARGET = np.array([-4.8, 0.5, -2.0])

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

# River banks - natural sloped banks with two strips (mud at waterline, moss higher up)
toon("bank_mud", JUNGLE_PALETTE["bank_mud_sun"], JUNGLE_PALETTE["bank_mud_shade"], 6)
toon("bank_moss", JUNGLE_PALETTE["bank_moss_sun"], JUNGLE_PALETTE["bank_moss_shade"], 5)
toon("bank_rock", JUNGLE_PALETTE["bank_rock_sun"], JUNGLE_PALETTE["bank_rock_shade"], 6)
toon("bank_rock_moss", JUNGLE_PALETTE["bank_rock_moss"], JUNGLE_PALETTE["bank_rock_moss_shade"], 5)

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
    t=0 near camera (downstream), t=1 far distance (upstream/source)."""
    # River enters frame at bottom centre-right (x ~ -4), curves LEFTWARD upstream
    # to vanishing point just left of centre (x ~ -8) at far distance.
    x = -4.0 - 4.0 * t + 2.0 * math.sin(t * math.pi)  # curves from -4 to -8, with sine wobble
    z = 2.0 - 30.0 * t - 3.0 * math.sin(t * 2.0)       # goes from +2 to -28, with wobble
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

# Center strip half-width (deep water), edge strips fill to banks
center_frac = 0.5  # center strip is inner 50% of half-width

# Bank parameters
bank_rise = 1.5  # height from waterline to ground level (1.2-1.8 units)
bank_width = 2.0  # horizontal extent of sloped bank
y_river = 0.02  # just above ground

# Store bank vertices for rock placement
left_bank_vertices = []  # (waterline_x, waterline_z, top_x, top_z) per segment
right_bank_vertices = []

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

    # Natural bank waterline with irregular offset (using banks RNG)
    # Offset waterline in/out by small random amounts so shore wiggles
    left_offset = rng_banks.uniform(-0.15, 0.15)
    right_offset = rng_banks.uniform(-0.15, 0.15)
    left_waterline_x = left_edge_left_x + nx * left_offset
    left_waterline_z = left_edge_left_z + nz * left_offset
    right_waterline_x = right_edge_right_x - nx * right_offset
    right_waterline_z = right_edge_right_z - nz * right_offset

    # Bank top (ground level) - extends outward from waterline
    left_bank_top_x = left_waterline_x - nx * bank_width
    left_bank_top_z = left_waterline_z - nz * bank_width
    right_bank_top_x = right_waterline_x + nx * bank_width
    right_bank_top_z = right_waterline_z + nz * bank_width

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

        # Left bank: two sloped strips - mud at waterline, moss higher up
        # Lower strip: from waterline (y=0.02) up to ~60% of bank height
        y_mid = y_river + bank_rise * 0.6
        # Mud strip
        poly("bank_mud",
             [(prev_left_waterline_x, y_river, prev_left_waterline_z),
              (left_waterline_x, y_river, left_waterline_z),
              (left_waterline_x, y_mid, left_waterline_z),
              (prev_left_waterline_x, y_mid, prev_left_waterline_z)])
        # Upper moss strip
        poly("bank_moss",
             [(prev_left_waterline_x, y_mid, prev_left_waterline_z),
              (left_waterline_x, y_mid, left_waterline_z),
              (left_bank_top_x, y_river + bank_rise, left_bank_top_z),
              (prev_left_bank_top_x, y_river + bank_rise, prev_left_bank_top_z)])

        # Right bank: two sloped strips
        poly("bank_mud",
             [(prev_right_waterline_x, y_river, prev_right_waterline_z),
              (right_waterline_x, y_river, right_waterline_z),
              (right_waterline_x, y_mid, right_waterline_z),
              (prev_right_waterline_x, y_mid, prev_right_waterline_z)])
        poly("bank_moss",
             [(prev_right_waterline_x, y_mid, prev_right_waterline_z),
              (right_waterline_x, y_mid, right_waterline_z),
              (right_bank_top_x, y_river + bank_rise, right_bank_top_z),
              (prev_right_bank_top_x, y_river + bank_rise, prev_right_bank_top_z)])

    # Store for next iteration
    prev_center_left = (center_left_x, center_left_z)
    prev_center_right = (center_right_x, center_right_z)
    prev_left_edge_left = (left_edge_left_x, left_edge_left_z)
    prev_left_edge_right = (left_edge_right_x, left_edge_right_z)
    prev_right_edge_left = (right_edge_left_x, right_edge_left_z)
    prev_right_edge_right = (right_edge_right_x, right_edge_right_z)
    # Store waterline and bank top for bank strips
    prev_left_waterline_x = left_waterline_x
    prev_left_waterline_z = left_waterline_z
    prev_left_bank_top_x = left_bank_top_x
    prev_left_bank_top_z = left_bank_top_z
    prev_right_waterline_x = right_waterline_x
    prev_right_waterline_z = right_waterline_z
    prev_right_bank_top_x = right_bank_top_x
    prev_right_bank_top_z = right_bank_top_z

    # Store for rock placement (every 4th segment = ~20 segments for 80)
    if i % 4 == 0 and i > 0:
        left_bank_vertices.append((left_waterline_x, left_waterline_z, left_bank_top_x, left_bank_top_z))
        right_bank_vertices.append((right_waterline_x, right_waterline_z, right_bank_top_x, right_bank_top_z))

# ------------------------------------------------------------------ Low rounded rocks along both shores
# 12-20 rocks per bank, some half in water, dark grey-green with mossy top
# Use the stored bank vertices to place rocks along the shore
for (wx, wz, tx, tz) in left_bank_vertices:
    # Place 1-2 rocks near this bank vertex
    for _ in range(rng_banks.randint(1, 2)):
        # Random position between waterline and bank top
        u = rng_banks.uniform(-0.3, 1.0)  # -0.3 = slightly in water, 1.0 = at bank top
        rx = wx + (tx - wx) * u
        rz = wz + (tz - wz) * u
        # Height: at waterline if u < 0, otherwise on slope
        ry = max(0.0, (y_river + bank_rise * 0.6) * u) if u > 0 else y_river - 0.05
        rock_scale = rng_banks.uniform(0.15, 0.35)
        # Rock base (dark grey-green)
        disc("bank_rock", rx, ry, rz, rock_scale, rock_scale * 0.6, 8)
        # Mossy top (slightly smaller, higher)
        disc("bank_rock_moss", rx, ry + rock_scale * 0.15, rz, rock_scale * 0.7, rock_scale * 0.4, 6)

for (wx, wz, tx, tz) in right_bank_vertices:
    for _ in range(rng_banks.randint(1, 2)):
        u = rng_banks.uniform(-0.3, 1.0)
        rx = wx + (tx - wx) * u
        rz = wz + (tz - wz) * u
        ry = max(0.0, (y_river + bank_rise * 0.6) * u) if u > 0 else y_river - 0.05
        rock_scale = rng_banks.uniform(0.15, 0.35)
        disc("bank_rock", rx, ry, rz, rock_scale, rock_scale * 0.6, 8)
        disc("bank_rock_moss", rx, ry + rock_scale * 0.15, rz, rock_scale * 0.7, rock_scale * 0.4, 6)

# ------------------------------------------------------------------ Jungle trees and foliage along river banks
# Large jungle trees with buttress roots, vines, dense canopy
# Place trees along both banks

def place_jungle_tree(cx, cz, scale=1.0, rng=None, trunk_scale=1.0):
    """Place a large jungle tree at (cx, cz) with given scale."""
    rng = rng or random
    # Buttress roots at base - use poly directly for 3D roots
    for angle in [0, 1.5, 3.0, 4.5]:
        rx = cx + math.cos(angle) * 0.8 * scale
        rz = cz + math.sin(angle) * 0.8 * scale
        poly("jungle_bark", [(cx - 0.3*scale, 0, cz - 0.3*scale), (cx + 0.3*scale, 0, cz + 0.3*scale),
                              (rx + 0.15*scale, 0.5, rz + 0.15*scale), (rx - 0.15*scale, 0.5, rz - 0.15*scale)])

    # Main trunk - slight lean, using limb (which works in XY at constant z)
    lean_x = rng.uniform(-0.3, 0.3) * scale
    lean_z = rng.uniform(-0.3, 0.3) * scale
    trunk_pts = [
        (cx, 0, 0.4*scale*trunk_scale),
        (cx + lean_x*0.2, 2.0*scale, 0.25*scale*trunk_scale),
        (cx + lean_x*0.5, 4.5*scale, 0.15*scale*trunk_scale),
        (cx + lean_x, 7.0*scale, 0.08*scale*trunk_scale),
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
    # ===== ONE HUGE TRUNK: fills left third of frame, 3 units ahead of camera along view =====
    # Camera at (-6.5, 0.6, 4.0), target (-4.8, 0.5, -2.0)
    # View dir = target - cam = [1.7, -0.1, -6.0], unit ≈ [0.272, -0.016, -0.962]
    # Left vector (up × view) = [-0.962, 0, -0.272] (unit)
    # At 3 units ahead: cam + 3*view = [-5.684, 0.552, 1.114]
    # Frame width at 3 units = 2*3*tan(27°) ≈ 3.06 (spans -1.53 to +1.53)
    # Huge trunk: center at -1.05 in frame coords → +1.05 along left vector
    # Position = [-5.684, 0.552, 1.114] + 1.05*[-0.962, 0, -0.272] = [-6.694, 0.552, 0.828]
    # Distance from cam ≈ 3.18, trunk radius at cam height ~0.55 (trunk_scale=0.92)
    # Span at cam height: -1.05 ± 0.55 → [-1.6, -0.5] (left third only)
    # Roots flare to 0.48 world at base → frame ±0.45 at 3.18 → rightmost root at -0.6 (> -0.3 OK)
    huge_trunk_x = -6.694
    huge_trunk_z = 0.828
    place_jungle_tree(huge_trunk_x, huge_trunk_z, scale=1.6, trunk_scale=0.92, rng=rng_trees)

    # ===== SLIM TRUNK: right frame edge, center at +1.35 in frame coords =====
    # Frame right edge at 3 units = +1.53, so +1.35 frames the edge
    # Center at +1.35 in frame coords → -1.35 along left vector
    # Position = [-5.684, 0.552, 1.114] - 1.35*[-0.962, 0, -0.272] = [-4.385, 0.552, 1.481]
    # Distance from cam ≈ 3.29, trunk radius at cam height ~0.165 (scale=0.8, trunk_scale=0.6)
    # Span at cam height: +1.35 ± 0.165 → [1.185, 1.515] (frames right edge, not over river)
    slim_trunk_x = -4.385
    slim_trunk_z = 1.481
    place_jungle_tree(slim_trunk_x, slim_trunk_z, scale=0.8, trunk_scale=0.6, rng=rng_trees)

    # ===== DENSE FOLIAGE WALLS on both banks (replace far background trees) =====
    # Left bank foliage wall
    for i in range(25):
        t = 0.08 + i * 0.035  # from near to far
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        # Dense wall on left bank
        tree_x = cx - nx * (w + 1.5 + rng_trees.uniform(0, 2.5))
        tree_z = cz - nz * (w + 1.5 + rng_trees.uniform(0, 2.5))
        place_jungle_tree(tree_x, tree_z, rng_trees.uniform(0.6, 1.1), rng=rng_trees)

    # Right bank foliage wall
    for i in range(20):
        t = 0.1 + i * 0.04
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        tree_x = cx + nx * (w + 1.5 + rng_trees.uniform(0, 2.5))
        tree_z = cz + nz * (w + 1.5 + rng_trees.uniform(0, 2.5))
        place_jungle_tree(tree_x, tree_z, rng_trees.uniform(0.6, 1.1), rng=rng_trees)

    # ===== FAR JUNGLE MASSES: river disappears into dense jungle mist (no open plain) =====
    for i in range(30):
        t = 0.45 + i * 0.018  # far distance
        cx, cz = river_centerline(t)
        w = river_width(t) / 2.0
        cx2, cz2 = river_centerline(t + 0.01)
        tx, tz = cx2 - cx, cz2 - cz
        length = math.hypot(tx, tz)
        nx, nz = -tz/length, tx/length if length > 0 else (0, 1)
        # Both sides, dense, smaller scale for depth
        side = rng_trees.choice([-1, 1])
        tree_x = cx + side * nx * (w + 3.0 + rng_trees.uniform(0, 6.0))
        tree_z = cz + side * nz * (w + 3.0 + rng_trees.uniform(0, 6.0))
        place_jungle_tree(tree_x, tree_z, rng_trees.uniform(0.3, 0.55), rng=rng_trees)

    # ===== CANOPY CLOSURE: extend canopy clumps to cover entire top of frame,
    # leaving one glowing gap upper-centre above far river =====
    # Large canopy sheets spanning across the river at multiple distances
    if FEATURES["canopy"]:
        # Near canopy (left side, over huge trunk)
        clump(huge_trunk_x, 11.0, huge_trunk_z, 6.0, 2000, 0.3, "jungle_leafDeep", rng=rng_trees)
        clump(huge_trunk_x, 12.0, huge_trunk_z, 5.0, 1200, 0.25, "jungle_leaf", rng=rng_trees)

        # Mid canopy (spanning across river)
        clump(-5.0, 10.0, -5.0, 8.0, 2500, 0.35, "jungle_leafDeep", rng=rng_trees)
        clump(-5.0, 11.5, -5.0, 7.0, 1800, 0.3, "jungle_leaf", rng=rng_trees)
        clump(-5.0, 13.0, -5.0, 6.0, 1000, 0.25, "jungle_leafHi", rng=rng_trees)

        # Far canopy (above vanishing point) - leave gap at upper-centre
        # Gap will be around x=-7, y=14-16, z=-15 (above far river bend)
        clump(-10.0, 12.0, -12.0, 5.0, 1500, 0.3, "jungle_leafDeep", rng=rng_trees)
        clump(-4.0, 12.0, -12.0, 5.0, 1500, 0.3, "jungle_leafDeep", rng=rng_trees)
        # Gap centre: skip clump at x=-7, y=14-16, z=-15
        clump(-13.0, 13.0, -18.0, 4.0, 800, 0.25, "jungle_leaf", rng=rng_trees)
        clump(-1.0, 13.0, -18.0, 4.0, 800, 0.25, "jungle_leaf", rng=rng_trees)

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