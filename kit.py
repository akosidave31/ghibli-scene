"""Shared scene-building helpers for ghibli: material factories, shape primitives, and containers."""
import math
import random

import numpy as np


# ------------------------------------------------------------------ containers
# These are populated by the helper functions below and imported by ghibli.py
materials: dict = {}
buffers: dict = {}
geometry: dict = {}
nodes: list = []
M: dict = {}  # accumulates raw triangle data per material: {mat: (positions, normals)}


# ------------------------------------------------------------------ material helpers
def toon(n: str, sun: str, shade: str, grain: float = 5.0):
    materials[n] = {"program": "toon", "inputs": {"sun": C(sun), "shade": C(shade), "grain": grain}}


def flat(n: str, col: str, mist: str = "ffffff", h: float = 0.0):
    materials[n] = {"program": "flat", "inputs": {"col": C(col), "mist": C(mist), "mist_h": h}}


def clone(n: str, src: str, **extra):
    materials[n] = {"program": materials[src]["program"], "inputs": dict(materials[src]["inputs"], **extra)}


# ------------------------------------------------------------------ shape helpers
def tri(m: str, a, b, c, n=None):
    """Add a triangle to material m's mesh data (positions + normals)."""
    a, b, c = np.array(a, float), np.array(b, float), np.array(c, float)
    f = np.cross(b - a, c - a)
    if np.dot(f, CAM - a) < 0:
        b, c, f = c, b, -f
    n = f / (np.linalg.norm(f) + 1e-12) if n is None else np.array(n, float)
    P, N = M.setdefault(m, ([], []))
    P.extend([a, b, c])
    N.extend([n, n, n])


def poly(m: str, pts, n=None):
    """Fan-triangulate a convex polygon."""
    for i in range(1, len(pts) - 1):
        tri(m, pts[0], pts[i], pts[i + 1], n)


def disc(m: str, x: float, y: float, z: float, rx: float, ry: float, k: int = 14):
    """Disc in XY plane at z, radius rx/ry, k segments."""
    poly(m, [(x + rx * math.cos(t * math.tau / k), y + ry * math.sin(t * math.tau / k), z) for t in range(k)])


def rect(m: str, x0: float, y0: float, x1: float, y1: float, z: float, n=None):
    """Axis-aligned rectangle in XY plane at z."""
    poly(m, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], n)


def box(name: str, mat: str, size: list, pos: list, tilt: float = 0.0):
    """Create a box mesh geometry + node."""
    geometry[name] = {"std": "box", "size": size}
    nodes.append({
        "name": name,
        "type": "mesh",
        "geometry": name,
        "materials": [mat],
        "translation": pos,
        "rotation": [0, 0, math.sin(tilt / 2), math.cos(tilt / 2)]})


def limb(pts: list, z: float, mat: str = "wood"):
    """Extrude a tapering limb in XY at depth z."""
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        poly(mat, [(x0 - w0, y0, z), (x0 + w0, y0, z), (x1 + w1, y1, z), (x1 - w1, y1, z)])


def clump(cx: float, cy: float, cz: float, r: float, n: int, size: float, mat: str = "leaf", rng=None):
    """Scatter n leaf-like quads around (cx,cy,cz) within radius r."""
    rng = rng or random
    done = 0
    while done < n:
        d = np.array([rng.gauss(0, 1) for _ in range(3)])
        d /= np.linalg.norm(d)
        if d[2] < -0.25:
            continue
        p = np.array([cx, cy, cz]) + d * r * rng.uniform(0.82, 1.1)
        a = rng.uniform(0, math.tau)
        s = size * rng.uniform(0.7, 1.3)
        u = np.array([math.cos(a), math.sin(a), 0]) * s
        v = np.array([-math.sin(a), math.cos(a), 0]) * s * 0.55
        poly(mat, [p - u, p - u * 0.4 - v * 1.2, p + u * 0.5 - v, p + u, p + u * 0.5 + v, p - u * 0.4 + v * 1.2], d)
        done += 1


# ------------------------------------------------------------------ style imports (lazy, so kit can be imported before style defines C/PALETTE)
from style import C, PALETTE, STYLE, PROGRAMS  # noqa: E402

# Camera for front-face culling in tri() - must be set before calling tri/poly/disc/rect
CAM = np.array([0, 3.0, 15.0])