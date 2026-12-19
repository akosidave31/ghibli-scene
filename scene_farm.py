"""Mountain farm (scene_farm.py): a farmer feeds his chickens beside his bahay kubo.

Target: refs/farm_concept.webp
Round 2: environment only. Sky, dirt yard, grass, rice terraces, hills, mist, mountains, banana and pine trees.
Later rounds: kubo + coop, chickens, farmer, throw + grains, chickens run in, sound.

Run modes (same as the other scenes):
  no VORK_BIN  -> write scene, skip render
  STILL=<sec>  -> render a still to /content/still.png
  otherwise    -> full render (no sound yet)
"""
import math, random, os, json
import numpy as np
from style import C, PALETTE, STYLE, PROGRAMS

from kit import (
    toon, flat, tri, poly, disc, limb, clump,
    materials, buffers, geometry, nodes, M,
    write_scene, render_scene,
)
import kit

# ------------------------------------------------------------------ random streams (one per section)
rng_yard = random.Random(401)
rng_terr = random.Random(402)
rng_hills = random.Random(403)
rng_trees = random.Random(404)
rng_grass = random.Random(405)

OUT = os.path.expanduser("~/ghibli-scene/output")
GEO = os.path.join(OUT, "geo")
os.makedirs(GEO, exist_ok=True)
FPS, DUR = 24, 10

FEATURES = {
    "terraces": True, "hills": True, "mountains": True, "mist": True,
    "bananas": True, "pines": True, "mid_trees": True, "grass": True,
    "kubo": True, "coop": True, "chickens": True, "farmer": True,     # later rounds
}

# ------------------------------------------------------------------ farm palette (scene overrides; style.py untouched)
# Colours picked from refs/farm_concept.webp
FARM_PALETTE = {
    "sky_top": "8cc2d8", "sky_low": "f1eed2", "sky_white": "fffaf0", "sky_shade": "b5cdd8",
    "ground_g1": "8fb35a", "ground_g2": "7ea44e", "ground_path": "8fb35a", "ground_shade": "4d6b3b",
    "ground_near": "86ab52", "ground_band_sun": "a8c763", "ground_band_shade": "6d9247",
    "dirt_sun": "d8c194", "dirt_shade": "9b8463", "dirt_edge_sun": "b9ad7a", "dirt_edge_shade": "7f7a52",
    "terrace_sun": "9cc45e", "terrace_shade": "5b8a45", "lip_sun": "c4dc86", "lip_shade": "7ea458",
    "riser_sun": "6f9448", "riser_shade": "3f5f35",
    "grass_a_sun": "a6c95c", "grass_a_shade": "5f8a3e", "grass_b_sun": "c3d86e", "grass_b_shade": "6f9448",
    "banana_sun": "8fbf4f", "banana_shade": "3f6f34", "banana_dark_sun": "6f9e42", "banana_dark_shade": "2f5530",
    "banana_stem_sun": "8a9a52", "banana_stem_shade": "4a5a32",
    "pine_bark_sun": "7a6248", "pine_bark_shade": "3e3226", "pine_sun": "4f7a45", "pine_shade": "263f2c",
    "pine_far_sun": "4d7656", "pine_far_shade": "2c4a3a", "tree_mid_sun": "6e9e52", "tree_mid_shade": "355a3c",
    # bahay kubo and coop
    "thatch_sun": "d6b874", "thatch_shade": "8a6f45", "thatch_dark_sun": "a88b55", "thatch_dark_shade": "5e4a30",
    "bamboo_sun": "cfae72", "bamboo_shade": "7d6442", "slat_sun": "b18f58", "slat_shade": "634f34",
    "post_sun": "8a6a45", "post_shade": "4a3a28", "opening": "2a2119",
    # chickens (native hens, red-gold rooster)
    "hen_sun": "c07a3c", "hen_shade": "6e4325", "hen_dark_sun": "7d4a26", "hen_dark_shade": "40261a",
    "roo_sun": "c4552a", "roo_shade": "6e2a18", "hackle_sun": "e3a443", "hackle_shade": "8a5a22",
    "tail_sun": "2f4a3a", "tail_shade": "111a14", "comb_sun": "d8342a", "comb_shade": "7a1a14",
    "beak_sun": "e2b650", "beak_shade": "8a6a2a", "eye": "151010",
    # farmer
    "shirt_sun": "efebe0", "shirt_shade": "9aa3a6", "pants_sun": "6f808d", "pants_shade": "3b4652",
    "skin_sun": "c68b5c", "skin_shade": "7a4f33", "hat_sun": "dcc184", "hat_shade": "8c7447",
    "hat_dark_sun": "a88d55", "hat_dark_shade": "5e4a30", "hair": "1e1816",
    "tray_sun": "c09a5e", "tray_shade": "6b5232", "rim_sun": "8c6b3e", "rim_shade": "4a3a24",
    "corn_sun": "f0cf55", "corn_shade": "9a7a2a",
    # flat (unlit) far layers: nearer = greener and darker, farther = bluer and paler
    "hill_mid": "5f9264", "hill_right": "6a9a6a", "mtn_near": "6f9c96", "mtn_far": "8fb3b8",
    "mtn_farthest": "aec8cc", "mist": "bcd3cf", "mist_low": "d6e4df", "mist_far": "c9dcdb", "mist_far_low": "dde8e5",
}
P = FARM_PALETTE
FARM_STYLE = {
    "sun_translation": [-14.0, 9.0, 5.0],   # from the left and a little in front: lights the faces we see
    "sun_energy": 5.0,
    "sky_energy": 1.0,
    "paint": 4,
    "look": True,
    "bleed": True,
}
NO_SHADOW = ("hill_mid", "hill_right", "mtn_near", "mtn_far", "mtn_farthest", "mist", "mist_low", "mist_far", "mist_far_low",
             "grass_a", "grass_b",
             "blade1", "blade2", "blade3", "blade4", "blade5",
             "banana", "banana_dark", "pine")   # leaf shadows would put the farmer in shade

# ------------------------------------------------------------------ camera
# Eye level, about 7 m from where the farmer will stand (0.3, 0, 0); a touch of downward tilt
# puts the horizon just above the middle, like the concept.
CAM = np.array([0.0, 1.55, 7.1])
TARGET = np.array([0.15, 1.45, -10.0])
LENS = 35
kit.CAM = CAM
_F = (TARGET - CAM) / np.linalg.norm(TARGET - CAM)

# ------------------------------------------------------------------ materials
programs = dict(PROGRAMS)
materials["ground"] = {"program": "ground", "inputs": {
    "g1": C(P["ground_g1"]), "g2": C(P["ground_g2"]), "path": C(P["ground_path"]),
    "shade": C(P["ground_shade"]), "near": C(P["ground_near"]),
    "band_sun": C(P["ground_band_sun"]), "band_shade": C(P["ground_band_shade"]),
}}
toon("dirt", P["dirt_sun"], P["dirt_shade"], 4)
toon("dirt_edge", P["dirt_edge_sun"], P["dirt_edge_shade"], 5)
toon("terrace", P["terrace_sun"], P["terrace_shade"], 3)
toon("terrace_lip", P["lip_sun"], P["lip_shade"], 4)
toon("riser", P["riser_sun"], P["riser_shade"], 5)
toon("grass_a", P["grass_a_sun"], P["grass_a_shade"], 4)
toon("grass_b", P["grass_b_sun"], P["grass_b_shade"], 4)
BLADES = ["blade1", "blade2", "blade3", "blade4", "blade5"]
for n in BLADES:
    toon(n, PALETTE[n + "_sun"], PALETTE[n + "_shade"], 2)
    materials[n]["inputs"].update(field=1.0, sway=0.12,
                                  band_sun=C(P["ground_band_sun"]), band_shade=C(P["ground_band_shade"]))
