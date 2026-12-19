"""Jungle river (shot 4 environment), rebuilt to match refs/jungle_concept.webp.

Layout (see ART.md "Jungle river"):
  - flat ground at y = 0, river surface at y = 0.03 curving away upstream (toward -z)
  - camera low on the left shore looking upstream, slightly tilted up
  - huge mossy trunk filling the left third, slim trunk at the right edge
  - foliage walls on both banks, canopy closing the top with one glowing gap
  - far jungle masses so the river disappears into green mist

Run modes (same as ghibli.py):
  no VORK_BIN  -> write scene, skip render
  STILL=<sec>  -> render a still to /content/still.png
  otherwise    -> full render + ambience sound + merge to jungle.mp4
"""
import math, random, os
import numpy as np
from style import C, PALETTE, STYLE, PROGRAMS

from kit import (
    toon, flat, clone,
    tri, poly, disc, rect, box, limb, clump,
    materials, buffers, geometry, nodes, M,
    write_scene, render_scene, tone, smooth, add_sound, write_wav, merge_audio_video,
)
import kit

# ------------------------------------------------------------------ random streams (one per section)
rng_banks   = random.Random(302)
rng_rocks   = random.Random(306)
rng_trees   = random.Random(303)
rng_walls   = random.Random(304)
rng_canopy  = random.Random(307)
rng_far     = random.Random(308)
rng_details = random.Random(305)

OUT = os.path.expanduser("~/ghibli-scene/output")
GEO = os.path.join(OUT, "geo")
os.makedirs(GEO, exist_ok=True)
FPS, DUR = 24, 10

# ------------------------------------------------------------------ feature toggles
FEATURES = {
    "rocks": True,
    "trunks": True,
    "walls": True,        # foliage walls along both banks
    "canopy": True,       # leaf masses closing the top of the frame
    "far": True,          # distant jungle masses at the end of the river
    "vines": False,       # later round
    "ferns": False,       # later round
    "sunbeams": False,    # later round
}

# ------------------------------------------------------------------ jungle palette (scene overrides; style.py untouched)
# Colours follow ART.md "Jungle river" (picked from refs/jungle_concept.webp).
JUNGLE_PALETTE = {
    # ground (path colour = ground colour, so the valley path stays hidden)
    "ground_g1": "3e6b34", "ground_g2": "31582c", "ground_path": "3e6b34",
    "ground_shade": "1f3b2c", "ground_near": "2e5a2e",
    "ground_band_sun": "4f7d3d", "ground_band_shade": "2f5530",
    # water
    "river_deep": "1f6f6a", "river_shallow": "3aa596", "river_sky": "c9e3b8", "river_glint": "f2e7a0",
    # banks and rocks
    "bank_mud_sun": "5a4a30", "bank_mud_shade": "2e2618",
    "bank_moss_sun": "56783a", "bank_moss_shade": "2a4228",
    "rock_sun": "6f7058", "rock_shade": "33372c",
    "moss_sun": "8a9c44", "moss_shade": "4a5a2a",
    # trees and foliage
    "bark_sun": "9a8a52", "bark_shade": "3c3a26",
    "leaf_sun": "3f7d3d", "leaf_shade": "1d3b33",
    "leafHi_sun": "b8d25a", "leafHi_shade": "4f7d3d",
    "leafDeep_sun": "2a5a40", "leafDeep_shade": "16302a",
    # distant jungle (pale, misty)
    "far1": "6f9c7e", "far2": "86b494", "far3": "9fc7a8",
    # sky: only seen through the canopy gap, so a warm glowing green-gold
    "sky_top": "cfe3a4", "sky_low": "eef0c4", "sky_white": "fffbe6", "sky_shade": "b4cf9c",
}
JUNGLE_STYLE = {
    "sun_translation": [-8.0, 20.0, 8.0],     # high, a little left and behind the camera: lights leaf tops, trunk, water
    "sun_energy": 3.5,
    "sky_energy": 1.0,                         # keeps the gap in the canopy bright
}
NO_SHADOW = ("j_leaf", "j_leafHi", "j_leafDeep", "far1", "far2", "far3")   # leaves don't cast shadows (this round)
P = JUNGLE_PALETTE

