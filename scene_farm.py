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
    "kubo": True, "coop": True, "chickens": True, "farmer": False,     # later rounds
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
    # flat (unlit) far layers: nearer = greener and darker, farther = bluer and paler
    "hill_mid": "5f9264", "hill_right": "6a9a6a", "mtn_near": "6f9c96", "mtn_far": "8fb3b8",
    "mtn_farthest": "aec8cc", "mist": "bcd3cf", "mist_low": "d6e4df", "mist_far": "c9dcdb", "mist_far_low": "dde8e5",
}
P = FARM_PALETTE
FARM_STYLE = {
    "sun_translation": [-14.0, 9.0, 5.0],   # from the left and a little in front: lights the faces we see
    "sun_energy": 5.0,
    "sky_energy": 1.0,
}
NO_SHADOW = ("hill_mid", "hill_right", "mtn_near", "mtn_far", "mtn_farthest", "mist", "mist_low", "mist_far", "mist_far_low",
             "grass_a", "grass_b")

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
flat("opening", P["opening"])          # unlit, so the shared shadow tint cannot turn it blue-grey
for n, a in [("grass_a", 0.05), ("grass_b", 0.05), ("banana", 0.012), ("banana_dark", 0.01),
             ("pine", 0.004), ("tree_mid", 0.006)]:
    materials[n]["inputs"]["sway"] = a
for n in ("banana", "banana_dark", "pine", "tree_mid", "terrace", "grass_b"):
    materials[n]["inputs"]["hi"] = 1.0
for n in ("hill_mid", "hill_right", "mtn_near", "mtn_far", "mtn_farthest", "mist", "mist_low", "mist_far", "mist_far_low"):
    flat(n, P[n])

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
if FEATURES["mist"]:
    ridge("mist_far", -95.0, -120, 130, -2.0, lambda x: 6.5 + 0.8 * math.sin(x * 0.07) + 0.4 * math.sin(x * 0.23))
    ridge("mist_far_low", -94.0, -120, 130, -2.0, lambda x: 4.8 + 0.6 * math.sin(x * 0.09 + 1.0))
if FEATURES["mountains"]:
    ridge("mtn_near", -70.0, -90, 95, -2.0,
          lambda x: 3.0 + 13.0 * math.exp(-((x - 6.5) / 20) ** 2) + 5.0 * math.exp(-((x + 35) / 16) ** 2)
          + 0.5 * math.sin(x * 0.5) + 0.3 * math.sin(x * 1.3))
if FEATURES["mist"]:
    ridge("mist", -52.0, -90, 95, -2.0, lambda x: 3.2 + 0.7 * math.sin(x * 0.09) + 0.4 * math.sin(x * 0.31))
    ridge("mist_low", -51.0, -90, 95, -2.0, lambda x: 2.0 + 0.5 * math.sin(x * 0.12 + 2.0))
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
if FEATURES["grass"]:
    for _ in range(900):   # band along the back of the yard
        x = rng_grass.uniform(-8, 14)
        z = rng_grass.uniform(-8.5, YARD_C[1] - 3.8)
        blade(rng_grass.choice(("grass_a", "grass_a", "grass_b")), x, z,
              rng_grass.uniform(0.2, 0.55), 0.035, rng_grass.uniform(-0.08, 0.12))
    for _ in range(380):   # tall leafy grass, bottom-left foreground
        x = rng_grass.uniform(-4.2, -1.0)
        z = rng_grass.uniform(0.3, 2.3)
        blade(rng_grass.choice(("grass_a", "grass_b")), x, z,
              rng_grass.uniform(0.3, 0.9), 0.06, rng_grass.uniform(-0.15, 0.2))
    for _ in range(260):   # tufts along the left side of the yard
        blade("grass_a", rng_grass.uniform(-4.5, -1.2), rng_grass.uniform(-5.5, 0.3),
              rng_grass.uniform(0.15, 0.45), 0.035, rng_grass.uniform(-0.08, 0.1))
    for _ in range(150):   # small patch, bottom-right
        blade("grass_b", rng_grass.uniform(5.0, 8.0), rng_grass.uniform(0.8, 2.4),
              rng_grass.uniform(0.15, 0.4), 0.04, rng_grass.uniform(-0.08, 0.1))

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
flat("chk_eye", P["eye"])

# (x, z, facing +1 right / -1 left, rooster?)
CHICKENS = [(-0.7, 0.4, 1, True), (-1.7, 0.9, 1, False), (-1.4, -1.0, 1, False),
            (-0.1, -0.3, -1, False), (-2.3, -0.2, 1, False), (0.6, 1.2, -1, False)]
CHICK_SCALE = 1.2


def chicken(i, facing, rooster, rng):
    s = CHICK_SCALE * (1.2 if rooster else 1.0) * rng.uniform(0.93, 1.05)
    parts = {}

    def m(part):
        name = "c%d_%s" % (i, part)
        if name not in materials:
            materials[name] = {"program": materials["chk_" + part]["program"],
                               "inputs": dict(materials["chk_" + part]["inputs"])}
        parts[part] = name
        return name

    def X(x):
        return facing * x * s

    def Y(y):
        return y * s

    body = m("roo" if rooster else "hen")
    dark = m("tail" if rooster else "hen_dark")
    # tail (behind the body)
    if rooster:
        for j, (h, back) in enumerate(((0.52, 0.3), (0.46, 0.34), (0.4, 0.36), (0.34, 0.33))):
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
    # neck and head (rooster: golden hackle)
    neck = m("hackle") if rooster else body
    disc(neck, X(0.11), Y(0.31), 0.004, 0.055 * s, 0.09 * s, 12)
    disc(neck, X(0.14), Y(0.4), 0.006, 0.048 * s, 0.045 * s, 12)
    comb = m("comb")
    for cx, cr in ((0.12, 0.018), (0.145, 0.024), (0.17, 0.018)) if rooster else ((0.145, 0.016),):
        disc(comb, X(cx), Y(0.445), 0.007, cr * s, cr * s * 1.2, 8)
    disc(comb, X(0.17), Y(0.36), 0.008, (0.02 if rooster else 0.012) * s, (0.03 if rooster else 0.016) * s, 8)
    beak = m("beak")
    tri(beak, (X(0.18), Y(0.415), 0.01), (X(0.18), Y(0.39), 0.01), (X(0.215), Y(0.398), 0.01))
    disc(m("eye"), X(0.15), Y(0.41), 0.014, 0.009 * s, 0.009 * s, 6)
    return parts


CHICK_PARTS = {}
if FEATURES["chickens"]:
    rng_chk = random.Random(406)
    for i, (cx, cz, facing, rooster) in enumerate(CHICKENS):
        CHICK_PARTS[i] = chicken(i, facing, rooster, rng_chk)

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

# ------------------------------------------------------------------ write scene
write_scene(OUT, GEO, programs, materials, buffers, geometry, nodes, tracks, DUR, FPS, [1280, 720])

# kit only turns shadows off for ghibli.py's names, so do it here for this scene's far layers and grass
_scene_path = os.path.join(OUT, "ghibli.json")
with open(_scene_path) as fh:
    _scene = json.load(fh)
_chick_pos = {"m_c%d_%s" % (i, part): [CHICKENS[i][0], 0.0, CHICKENS[i][1]]
              for i, parts in CHICK_PARTS.items() for part in parts}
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
    render_scene(VORK, OUT, profile="std/final", resolution="960x540", at=STILL, out_file="/content/still.png")
    raise SystemExit(0)

silent_mp4 = render_scene(VORK, OUT, profile="std/final")
print("Full render done (no sound yet):", silent_mp4, flush=True)