toon("banana", P["banana_sun"], P["banana_shade"], 3)
toon("banana_dark", P["banana_dark_sun"], P["banana_dark_shade"], 3)
toon("banana_stem", P["banana_stem_sun"], P["banana_stem_shade"], 6)
toon("pine_bark", P["pine_bark_sun"], P["pine_bark_shade"], 8)
toon("pine", P["pine_sun"], P["pine_shade"], 3)
toon("pine_far", P["pine_far_sun"], P["pine_far_shade"], 3)
toon("tree_mid", P["tree_mid_sun"], P["tree_mid_shade"], 3)
toon("thatch", P["thatch_sun"], P["thatch_shade"], 9)
toon("thatch_dark", P["thatch_dark_sun"], P["thatch_dark_shade"], 9)
toon("bamboo", P["bamboo_sun"], P["bamboo_shade"], 7)
toon("slat", P["slat_sun"], P["slat_shade"], 7)
toon("post", P["post_sun"], P["post_shade"], 7)
def pure(n, col):
    """Exact unlit colour (flat_pure): no shadow tint and no distance haze, for dark openings and eyes."""
    materials[n] = {"program": "flat_pure", "inputs": {"col": C(col)}}


pure("opening", P["opening"])
for n, a in [("grass_a", 0.05), ("grass_b", 0.05), ("banana", 0.012), ("banana_dark", 0.01),
             ("pine", 0.004), ("tree_mid", 0.006)]:
    materials[n]["inputs"]["sway"] = a
for n in ("banana", "banana_dark", "pine", "tree_mid", "terrace", "grass_b"):
    materials[n]["inputs"]["hi"] = 1.0
flat("mtn_farthest", P["mtn_farthest"], P["sky_low"], 12)
flat("mtn_far", P["mtn_far"], P["sky_low"], 14)
flat("mtn_near", P["mtn_near"], P["mist_low"], 12)
flat("hill_mid", P["hill_mid"], P["mist_low"], 6)
flat("hill_right", P["hill_right"], P["mist_low"], 4)
flat("mist", P["mist"])
flat("mist_low", P["mist_low"])
flat("mist_far", P["mist_far"])
flat("mist_far_low", P["mist_far_low"])

# ------------------------------------------------------------------ helpers
def fan(m, cx, y, cz, pts):
    """Fill a star-shaped outline (list of (x, z)) around its centre, flat at height y."""
    for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
        tri(m, (cx, y, cz), (x0, y, z0), (x1, y, z1))


def blob(cx, cz, rx, rz, n, jit, rng):
    out = []
    for i in range(n):
        a = i * math.tau / n
        k = 1.0 + rng.uniform(-jit, jit)
        out.append((cx + rx * math.cos(a) * k, cz + rz * math.sin(a) * k))
    return out


def ridge(m, z, x0, x1, base_y, top, n=70):
    """Flat silhouette layer (XY plane at depth z) under the curve y = top(x)."""
    xs = np.linspace(x0, x1, n)
    for a, b in zip(xs, xs[1:]):
        poly(m, [(a, base_y, z), (b, base_y, z), (b, top(b), z), (a, top(a), z)])


def blade(m, x, z, h, w, lean):
    tri(m, (x - w, 0.0, z), (x + w, 0.0, z), (x + lean, h, z))

# ------------------------------------------------------------------ ground and dirt yard
geometry["ground"] = {"std": "grid", "size": [160, 160]}
nodes.append({"name": "ground", "type": "mesh", "geometry": "ground", "materials": ["ground"]})

YARD_C = (2.3, -1.6)
fan("dirt_edge", YARD_C[0], 0.003, YARD_C[1], blob(YARD_C[0], YARD_C[1], 7.0, 4.6, 40, 0.08, rng_yard))
fan("dirt", YARD_C[0], 0.006, YARD_C[1], blob(YARD_C[0], YARD_C[1], 6.0, 3.9, 40, 0.10, rng_yard))
for _ in range(7):   # worn darker patches in the dirt
    px, pz = YARD_C[0] + rng_yard.uniform(-4, 4), YARD_C[1] + rng_yard.uniform(-2.5, 2.5)
    fan("dirt_edge", px, 0.008, pz, blob(px, pz, rng_yard.uniform(0.3, 0.8), rng_yard.uniform(0.15, 0.4), 10, 0.2, rng_yard))

# ------------------------------------------------------------------ rice terraces: rings around a hill on the left
# Each step is a ring (contour) around the hill centre; rings shrink and rise, so the paddies curve
# around the hill like real Cordillera terraces instead of straight stairs.
N_T = 10
HILL_C = (-11.0, -22.0)


def terr_y(k):
    return 0.3 * (k + 1)


def terr_r(k, th):
    """Wobbly contour radius (x, z) for step k at angle th; wobble shared between steps so rings stay parallel."""
    wob = 1.0 + 0.07 * math.sin(3 * th + 0.5 + 0.15 * k) + 0.04 * math.sin(7 * th + 1.3 + 0.3 * k)
    return (11.0 - 0.95 * k) * wob, (12.0 - 1.0 * k) * wob


def terr_pt(k, th):
    rx, rz = terr_r(k, th)
    return HILL_C[0] + rx * math.cos(th), HILL_C[1] + rz * math.sin(th)


if FEATURES["terraces"]:
    ths = np.linspace(0, math.tau, 73)
    for k in range(N_T):
        y, y_prev = terr_y(k), (terr_y(k - 1) if k else 0.0)
        for a, b in zip(ths, ths[1:]):
            (xa, za), (xb, zb) = terr_pt(k, a), terr_pt(k, b)
            (xa2, za2), (xb2, zb2) = terr_pt(k + 1, a), terr_pt(k + 1, b)
            poly("riser", [(xa, y_prev, za), (xb, y_prev, zb), (xb, y, zb), (xa, y, za)])     # wall
            poly("terrace", [(xa, y, za), (xb, y, zb), (xb2, y, zb2), (xa2, y, za2)])         # paddy
            # bright bund along the outer edge (a fifth of the way in)
            xa3, za3 = xa + (xa2 - xa) * 0.2, za + (za2 - za) * 0.2
            xb3, zb3 = xb + (xb2 - xb) * 0.2, zb + (zb2 - zb) * 0.2
            poly("terrace_lip", [(xa, y + 0.003, za), (xb, y + 0.003, zb),
                                 (xb3, y + 0.003, zb3), (xa3, y + 0.003, za3)])
    # flat hill top above the last step
    top = [terr_pt(N_T, th) for th in ths[:-1]]
    fan("terrace", HILL_C[0], terr_y(N_T - 1), HILL_C[1], top)
    if FEATURES["mid_trees"]:   # a few bushes on the paddy edges at the right flank
        for _ in range(6):
            k = rng_terr.randrange(N_T)
            th = rng_terr.uniform(-0.5, 0.6)
            bx, bz = terr_pt(k, th)
            clump(bx, terr_y(k) + 0.4, bz, 0.5, 50, 0.14, "tree_mid", rng=rng_terr)