# ------------------------------------------------------------------ camera and framing helpers
CAM = np.array([-0.7, 0.7, 0.0])
TARGET = np.array([0.3, 1.3, -12.0])          # slight upward tilt: horizon a little below centre
LENS = 35
TAN_H = math.tan(math.radians(54.4) / 2)       # 35 mm horizontal half-angle
TAN_V = TAN_H * 9 / 16
kit.CAM = CAM

_F = (TARGET - CAM) / np.linalg.norm(TARGET - CAM)
_R = np.cross(_F, [0, 1, 0]); _R /= np.linalg.norm(_R)
_U = np.cross(_R, _F)


def frame_xy(p):
    """Project a world point to frame coords: x, y in -1..1 inside the frame; also returns depth."""
    d = np.asarray(p, float) - CAM
    z = float(d @ _F)
    if z <= 1e-6:
        return None
    return float(d @ _R) / (z * TAN_H), float(d @ _U) / (z * TAN_V), z


def at_frame(fx, fy_or_ground, depth):
    """World point at frame x = fx and the given depth; y is a world height (pass a number)."""
    p = CAM + _F * depth + _R * (fx * depth * TAN_H)
    return np.array([p[0], fy_or_ground, p[2]])


# The glowing gap in the canopy (upper centre, slightly left), in frame coords.
GAP = (-0.30, 0.12, 0.42, 1.05)   # x0, x1, y0, y1


def hits_gap(p, r):
    f = frame_xy(p)
    if f is None:
        return False
    fx, fy, z = f
    rx, ry = r / (z * TAN_H), r / (z * TAN_V)
    x0, x1, y0, y1 = GAP
    return fx + rx > x0 and fx - rx < x1 and fy + ry > y0 and fy - ry < y1


# ------------------------------------------------------------------ materials
programs = dict(PROGRAMS)

materials["ground"] = {"program": "ground", "inputs": {
    "g1": C(P["ground_g1"]), "g2": C(P["ground_g2"]), "path": C(P["ground_path"]),
    "shade": C(P["ground_shade"]), "near": C(P["ground_near"]),
    "band_sun": C(P["ground_band_sun"]), "band_shade": C(P["ground_band_shade"]),
}}

WATER_EDGES = {"river_e0": 0.0, "river_e1": 0.35, "river_e2": 0.65, "river_e3": 1.0}
for name, e in WATER_EDGES.items():
    materials[name] = {"program": "water", "inputs": {
        "deep": C(P["river_deep"]), "shallow": C(P["river_shallow"]),
        "sky": C(P["river_sky"]), "glint": C(P["river_glint"]), "edge": e}}

toon("bank_mud", P["bank_mud_sun"], P["bank_mud_shade"], 6)
toon("bank_moss", P["bank_moss_sun"], P["bank_moss_shade"], 5)
toon("rock", P["rock_sun"], P["rock_shade"], 7)
toon("moss", P["moss_sun"], P["moss_shade"], 6)
toon("bark", P["bark_sun"], P["bark_shade"], 8)
toon("j_leaf", P["leaf_sun"], P["leaf_shade"], 3)
toon("j_leafHi", P["leafHi_sun"], P["leafHi_shade"], 4)
toon("j_leafDeep", P["leafDeep_sun"], P["leafDeep_shade"], 3)
for n, a in [("j_leaf", 0.012), ("j_leafHi", 0.012), ("j_leafDeep", 0.008)]:
    materials[n]["inputs"]["sway"] = a
    materials[n]["inputs"]["hi"] = 1.0
for n in ("moss", "bank_moss"):
    materials[n]["inputs"]["hi"] = 1.0
