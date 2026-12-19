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
    toon, flat, tri, poly, limb, clump,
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
    "kubo": False, "chickens": False, "farmer": False,     # later rounds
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
        for k in range(n):
            for edge in (left, right):
                if k > 3 and rng.random() < 0.18:   # torn strip: skip this half-panel
                    continue
                poly(mat, [(mid[k][0], mid[k][1], zl), (edge[k][0], edge[k][1], zl),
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
    banana(-2.1, 1.0, 2.3, rng_trees, 9)
    banana(-1.5, -0.8, 2.6, rng_trees, 8)
    banana(-3.2, -2.6, 2.2, rng_trees, 7)
    banana(4.8, -6.0, 2.2, rng_trees, 7)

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
for _n in _scene["nodes"]:
    if _n.get("type") == "mesh" and _n.get("materials", [None])[0] in NO_SHADOW:
        _n["visible_shadow"] = False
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