# ------------------------------------------------------------------ far layers: hills, mist, mountains (flat, no shading)
if FEATURES["mountains"]:
    ridge("mtn_farthest", -150.0, -160, 160, -2.0,
          lambda x: 9.0 + 2.0 * math.sin(x * 0.03) + 1.0 * math.sin(x * 0.11))
    ridge("mtn_far", -110.0, -120, 130, -2.0,
          lambda x: 4.0 + 13.0 * math.exp(-((x + 22) / 20) ** 2) + 9.0 * math.exp(-((x - 60) / 25) ** 2)
          + 0.6 * math.sin(x * 0.4))
    ridge("mtn_near", -70.0, -90, 95, -2.0,
          lambda x: 3.0 + 13.0 * math.exp(-((x - 6.5) / 20) ** 2) + 5.0 * math.exp(-((x + 35) / 16) ** 2)
          + 0.5 * math.sin(x * 0.5) + 0.3 * math.sin(x * 1.3))
if FEATURES["hills"]:
    ridge("hill_mid", -34.0, -50, 3, -1.0,
          lambda x: 1.0 + 6.0 / (1.0 + math.exp((x + 9.0) / 4.5)) + 0.35 * math.sin(x * 0.8))
    ridge("hill_right", -30.0, 1, 45, -1.0,
          lambda x: 2.2 + 1.6 * math.sin(x * 0.16 + 0.5) + 0.3 * math.sin(x * 0.9))

# ------------------------------------------------------------------ trees
def pine(x, z, h, w, rng, tiers=6):
    """Tall slender Benguet-style pine: thin trunk, sparse dark tufts near the top."""
    limb([(x, 0.0, w), (x + 0.05, h * 0.6, w * 0.7), (x - 0.03, h, w * 0.3)], z, "pine_bark")
    for j in range(tiers):
        y = h * (0.5 + 0.09 * j)
        side = rng.choice((-1, 1))
        clump(x + side * rng.uniform(0.3, 0.9), y, z + rng.uniform(-0.2, 0.2),
              0.75 * (1 - 0.08 * j), 70, 0.2, "pine", rng=rng)


def small_pine(x, z, base_y, h, rng):
    limb([(x, base_y, h * 0.03), (x, base_y + h * 0.5, h * 0.02)], z, "pine_bark")
    for j in range(4):
        y0 = base_y + h * (0.22 + 0.18 * j)
        w = h * 0.26 * (1 - 0.2 * j)
        tri("pine_far", (x - w, y0, z), (x + w, y0, z), (x + rng.uniform(-0.05, 0.05) * h, y0 + h * 0.34, z))


def banana(x, z, h, rng, n_leaves=8):
    """Banana plant: thick stem, long narrow leaves that rise and arch over; older leaves hang, edges torn."""
    limb([(x, 0.0, 0.15), (x + 0.02, h * 0.5, 0.12), (x, h, 0.09)], z, "banana_stem")
    for i in range(n_leaves):
        side = -1 if i % 2 else 1
        old = rng.random() < 0.3
        elev = math.radians(rng.uniform(-15, 15) if old else rng.uniform(45, 80))
        dx, dy = side * math.cos(elev), math.sin(elev)
        L = rng.uniform(1.5, 2.1) * h / 2.4
        W = 0.15 * L
        droop = (0.6 if old else 0.45) * L
        zl = z + rng.uniform(-0.2, 0.2)
        n = 12
        mid = [(x + dx * L * t, h + dy * L * t - droop * t * t) for t in np.linspace(0, 1, n + 1)]
        left, right = [], []
        for k, (mx, my) in enumerate(mid):
            tx_ = mid[min(k + 1, n)][0] - mid[max(k - 1, 0)][0]
            ty_ = mid[min(k + 1, n)][1] - mid[max(k - 1, 0)][1]
            ln = math.hypot(tx_, ty_) + 1e-9
            px, py = -ty_ / ln, tx_ / ln
            t = k / n
            # stalk, then nearly straight sides, rounded tip
            w = W * min(1.0, max(0.0, (t - 0.12) / 0.12)) * (1.0 - 0.75 * max(0.0, (t - 0.85) / 0.15))
            left.append((mx + px * w, my + py * w))
            right.append((mx - px * w, my - py * w))
        mat = "banana_dark" if old else "banana"
        for edge in (left, right):
            splits = {k for k in range(4, n - 1) if rng.random() < 0.08}   # a few long splits per side
            for k in range(n):
                e0 = edge[k]
                if k in splits:   # narrow cut: start this panel a little past the previous one
                    e0 = (edge[k][0] + (edge[k + 1][0] - edge[k][0]) * 0.25, edge[k][1] + (edge[k + 1][1] - edge[k][1]) * 0.25)
                poly(mat, [(mid[k][0], mid[k][1], zl), (e0[0], e0[1], zl),
                           (edge[k + 1][0], edge[k + 1][1], zl), (mid[k + 1][0], mid[k + 1][1], zl)])


if FEATURES["pines"]:
    pine(-2.9, 1.6, 11.0, 0.16, rng_trees)
    pine(-3.6, -1.2, 10.0, 0.13, rng_trees)
    for _ in range(7):   # small pines on the terrace hill top
        small_pine(HILL_C[0] + rng_trees.uniform(-1.8, 1.8), HILL_C[1] + rng_trees.uniform(-1.5, 1.0),
                   terr_y(N_T - 1), rng_trees.uniform(1.4, 2.4), rng_trees)
    for _ in range(8):   # and on the green hill behind
        small_pine(rng_trees.uniform(-30, -8), rng_trees.uniform(-33.5, -32.5), 1.0, rng_trees.uniform(1.8, 2.8), rng_trees)
    for _ in range(6):   # and a few on the right ridge
        small_pine(rng_trees.uniform(6, 20), rng_trees.uniform(-26, -22), 0.8, rng_trees.uniform(1.5, 2.4), rng_trees)

if FEATURES["mid_trees"]:   # tree masses behind where the kubo will stand
    for _ in range(8):
        clump(rng_trees.uniform(4.0, 13.0), rng_trees.uniform(1.4, 3.0), rng_trees.uniform(-20, -12),
              rng_trees.uniform(1.0, 1.7), 90, 0.22, "tree_mid", rng=rng_trees)

if FEATURES["bananas"]:
    banana(-2.6, 1.2, 2.3, rng_trees, 9)      # left edge, foreground
    banana(-3.6, -2.6, 2.4, rng_trees, 7)     # left edge, behind
    banana(1.0, -7.5, 2.2, rng_trees, 7)      # between the farmer and the kubo, far back

# ------------------------------------------------------------------ grass
def grass_blocked(x, z):
    if ((x - YARD_C[0]) / 6.3) ** 2 + ((z - YARD_C[1]) / 4.1) ** 2 < 1.0:   # dirt yard
        return True
    if 1.0 < x < 6.2 and -6.7 < z < -2.0:      # under the kubo
        return True
    if 3.1 < x < 4.8 and -2.0 < z < 0.1:       # under the coop
        return True
    return False