for i, k in enumerate(("far1", "far2", "far3")):
    flat("far%d" % (i + 1), P[k])

# ------------------------------------------------------------------ ground
geometry["ground"] = {"std": "grid", "size": [160, 160]}
nodes.append({"name": "ground", "type": "mesh", "geometry": "ground", "materials": ["ground"]})

# ------------------------------------------------------------------ river
Y_WATER = 0.03
S0, S1 = -2.0, 36.0       # river runs from just behind the camera to 36 units upstream


def river_x(s):
    """Centre-line x at distance s upstream (world z = -s). Enters right of centre, bends left far away."""
    return -1.0 + 1.5 * math.exp(-(s - 1.0) / 9.0) + 0.3 * math.sin(s * 0.25)


def river_hw(s):
    return 1.35 - 0.25 * min(max(s, 0.0) / 30.0, 1.0)


def river_frame(s):
    """Centre point and unit normal (pointing to the left bank, -x side) at s."""
    x, z = river_x(s), -s
    x2, z2 = river_x(s + 0.05), -(s + 0.05)
    tx, tz = x2 - x, z2 - z
    L = math.hypot(tx, tz)
    tx, tz = tx / L, tz / L
    nx, nz = tz, -tx          # rotate tangent: points to -x (left bank) when flowing toward -z
    if nx > 0:
        nx, nz = -nx, -nz
    return x, z, nx, nz


SEG = 76
BANDS = [-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0]   # across the river, -1 = left shore
BAND_MAT = {0.875: "river_e3", 0.625: "river_e2", 0.375: "river_e1", 0.125: "river_e0"}
# bank rows: (offset beyond the water edge, height); first row sits just under the water surface
BANK_ROWS = [(-0.15, 0.0), (0.45, 0.2), (1.6, 0.0)]

shore = {"L": [], "R": []}          # (x, z) water-edge points for rocks and walls
prev = None
for i in range(SEG + 1):
    s = S0 + (S1 - S0) * i / SEG
    cx, cz, nx, nz = river_frame(s)
    hw = river_hw(s)
    jitter = {"L": rng_banks.uniform(-0.12, 0.12), "R": rng_banks.uniform(-0.12, 0.12)}
    across = [(cx - nx * hw * b, cz - nz * hw * b) for b in BANDS]   # b=-1 -> left shore (+n side)
    banks = {}
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        ex, ez = cx + sgn * nx * hw, cz + sgn * nz * hw
        shore[side].append((ex, ez, s))
        banks[side] = [(ex + sgn * nx * (o + (jitter[side] if k == 0 else 0)), h,
                        ez + sgn * nz * (o + (jitter[side] if k == 0 else 0)))
                       for k, (o, h) in enumerate(BANK_ROWS)]
    if prev is not None:
        pa, pb = prev
        for j in range(len(BANDS) - 1):
            mid = abs((BANDS[j] + BANDS[j + 1]) / 2)
            mat = BAND_MAT[min(BAND_MAT, key=lambda m: abs(m - mid))]
            poly(mat, [(pa[j][0], Y_WATER, pa[j][1]), (pa[j + 1][0], Y_WATER, pa[j + 1][1]),
                       (across[j + 1][0], Y_WATER, across[j + 1][1]), (across[j][0], Y_WATER, across[j][1])])
        for side in ("L", "R"):
            a, b = pb[side], banks[side]
            for k in range(len(BANK_ROWS) - 1):
                poly("bank_mud" if k == 0 else "bank_moss", [a[k], a[k + 1], b[k + 1], b[k]])
    prev = (across, banks)

# ------------------------------------------------------------------ rocks (rounded, mossy, mostly on the left shore near the camera)
def rock(x, z, r, in_water=False):
    y = (Y_WATER + r * 0.25) if in_water else r * 0.4
    disc("rock", x, y, z, r, r * 0.62, 12)
    disc("moss", x - r * 0.05, y + r * 0.28, z + 0.01, r * 0.8, r * 0.32, 10)