def grass_patch(x0, x1, z0, z1, clumps, hmin, hmax, near=False):
    """Shot 1 style grass: clumps of thin blades, colour ramp by distance, soft fixed normal."""
    made = 0
    while made < clumps:
        x, z = rng_grass.uniform(x0, x1), rng_grass.uniform(z0, z1)
        if grass_blocked(x, z):
            continue
        dist = CAM[2] - z
        mat = BLADES[max(0, min(4, int((dist - 4.0) / 12.0 * 4.5)))]
        n = rng_grass.randint(12, 18) if near else rng_grass.randint(6, 9)
        spread = rng_grass.uniform(2.0, 3.0) if near else 1.0
        for _ in range(n):
            bx = x + rng_grass.uniform(-0.12 * spread, 0.12 * spread)
            bz = z + rng_grass.uniform(-0.07 * spread, 0.07 * spread)
            h = rng_grass.uniform(hmin, hmax)
            m = rng_grass.choice(("blade2", "blade3")) if near else mat
            tri(m, (bx - 0.011, 0, bz), (bx + 0.011, 0, bz),
                (bx + h * rng_grass.uniform(0.15, 0.45), h, bz), (-0.3, 0.8, 0.5))
        made += 1


if FEATURES["grass"]:
    grass_patch(-8.0, 14.0, -8.5, -5.4, 600, 0.12, 0.45)          # band along the back of the yard
    grass_patch(-4.5, -1.2, -5.5, 0.3, 300, 0.08, 0.35)           # left side of the yard
    grass_patch(-4.2, -2.4, 0.3, 2.3, 120, 0.2, 0.7, near=True)   # tall grass, bottom-left foreground
    grass_patch(5.0, 8.0, 0.8, 2.4, 80, 0.08, 0.3)                # small patch, bottom-right