if FEATURES["rocks"]:
    for side, count, s_max, rmax in (("L", 16, 16.0, 0.42), ("R", 7, 20.0, 0.32)):
        pts = [p for p in shore[side] if 1.5 < p[2] < s_max]
        sgn = 1.0 if side == "L" else -1.0
        for _ in range(count):
            ex, ez, s = rng_rocks.choice(pts)
            _, _, nx, nz = river_frame(s)
            out = rng_rocks.uniform(-0.35, 0.6)            # negative = in the water
            r = rng_rocks.uniform(0.14, rmax) * (1.0 if s < 8 else 0.8)
            rock(ex + sgn * nx * out, ez + sgn * nz * out, r, in_water=out < 0)

# ------------------------------------------------------------------ trunks
def trunk(x, z, pts, moss_dabs=0, rng=None):
    """Flat painted trunk at depth z; pts = [(dx, y, half_width), ...] relative to x."""
    limb([(x + dx, y, w) for dx, y, w in pts], z, "bark")
    rng = rng or rng_trees
    for _ in range(moss_dabs):
        k = rng.randrange(len(pts) - 1)
        (dx0, y0, w0), (dx1, y1, w1) = pts[k], pts[k + 1]
        u = rng.random()
        yy = y0 + (y1 - y0) * u
        ww = w0 + (w1 - w0) * u
        disc("moss", x + dx0 + (dx1 - dx0) * u + rng.uniform(-0.6, 0.6) * ww, yy, z + 0.02,
             ww * rng.uniform(0.25, 0.5), ww * rng.uniform(0.12, 0.25), 9)


def root(x0, y0, z0, x1, z1, w):
    """A root sloping from the trunk (height y0) down to the ground at (x1, z1)."""
    poly("bark", [(x0 - w, y0, z0), (x0 + w, y0 - 0.05, z0), (x1 + w * 0.4, 0.0, z1), (x1 - w * 0.4, 0.02, z1)])


if FEATURES["trunks"]:
    # Huge trunk: left third of the frame (frame x about -0.97 .. -0.35 at camera height), 3.4 units ahead.
    hp = at_frame(-0.74, 0.0, 3.4)
    HX, HZ = float(hp[0]), float(hp[2])
    trunk(HX, HZ, [(0.0, 0.0, 0.62), (0.04, 0.8, 0.5), (0.10, 2.2, 0.45), (0.06, 4.5, 0.4), (-0.10, 7.5, 0.33)],
          moss_dabs=22)
    for ex, ez, w in ((1.25, 0.55, 0.16), (0.85, 0.95, 0.14), (-0.55, 0.6, 0.15), (0.45, 1.25, 0.11)):
        root(HX + 0.25 * (1 if ex > 0 else -1), 0.62, HZ + 0.02, HX + ex, HZ + ez, w)
    # Leaning trunk behind it, rising toward the upper middle (the diagonal in the concept art).
    lp = at_frame(-0.55, 0.0, 9.0)
    trunk(float(lp[0]), float(lp[2]), [(0.0, 0.0, 0.34), (0.5, 1.5, 0.27), (1.4, 3.5, 0.2), (2.6, 6.0, 0.14),
                                       (3.6, 8.5, 0.09)], moss_dabs=8)
    # Slim trunk on the right bank, framing the right edge.
    # walk up the right bank until the bank (0.6 beyond the water) reaches frame x = 0.82
    s_slim = 3.0
    while True:
        rx_, rz_, rnx, rnz = river_frame(s_slim)
        sx = rx_ - rnx * (river_hw(s_slim) + 0.6)
        sz = rz_ - rnz * (river_hw(s_slim) + 0.6)
        if frame_xy((sx, 0.0, sz))[0] < 0.82 or s_slim > 12:
            break
        s_slim += 0.1
    trunk(sx, sz, [(0.0, 0.0, 0.26), (0.02, 1.2, 0.2), (-0.05, 4.0, 0.17), (0.05, 8.0, 0.12)], moss_dabs=6)