# ------------------------------------------------------------------ bahay kubo and chicken coop (right third)
def box6(m, x0, x1, y0, y1, z0, z1):
    """Closed box from six quads."""
    for q in ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
              [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
              [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
              [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
              [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
              [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]):
        poly(m, q)


def front_panel(m, x0, x1, y0, y1, z):        # wall piece in the XY plane, facing the camera
    poly(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])


def side_panel(m, z0, z1, y0, y1, x):         # wall piece in the ZY plane (left side)
    poly(m, [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)])


def strip(m, p0, p1, w, n):
    """Thin flat strip from p0 to p1, width w, lying on a surface with normal n (pushed 1 cm out)."""
    p0, p1, n = np.array(p0, float), np.array(p1, float), np.array(n, float)
    d = p1 - p0
    side = np.cross(d, n)
    side = side / (np.linalg.norm(side) + 1e-9) * w / 2
    o = n / (np.linalg.norm(n) + 1e-9) * 0.01
    poly(m, [tuple(p0 - side + o), tuple(p0 + side + o), tuple(p1 + side + o), tuple(p1 - side + o)])


def face_normal(a, b, c):
    n = np.cross(np.array(b) - np.array(a), np.array(c) - np.array(a))
    if np.dot(n, CAM - np.array(a)) < 0:
        n = -n
    return n / np.linalg.norm(n)


def hip_roof(xL, xR, zF, zB, ye, yr, inset, rng):
    zm = (zF + zB) / 2
    xa, xb = xL + inset, xR - inset
    E_FL, E_FR, E_BL, E_BR = (xL, ye, zF), (xR, ye, zF), (xL, ye, zB), (xR, ye, zB)
    RA, RB = (xa, yr, zm), (xb, yr, zm)
    poly("thatch", [E_FL, E_FR, RB, RA])          # front slope
    poly("thatch", [E_BL, E_BR, RB, RA])          # back slope
    poly("thatch", [E_FL, E_BL, RA])              # left hip
    poly("thatch", [E_FR, E_BR, RB])              # right hip
    nf, nl = face_normal(E_FL, E_FR, RB), face_normal(E_FL, E_BL, RA)
    for u in np.linspace(0.03, 0.97, 22):         # straw streaks, front slope
        p0 = np.array(E_FL) + (np.array(E_FR) - np.array(E_FL)) * u
        p1 = np.array(RA) + (np.array(RB) - np.array(RA)) * u
        strip("thatch_dark", p0, p1 + (p0 - p1) * rng.uniform(0.0, 0.35), 0.035, nf)
    for u in np.linspace(0.05, 0.95, 12):         # straw streaks, left hip
        p0 = np.array(E_FL) + (np.array(E_BL) - np.array(E_FL)) * u
        strip("thatch_dark", p0, np.array(RA) + (p0 - np.array(RA)) * rng.uniform(0.15, 0.45), 0.035, nl)
    for u in (0.22, 0.5, 0.78):                   # bamboo poles tied on the front slope
        p0 = np.array(E_FL) + (np.array(E_FR) - np.array(E_FL)) * u
        p1 = np.array(RA) + (np.array(RB) - np.array(RA)) * u
        strip("post", p0 + (p0 - p1) * 0.06, p1, 0.05, nf * 2)
    strip("thatch_dark", RA, RB, 0.12, (0, 1, 0))  # ridge cap
    # thick straw fringe hanging under the eaves (front and left)
    front_panel("thatch_dark", xL, xR, ye - 0.2, ye, zF + 0.002)
    side_panel("thatch_dark", zB, zF, ye - 0.2, ye, xL - 0.002)


def slats_front(x0, x1, y0, y1, z, step=0.13):
    for x in np.arange(x0 + step / 2, x1, step):
        front_panel("slat", x - 0.012, x + 0.012, y0, y1, z + 0.006)


def slats_side(z0, z1, y0, y1, x, step=0.13):
    for z in np.arange(z0 + step / 2, z1, step):
        side_panel("slat", z - 0.012, z + 0.012, y0, y1, x - 0.006)


def opening_front(x0, x1, y0, y1, z):
    front_panel("opening", x0, x1, y0, y1, z + 0.012)
    for a, b, c, d in ((x0 - 0.06, x1 + 0.06, y1, y1 + 0.06), (x0 - 0.06, x1 + 0.06, y0 - 0.06, y0),
                       (x0 - 0.06, x0, y0, y1), (x1, x1 + 0.06, y0, y1)):
        front_panel("post", a, b, c, d, z + 0.016)


def opening_side(z0, z1, y0, y1, x):
    side_panel("opening", z0, z1, y0, y1, x - 0.012)
    for a, b, c, d in ((z0 - 0.06, z1 + 0.06, y1, y1 + 0.06), (z0 - 0.06, z1 + 0.06, y0 - 0.06, y0),
                       (z0 - 0.06, z0, y0, y1), (z1, z1 + 0.06, y0, y1)):
        side_panel("post", a, b, c, d, x - 0.016)


def ladder(x0, x1, top, bottom, rungs):
    """Ladder leaning from top=(y, z) down to bottom=(0, z)."""
    (yt, zt), (yb, zb) = top, bottom
    for x in (x0, x1):
        poly("post", [(x - 0.035, yb, zb), (x + 0.035, yb, zb), (x + 0.035, yt, zt), (x - 0.035, yt, zt)])
        poly("post", [(x - 0.035, yb, zb), (x - 0.035, yb, zb - 0.05), (x - 0.035, yt, zt - 0.05), (x - 0.035, yt, zt)])
    for i in range(1, rungs + 1):
        u = i / (rungs + 1)
        y, z = yb + (yt - yb) * u, zb + (zt - zb) * u
        box6("post", x0, x1, y - 0.025, y + 0.025, z - 0.04, z + 0.02)


KUBO = dict(x0=1.6, x1=5.6, zF=-2.6, zB=-6.1, floor=1.0, wall_top=2.85)
if FEATURES["kubo"]:
    k = KUBO
    for px in (k["x0"], (k["x0"] + k["x1"]) / 2, k["x1"]):          # stilts
        for pz in (k["zF"], (k["zF"] + k["zB"]) / 2, k["zB"]):
            box6("post", px - 0.07, px + 0.07, 0.0, k["floor"], pz - 0.07, pz + 0.07)
    box6("post", k["x0"] - 0.1, k["x1"] + 0.1, k["floor"] - 0.12, k["floor"], k["zB"] - 0.1, k["zF"] + 0.1)  # floor
    box6("bamboo", k["x0"], k["x1"], k["floor"], k["wall_top"], k["zB"], k["zF"])                           # walls
    slats_front(k["x0"], k["x1"], k["floor"], k["wall_top"], k["zF"])
    slats_side(k["zB"], k["zF"], k["floor"], k["wall_top"], k["x0"])
    for y in (k["floor"] + 0.05, k["floor"] + 0.55, k["wall_top"] - 0.05):    # horizontal frame poles
        front_panel("post", k["x0"], k["x1"], y - 0.035, y + 0.035, k["zF"] + 0.02)
        side_panel("post", k["zB"], k["zF"], y - 0.035, y + 0.035, k["x0"] - 0.02)
    for px in (k["x0"], k["x1"]):                                               # corner posts
        box6("post", px - 0.08, px + 0.08, 0.0, k["wall_top"], k["zF"] - 0.08, k["zF"] + 0.08)
    opening_front(2.45, 3.15, k["floor"] + 0.05, 2.45, k["zF"])                # door
    opening_front(3.9, 4.95, 1.65, 2.35, k["zF"])                              # front window
    opening_side(-5.1, -3.9, 1.65, 2.35, k["x0"])                              # side window
    ladder(2.5, 3.1, (k["floor"], k["zF"] + 0.05), (0.0, k["zF"] + 1.0), 4)
    hip_roof(k["x0"] - 0.55, k["x1"] + 0.55, k["zF"] + 0.6, k["zB"] - 0.6, k["wall_top"] - 0.05, 5.3, 1.5, rng_yard)

COOP = dict(x0=3.3, x1=4.6, zF=-0.7, zB=-1.8, floor=0.35, wall_top=1.1)
if FEATURES["coop"]:
    c = COOP
    for px in (c["x0"] + 0.06, c["x1"] - 0.06):
        for pz in (c["zF"] - 0.06, c["zB"] + 0.06):
            box6("post", px - 0.04, px + 0.04, 0.0, c["floor"], pz - 0.04, pz + 0.04)
    box6("bamboo", c["x0"], c["x1"], c["floor"], c["wall_top"], c["zB"], c["zF"])
    slats_front(c["x0"], c["x1"], c["floor"], c["wall_top"], c["zF"], 0.09)
    slats_side(c["zB"], c["zF"], c["floor"], c["wall_top"], c["x0"], 0.09)
    opening_front(3.5, 3.85, c["floor"] + 0.03, 0.75, c["zF"])                 # little door
    zm = (c["zF"] + c["zB"]) / 2
    for zs in (c["zF"] + 0.25, c["zB"] - 0.25):                               # gable roof, ridge along x
        poly("thatch", [(c["x0"] - 0.2, c["wall_top"] - 0.05, zs), (c["x1"] + 0.2, c["wall_top"] - 0.05, zs),
                        (c["x1"] + 0.2, 1.65, zm), (c["x0"] - 0.2, 1.65, zm)])
    poly("bamboo", [(c["x0"], c["wall_top"], c["zF"]), (c["x0"], c["wall_top"], c["zB"]), (c["x0"], 1.6, zm)])  # gable end
    front_panel("thatch_dark", c["x0"] - 0.2, c["x1"] + 0.2, c["wall_top"] - 0.15, c["wall_top"] - 0.03, c["zF"] + 0.26)
    nf = face_normal((c["x0"], c["wall_top"], c["zF"] + 0.25), (c["x1"], c["wall_top"], c["zF"] + 0.25), (c["x1"], 1.65, zm))
    for u in np.linspace(0.04, 0.96, 12):
        x = c["x0"] - 0.2 + (c["x1"] - c["x0"] + 0.4) * u
        strip("thatch_dark", (x, c["wall_top"] - 0.05, c["zF"] + 0.25), (x, 1.5, zm + 0.12), 0.03, nf)
    # ramp from the little door down to the ground, with cleats
    poly("post", [(3.52, c["floor"], c["zF"]), (3.83, c["floor"], c["zF"]), (3.83, 0.0, c["zF"] + 0.7), (3.52, 0.0, c["zF"] + 0.7)])
    for u in (0.25, 0.5, 0.75):
        y, z = c["floor"] * (1 - u), c["zF"] + 0.7 * u
        box6("slat", 3.52, 3.83, y, y + 0.025, z - 0.02, z + 0.02)

# ------------------------------------------------------------------ chickens
# Each chicken gets its own set of materials (c<i>_<part>) so its node can be moved and tilted on its own
# later (pecking, running). Geometry is built around the chicken's feet at (0, 0, 0) and the node gets a
# translation to its spot in the yard (set after write_scene). Profiles face the camera like the other props.
CHICK_BASE = {
    "hen": ("hen_sun", "hen_shade", 4), "hen_dark": ("hen_dark_sun", "hen_dark_shade", 4),
    "roo": ("roo_sun", "roo_shade", 4), "hackle": ("hackle_sun", "hackle_shade", 4),
    "tail": ("tail_sun", "tail_shade", 3), "comb": ("comb_sun", "comb_shade", 3),
    "beak": ("beak_sun", "beak_shade", 3),
}
for _n, (_a, _b, _g) in CHICK_BASE.items():
    toon("chk_" + _n, P[_a], P[_b], _g)
materials["chk_tail"]["inputs"]["hi"] = 1.0
pure("chk_eye", P["eye"])

# (x, z, facing +1 right / -1 left, rooster?)
CHICKENS = [(-0.9, 0.3, 1, True), (-1.8, 0.6, 1, False), (-1.5, -0.9, 1, False),
            (-0.2, -0.4, -1, False), (-2.2, -0.3, 1, False), (0.5, 1.0, -1, False)]
CHICK_SCALE = 1.2


def chicken(i, facing, rooster, rng):
    """Body group (pivot at the feet) and head group (pivot at the neck base) as separate nodes,
    so the head can bend down to peck while the body only leans."""
    s = CHICK_SCALE * (1.2 if rooster else 1.0) * rng.uniform(0.93, 1.05)
    parts, heads = {}, {}
    NB = (0.08, 0.24)                    # neck base, in the unscaled chicken drawing

    def m(part, head=False):
        name = "c%d_%s%s" % (i, part, "_h" if head else "")
        if name not in materials:
            materials[name] = {"program": materials["chk_" + part]["program"],
                               "inputs": dict(materials["chk_" + part]["inputs"])}
        (heads if head else parts)[part] = name
        return name

    def X(x):
        return facing * x * s

    def Y(y):
        return y * s

    def HX(x):
        return facing * (x - NB[0]) * s

    def HY(y):
        return (y - NB[1]) * s

    body = m("roo" if rooster else "hen")
    dark = m("tail" if rooster else "hen_dark")
    # tail (behind the body)
    if rooster:
        for j, (h, back) in enumerate(((0.44, 0.2), (0.4, 0.23), (0.35, 0.24), (0.31, 0.22))):
            pts = [(-0.1 - back * t, 0.24 + (h - 0.24) * math.sin(math.pi * t * 0.8) - 0.12 * t * t) for t in np.linspace(0, 1, 8)]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                w = 0.028 * (1 - 0.5 * (x0 / -0.45))
                poly(dark, [(X(x0), Y(y0 - w), -0.012 - 0.002 * j), (X(x1), Y(y1 - w), -0.012 - 0.002 * j),
                            (X(x1), Y(y1 + w), -0.012 - 0.002 * j), (X(x0), Y(y0 + w), -0.012 - 0.002 * j)])
    else:
        poly(dark, [(X(-0.1), Y(0.16), -0.01), (X(-0.13), Y(0.27), -0.01), (X(-0.24), Y(0.37), -0.01),
                    (X(-0.22), Y(0.24), -0.01)])
    # legs
    leg = m("beak")
    for lx in (0.0, -0.05):
        poly(leg, [(X(lx - 0.008), Y(0.11), -0.008), (X(lx + 0.008), Y(0.11), -0.008),
                   (X(lx + 0.02 + 0.006), 0.0, -0.008), (X(lx + 0.02 - 0.006), 0.0, -0.008)])
        tri(leg, (X(lx - 0.02), 0.0, -0.007), (X(lx + 0.07), 0.0, -0.007), (X(lx + 0.02), Y(0.02), -0.007))
    # body, breast, wing
    disc(body, X(0.0), Y(0.2), 0.0, 0.17 * s, 0.12 * s, 16)
    disc(body, X(0.08), Y(0.23), 0.002, 0.09 * s, 0.09 * s, 12)
    disc(dark if not rooster else m("hen_dark"), X(-0.03), Y(0.2), 0.01, 0.1 * s, 0.06 * s, 12)
    # head group: neck, head, comb, wattle, beak, eye (built around the neck base)
    neck = m("hackle" if rooster else "hen", head=True)
    disc(neck, HX(0.11), HY(0.31), 0.004, 0.055 * s, 0.09 * s, 12)
    disc(neck, HX(0.14), HY(0.4), 0.006, 0.048 * s, 0.045 * s, 12)
    comb = m("comb", head=True)
    for cx, cr in ((0.12, 0.018), (0.145, 0.024), (0.17, 0.018)) if rooster else ((0.145, 0.016),):
        disc(comb, HX(cx), HY(0.445), 0.007, cr * s, cr * s * 1.2, 8)
    disc(comb, HX(0.17), HY(0.36), 0.008, (0.02 if rooster else 0.012) * s, (0.03 if rooster else 0.016) * s, 8)
    beak = m("beak", head=True)
    tri(beak, (HX(0.18), HY(0.415), 0.01), (HX(0.18), HY(0.39), 0.01), (HX(0.215), HY(0.398), 0.01))
    disc(m("eye", head=True), HX(0.15), HY(0.41), 0.014, 0.009 * s, 0.009 * s, 6)
    return parts, heads, (facing * NB[0] * s, NB[1] * s), s


CHICK_PARTS = {}
if FEATURES["chickens"]:
    rng_chk = random.Random(406)
    for i, (cx, cz, facing, rooster) in enumerate(CHICKENS):
        CHICK_PARTS[i] = chicken(i, facing, rooster, rng_chk)

# ------------------------------------------------------------------ farmer
# Built around his feet at (0, 0, 0), facing left toward the chickens; the node gets his yard position.
# The throwing arm (his right, screen left) is built around its shoulder and is a separate node,
# so the next round can swing it for the throw.
FARMER = (0.3, 0.0, 0.0)
SHOULDER = (-0.19, 1.38)          # throwing-arm shoulder, relative to his feet
FARMER_NODES, ARM_NODES = [], []
if FEATURES["farmer"]:
    for _n, _a, _b, _g in (("f_shirt", "shirt_sun", "shirt_shade", 5), ("f_pants", "pants_sun", "pants_shade", 5),
                           ("f_skin", "skin_sun", "skin_shade", 4), ("f_hat", "hat_sun", "hat_shade", 8),
                           ("f_hat_dark", "hat_dark_sun", "hat_dark_shade", 8), ("f_tray", "tray_sun", "tray_shade", 9),
                           ("f_rim", "rim_sun", "rim_shade", 8), ("f_corn", "corn_sun", "corn_shade", 12),
                           ("f_arm_shirt", "shirt_sun", "shirt_shade", 5), ("f_arm_skin", "skin_sun", "skin_shade", 4)):
        toon(_n, P[_a], P[_b], _g)
    materials["f_shirt"]["inputs"]["hi"] = 1.0
    materials["f_arm_shirt"]["inputs"]["hi"] = 1.0
    pure("f_hair", P["hair"])
    pure("f_eye", P["eye"])
    FARMER_NODES = ["f_shirt", "f_pants", "f_skin", "f_hat", "f_hat_dark", "f_tray", "f_rim", "f_corn", "f_hair", "f_eye"]
    ARM_NODES = ["f_arm_shirt", "f_arm_skin"]

    def seg(m, a, b, wa, wb, z):
        """Tapered limb segment from a=(x, y) to b=(x, y), widths wa -> wb, flat at depth z."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) + 1e-9
        px, py = -dy / ln, dx / ln
        poly(m, [(a[0] + px * wa, a[1] + py * wa, z), (a[0] - px * wa, a[1] - py * wa, z),
                 (b[0] - px * wb, b[1] - py * wb, z), (b[0] + px * wb, b[1] + py * wb, z)])

    # feet (bare, pointing left) and calves below rolled-up pants
    for fx in (-0.08, 0.08):
        disc("f_skin", fx - 0.05, 0.03, -0.02, 0.09, 0.035, 10)
        seg("f_skin", (fx, 0.05), (fx, 0.36), 0.04, 0.045, -0.02)
    # rolled pants: two legs plus the turned-up cuffs
    seg("f_pants", (-0.08, 0.32), (-0.07, 0.92), 0.065, 0.085, -0.015)
    seg("f_pants", (0.08, 0.32), (0.07, 0.92), 0.065, 0.085, -0.015)
    for fx in (-0.08, 0.08):
        poly("f_pants", [(fx - 0.075, 0.3, -0.012), (fx + 0.075, 0.3, -0.012), (fx + 0.075, 0.38, -0.012), (fx - 0.075, 0.38, -0.012)])
    # loose white shirt, untucked, with a little V at the collar
    poly("f_shirt", [(x, y, 0.0) for x, y in [(-0.19, 0.84), (0.19, 0.84), (0.21, 1.3), (0.16, 1.42), (-0.16, 1.42), (-0.21, 1.3)]])
    tri("f_skin", (-0.05, 1.42, 0.004), (0.05, 1.42, 0.004), (0.0, 1.33, 0.004))
    # neck and head (face turned a little left), ear, eye
    seg("f_skin", (0.0, 1.4), (0.0, 1.5), 0.05, 0.05, -0.002)
    disc("f_skin", -0.015, 1.57, 0.001, 0.095, 0.11, 14)
    disc("f_skin", 0.07, 1.56, 0.0, 0.022, 0.03, 8)          # ear
    disc("f_hair", 0.055, 1.61, -0.001, 0.07, 0.05, 10)      # hair showing under the hat at the back
    disc("f_eye", -0.06, 1.575, 0.006, 0.011, 0.013, 6)
    # salakot: wide shallow cone, dark underside, weave rings on top
    disc("f_hat_dark", 0.0, 1.62, 0.008, 0.42, 0.06, 20)
    poly("f_hat", [(-0.43, 1.625, 0.01), (0.43, 1.625, 0.01), (0.0, 1.86, 0.01)])
    for u in (0.3, 0.55, 0.8):
        y = 1.625 + 0.235 * (1 - u)
        w = 0.43 * u
        seg("f_hat_dark", (-w, y - 0.004), (w, y - 0.004), 0.006, 0.006, 0.011)
    disc("f_hat_dark", 0.0, 1.862, 0.012, 0.03, 0.02, 8)     # little knob on top
    # tray arm (his left, screen right): sleeve, forearm, hand on the bilao rim
    seg("f_shirt", (0.18, 1.38), (0.25, 1.12), 0.075, 0.065, 0.02)
    seg("f_skin", (0.25, 1.12), (0.1, 1.03), 0.05, 0.042, 0.03)
    # bilao (round woven tray) at his hip, with a heap of yellow corn
    disc("f_rim", 0.1, 1.03, 0.05, 0.3, 0.085, 22)
    disc("f_tray", 0.1, 1.04, 0.055, 0.27, 0.065, 22)
    disc("f_corn", 0.1, 1.065, 0.06, 0.16, 0.035, 14)
    disc("f_skin", -0.13, 1.035, 0.065, 0.038, 0.032, 8)     # hand gripping the far rim

    # throwing arm, built around its shoulder (node origin = shoulder): reaches forward-down to the left
    seg("f_arm_shirt", (0.0, 0.0), (-0.1, -0.24), 0.075, 0.065, 0.025)
    seg("f_arm_skin", (-0.1, -0.24), (-0.27, -0.33), 0.05, 0.042, 0.03)
    disc("f_arm_skin", -0.3, -0.345, 0.032, 0.055, 0.045, 8)  # open hand

# ------------------------------------------------------------------ the throw: arm swing + flying corn
# Arm angle (degrees, around the shoulder; + swings the hand toward the bilao, - flings it out left).
ARM_KEYS = [(0.0, 65), (1.2, 65), (1.6, 40), (2.0, -45), (2.3, -50), (3.0, 0), (4.6, 0),
            (5.2, 65), (5.8, 65), (6.2, 40), (6.6, -45), (6.9, -50), (7.6, 0), (10.0, 0)]
RELEASES = [1.95, 6.55]            # corn leaves the hand as the arm swings past
HAND = (-0.3, -0.345)              # hand position relative to the shoulder in the built pose


def keyed(keys, t):
    for (t0, a0), (t1, a1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            return a0 + (a1 - a0) * u
    return keys[-1][1]


def hand_world(t):
    a = math.radians(keyed(ARM_KEYS, t))
    hx, hy = HAND[0] * math.cos(a) - HAND[1] * math.sin(a), HAND[0] * math.sin(a) + HAND[1] * math.cos(a)
    return np.array([FARMER[0] + SHOULDER[0] + hx, FARMER[1] + SHOULDER[1] + hy, FARMER[2] + 0.05])


CORN = []                          # (node material, release time, start, target, flight time, arc height)
if FEATURES["farmer"]:
    rng_corn = random.Random(407)
    for j, tr in enumerate(RELEASES):
        p0 = hand_world(tr)
        for k in range(6):
            name = "corn%d" % (j * 6 + k)
            toon(name, P["corn_sun"], P["corn_shade"], 12)
            for _ in range(14):    # a loose handful around the node origin
                gx, gz = rng_corn.uniform(-0.25, 0.25), rng_corn.uniform(-0.18, 0.18)
                disc(name, gx, 0.018, gz, 0.022, 0.022, 6)
            target = np.array([rng_corn.uniform(-2.0, -0.3), 0.0, rng_corn.uniform(-1.0, 1.0)])
            CORN.append((name, tr, p0, target, rng_corn.uniform(0.5, 0.75), rng_corn.uniform(0.3, 0.55)))
    NO_SHADOW = NO_SHADOW + tuple(c[0] for c in CORN)

# ------------------------------------------------------------------ lights and camera
nodes.append({"name": "sun", "type": "light", "shape": "sun", "translation": FARM_STYLE["sun_translation"],
              "target": [0, 0, 0], "energy": FARM_STYLE["sun_energy"], "angle": 0.01})
nodes.append({"name": "sky", "type": "light", "shape": "environment", "energy": FARM_STYLE["sky_energy"],
              "material": {"program": "sky", "inputs": {
                  "top": C(P["sky_top"]), "low": C(P["sky_low"]),
                  "white": C(P["sky_white"]), "shade": C(P["sky_shade"])}}})
nodes.append({"name": "cam", "type": "camera", "translation": CAM.tolist(), "target": TARGET.tolist(),
              "material": {"program": "std/camera", "inputs": {"lens": LENS}}})

# ------------------------------------------------------------------ animation: very slow push in
times = [i / FPS for i in range(FPS * DUR + 1)]
tracks = []


def track(node, prop, fn):
    tracks.append({"path": ["nodes", node, prop],
                   "keys": [[round(t, 5), [round(float(v), 5) for v in fn(t)]] for t in times]})


def push(t):
    u = t / DUR
    return 0.35 * u * u * (3 - 2 * u)


track("cam", "translation", lambda t: (CAM + _F * push(t)).tolist())
track("cam", "target", lambda t: (TARGET + _F * push(t)).tolist())

if FEATURES["farmer"]:
    def arm_rot(t):
        a = math.radians(keyed(ARM_KEYS, t))
        return (0.0, 0.0, math.sin(a / 2), math.cos(a / 2))
    for _n in ARM_NODES:
        track("m_" + _n, "rotation", arm_rot)

    def corn_track(tr, p0, p1, dur, arc):
        def pos(t):
            if t < tr:
                return p0
            u = min(1.0, (t - tr) / dur)
            return p0 + (p1 - p0) * u + np.array([0.0, arc * 4 * u * (1 - u), 0.0])

        def scl(t):
            if t < tr:
                return (0.001, 0.001, 0.001)          # hidden in the hand until the throw
            u = min(1.0, (t - tr) / dur)
            k = 0.35 + 0.65 * u                        # the handful spreads out as it flies
            return (k, k, k)
        return pos, scl
    for name, tr, p0, p1, dur, arc in CORN:
        _pos, _scl = corn_track(tr, p0, p1, dur, arc)
        track("m_" + name, "translation", _pos)
        track("m_" + name, "scale", _scl)

# ------------------------------------------------------------------ chickens: hurry to the corn and peck
# Each chicken waits (with an occasional peck), then when a throw lands it hurries to the nearest
# handful in front of it (they never turn around), stops with its beak over the corn and pecks fast.
# Body leans forward when running or pecking; the head bends down about 75 degrees for each peck.
CROW = (4.3, 5.1)          # the rooster stretches up to crow between the two throws


def smooth01(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def peck_shape(t, pecks):
    v = 0.0
    for p in pecks:
        u = t - p
        if 0.0 <= u < 0.1:
            v = max(v, smooth01(u / 0.1))
        elif 0.1 <= u < 0.16:
            v = 1.0
        elif 0.16 <= u < 0.28:
            v = max(v, 1.0 - smooth01((u - 0.16) / 0.12))
    return v


def plan_chicken(x0, z0, f, rooster, sc, rng):
    """Waypoints (t, x, z), running intervals and peck start times for one chicken."""
    wps, moves = [(0.0, x0, z0)], []
    cur, t_free = (x0, z0), 0.0
    for tr in RELEASES:
        batch = [c for c in CORN if c[1] == tr]
        if not batch:
            continue
        land = max(c[1] + c[4] for c in batch)
        t_go = max(land + 0.15 + (0.0 if rooster else rng.uniform(0.0, 0.45)), t_free + 0.2)
        ahead = [c[3] for c in batch if (c[3][0] - cur[0]) * f > 0.05]
        if not ahead:
            continue
        p = min(ahead, key=lambda q: math.hypot(q[0] - cur[0], q[2] - cur[1]))
        stop = (p[0] - f * 0.3 * sc, p[2] + rng.uniform(-0.12, 0.12))
        dist = math.hypot(stop[0] - cur[0], stop[1] - cur[1])
        if dist < 0.12:
            continue
        dur = max(0.45, dist / 1.1)
        wps += [(t_go, cur[0], cur[1]), (t_go + dur, stop[0], stop[1])]
        moves.append((t_go, t_go + dur))
        cur, t_free = stop, t_go + dur
    pecks, t = [], rng.uniform(0.2, 0.9)
    while t < DUR - 0.3:
        busy = [mv for mv in moves if mv[0] - 0.3 <= t <= mv[1]]
        if busy:
            t = busy[0][1] + 0.05
            continue
        if rooster and CROW[0] - 0.3 <= t <= CROW[1]:
            t = CROW[1] + 0.1
            continue
        pecks.append(t)
        eager = t > RELEASES[0] + 0.7          # corn is down: peck fast
        t += 0.28 + (rng.uniform(0.25, 0.55) if eager else rng.uniform(0.8, 1.7))
    return wps, moves, pecks


def chicken_state(t, plan, rooster, sc, phase):
    """(x, z, bob, body lean deg, head bend deg) at time t."""
    wps, moves, pecks = plan
    x, z = wps[0][1], wps[0][2]
    for (ta, xa, za), (tb, xb, zb) in zip(wps, wps[1:]):
        if t >= tb:
            x, z = xb, zb
        elif t > ta:
            u = smooth01((t - ta) / (tb - ta))
            x, z = xa + (xb - xa) * u, za + (zb - za) * u
            break
        else:
            break
    run = 0.0
    for a, b in moves:
        if a <= t <= b:
            run = min(smooth01((t - a) / 0.15), smooth01((b - t) / 0.15))
    bob = 0.025 * sc * abs(math.sin(math.pi * 7.0 * t)) * run
    pk = peck_shape(t, pecks)
    body = 20.0 * pk + 10.0 * run
    head = 75.0 * pk + 6.0 * math.sin(math.tau * 0.6 * t + phase) * (1 - pk) * (1 - run)
    if rooster:
        cr = min(smooth01((t - CROW[0]) / 0.25), smooth01((CROW[1] - t) / 0.25))
        body -= 12.0 * cr                   # lean back
        head -= 40.0 * cr                   # head up to crow
    return x, z, bob, body, head


def chicken_tracks(st, f, nb, parts, heads):
    def at(t):
        return st[min(len(st) - 1, int(round(t * FPS)))]

    def quat(deg):
        a = -f * math.radians(deg)          # + deg tips the chicken toward the way it faces
        return (0.0, 0.0, math.sin(a / 2), math.cos(a / 2))

    def body_T(t):
        x, z, bob, b, h = at(t)
        return (x, bob, z)

    def body_R(t):
        return quat(at(t)[3])

    def head_T(t):                          # neck base rides on the leaning body
        x, z, bob, b, h = at(t)
        a = -f * math.radians(b)
        return (x + nb[0] * math.cos(a) - nb[1] * math.sin(a), bob + nb[0] * math.sin(a) + nb[1] * math.cos(a), z)

    def head_R(t):
        x, z, bob, b, h = at(t)
        return quat(b + h)

    for name in parts.values():
        track("m_" + name, "translation", body_T)
        track("m_" + name, "rotation", body_R)
    for name in heads.values():
        track("m_" + name, "translation", head_T)
        track("m_" + name, "rotation", head_R)


if FEATURES["chickens"]:
    rng_plan = random.Random(408)
    for i, (cx, cz, f, rooster) in enumerate(CHICKENS):
        parts, heads, nb, sc = CHICK_PARTS[i]
        plan = plan_chicken(cx, cz, f, rooster, sc, rng_plan)
        phase = rng_plan.uniform(0, math.tau)
        st = [chicken_state(t, plan, rooster, sc, phase) for t in times]
        chicken_tracks(st, f, nb, parts, heads)

# ------------------------------------------------------------------ write scene
write_scene(OUT, GEO, programs, materials, buffers, geometry, nodes, tracks, DUR, FPS, [1280, 720])

# kit only turns shadows off for ghibli.py's names, so do it here for this scene's far layers and grass
_scene_path = os.path.join(OUT, "ghibli.json")
with open(_scene_path) as fh:
    _scene = json.load(fh)
_chick_pos = {}
for i, (parts, heads, nb, sc) in CHICK_PARTS.items():
    for name in parts.values():
        _chick_pos["m_" + name] = [CHICKENS[i][0], 0.0, CHICKENS[i][1]]
    for name in heads.values():
        _chick_pos["m_" + name] = [CHICKENS[i][0] + nb[0], nb[1], CHICKENS[i][1]]
_chick_pos.update({"m_" + n: list(FARMER) for n in FARMER_NODES})
_chick_pos.update({"m_" + n: [FARMER[0] + SHOULDER[0], FARMER[1] + SHOULDER[1], FARMER[2]] for n in ARM_NODES})
for _n in _scene["nodes"]:
    if _n.get("type") == "mesh" and _n.get("materials", [None])[0] in NO_SHADOW:
        _n["visible_shadow"] = False
    if _n["name"] in _chick_pos:          # chickens are built around their feet; place them in the yard
        _n["translation"] = _chick_pos[_n["name"]]
with open(_scene_path, "w") as fh:
    json.dump(_scene, fh)

# ------------------------------------------------------------------ render
VORK = os.environ.get("VORK_BIN")
STILL = os.environ.get("STILL")
if not VORK:
    print("Scene generated. Rendering skipped: VORK_BIN is not set.", flush=True)
    raise SystemExit(0)
if STILL:
    render_scene(VORK, OUT, profile="std/final", resolution="960x540", at=STILL, out_file="/content/still.png", paint=FARM_STYLE["paint"], look=FARM_STYLE["look"], bleed=FARM_STYLE["bleed"])
    raise SystemExit(0)

silent_mp4 = render_scene(VORK, OUT, profile="std/final", paint=FARM_STYLE["paint"], look=FARM_STYLE["look"], bleed=FARM_STYLE["bleed"])
print("Full render done (no sound yet):", silent_mp4, flush=True)