# ------------------------------------------------------------------ foliage walls along both banks
LEAF_MATS = ("j_leafDeep", "j_leaf", "j_leaf", "j_leafHi")


def leaf_mass(x, y, z, r, n, size, rng, mats=LEAF_MATS):
    clump(x, y, z, r, n, size, rng.choice(mats), rng=rng)


if FEATURES["walls"]:
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        for s in np.arange(4.0 if side == "L" else 6.5, 32.0, 1.15):
            cx, cz, nx, nz = river_frame(float(s))
            hw = river_hw(float(s))
            for layer in range(2):
                out = hw + 1.2 + layer * 1.6 + rng_walls.uniform(0.0, 0.8)
                x, z = cx + sgn * nx * out, cz + sgn * nz * out
                y = rng_walls.uniform(0.7, 1.6) + layer * 0.9 + 0.03 * s
                r = rng_walls.uniform(0.8, 1.4) + 0.02 * s
                if hits_gap((x, y, z), r):
                    continue
                leaf_mass(x, y, z, r, int(70 + 10 * r), 0.16 + 0.012 * s, rng_walls)
            # a mid tree trunk every few steps, set back behind the wall
            if rng_walls.random() < 0.35:
                out = hw + 2.4 + rng_walls.uniform(0.0, 1.5)
                trunk(cx + sgn * nx * out, cz + sgn * nz * out,
                      [(0.0, 0.0, 0.2), (0.1, 3.0, 0.15), (0.0, 7.0, 0.1)], rng=rng_walls)

# ------------------------------------------------------------------ canopy closing the top of the frame
if FEATURES["canopy"]:
    tries = 0
    placed = 0
    while placed < 95 and tries < 3000:
        tries += 1
        depth = rng_canopy.uniform(4.5, 30.0)
        fx = rng_canopy.uniform(-1.25, 1.25)
        fy = rng_canopy.uniform(0.62, 1.15)                       # upper part of the frame
        y = CAM[1] + depth * (math.tan(math.atan(_F[1] / math.hypot(_F[0], _F[2]))) + fy * TAN_V)
        p = at_frame(fx, y, depth)
        r = 0.6 + 0.11 * depth
        if hits_gap(p, r * 0.9):
            continue
        leaf_mass(p[0], p[1], p[2], r, int(90 + 12 * r), 0.18 + 0.03 * depth, rng_canopy)
        placed += 1

# ------------------------------------------------------------------ far jungle masses (river disappears into green mist)
if FEATURES["far"]:
    for k in range(40):
        depth = rng_far.uniform(28.0, 44.0)
        fx = rng_far.uniform(-1.2, 1.0)
        p = at_frame(fx, 0.0, depth)
        s_here = -p[2]
        if abs(p[0] - river_x(s_here)) < river_hw(s_here) * 0.6 and rng_far.random() < 0.6:
            continue                                               # keep the far river mostly open
        h = rng_far.uniform(1.5, 5.5)
        mat = "far1" if depth < 33 else ("far2" if depth < 38 else "far3")
        clump(p[0], h, p[2], rng_far.uniform(1.6, 3.2), 70, 0.9, mat, rng=rng_far)

# ------------------------------------------------------------------ lights and camera
nodes.append({"name": "sun", "type": "light", "shape": "sun", "translation": JUNGLE_STYLE["sun_translation"],
              "target": [0, 0, 0], "energy": JUNGLE_STYLE["sun_energy"], "angle": 0.01})
nodes.append({"name": "sky", "type": "light", "shape": "environment", "energy": JUNGLE_STYLE["sky_energy"],
              "material": {"program": "sky", "inputs": {
                  "top": C(P["sky_top"]), "low": C(P["sky_low"]),
                  "white": C(P["sky_white"]), "shade": C(P["sky_shade"])}}})
nodes.append({"name": "cam", "type": "camera", "translation": CAM.tolist(), "target": TARGET.tolist(),
              "material": {"program": "std/camera", "inputs": {"lens": LENS}}})

# ------------------------------------------------------------------ animation: a very slow push forward
times = [i / FPS for i in range(FPS * DUR + 1)]
tracks = []


def track(node, prop, fn):
    tracks.append({"path": ["nodes", node, prop],
                   "keys": [[round(t, 5), [round(float(v), 5) for v in fn(t)]] for t in times]})


def push(t):
    u = t / DUR
    return 0.45 * u * u * (3 - 2 * u)


track("cam", "translation", lambda t: (CAM + _F * push(t) + np.array([0, 0.015 * math.sin(t * 0.6), 0])).tolist())
track("cam", "target", lambda t: (TARGET + _F * push(t)).tolist())

# ------------------------------------------------------------------ write scene
write_scene(OUT, GEO, programs, materials, buffers, geometry, nodes, tracks, DUR, FPS, [1280, 720])

# kit only turns shadows off for ghibli.py's leaf names, so do it here for the jungle leaves
import json
_scene_path = os.path.join(OUT, "ghibli.json")
with open(_scene_path) as fh:
    _scene = json.load(fh)
for _n in _scene["nodes"]:
    if _n.get("type") == "mesh" and _n.get("materials", [None])[0] in NO_SHADOW:
        _n["visible_shadow"] = False
with open(_scene_path, "w") as fh:
    json.dump(_scene, fh)

# ------------------------------------------------------------------ render / sound
VORK = os.environ.get("VORK_BIN")
STILL = os.environ.get("STILL")
if not VORK:
    print("Scene generated. Rendering skipped: VORK_BIN is not set.", flush=True)
    raise SystemExit(0)
if STILL:
    render_scene(VORK, OUT, profile="std/final", resolution="960x540", at=STILL, out_file="/content/still.png")
    raise SystemExit(0)

silent_mp4 = render_scene(VORK, OUT, profile="std/final")

SR = 44100
N = SR * DUR
mix = np.zeros((N, 2))
rng = np.random.default_rng(7)
t_arr = np.arange(N) / SR
for ch in (0, 1):
    w = smooth(smooth(rng.standard_normal(N), 60), 100)          # river flow
    w /= np.abs(w).max() + 1e-9
    mix[:, ch] += w * 0.05 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.15 * t_arr + ch))
    w2 = smooth(smooth(rng.standard_normal(N), 80), 150)         # breeze in the canopy
    w2 /= np.abs(w2).max() + 1e-9
    mix[:, ch] += w2 * 0.03 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.08 * t_arr + ch))
for at, pan in [(1.2, -0.5), (3.8, 0.6), (5.5, -0.3), (7.1, 0.4), (8.9, -0.6)]:   # birds
    for k in range(int(rng.integers(1, 4))):
        u = np.arange(int(0.12 * SR)) / SR
        f = rng.uniform(1800, 2800) + 4000 * u * rng.choice([-1, 1])
        chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u / 0.12) ** 2
        add_sound(mix, chirp, at + k * 0.18, pan, 0.07, SR)
for at in [0.8, 2.3, 4.1, 6.7, 9.2]:                             # water drops
    u = np.arange(int(0.08 * SR)) / SR
    drop = np.sin(2 * np.pi * 800 * u) * np.exp(-u / 0.02) * np.sin(np.pi * u / 0.08) ** 2
    add_sound(mix, drop, at, rng.uniform(-0.4, 0.4), 0.05, SR)
fade = np.minimum(1, t_arr / 0.5) * np.minimum(1, (DUR - t_arr) / 1.0)
mix *= fade[:, None]
write_wav(mix, os.path.join(OUT, "sound.wav"), SR)
merge_audio_video(silent_mp4, os.path.join(OUT, "sound.wav"), os.path.join(OUT, "jungle.mp4"))
