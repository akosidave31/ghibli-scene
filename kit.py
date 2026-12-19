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

# ------------------------------------------------------------------ output pipeline helpers
import json, os, subprocess, wave


def _look_maps(h, w, vig=0.22):
    import numpy as np
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = (np.sqrt((xx / w) ** 2 + (yy / h) ** 2) / np.float32(np.sqrt(2)))[..., None]
    warm, cool = np.array([0.92, 1.0, 1.08], np.float32), np.array([1.06, 1.0, 0.94], np.float32)   # BGR
    v = 1 - vig * np.clip(((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) / 0.5, 0, 1) ** 1.5
    return ((warm * (1 - d) + cool * d) * v[..., None]).astype(np.float32)


def look_pass(img, maps):
    """Ghibli light and colour: highlight glow, light wash + vignette, teal shadows / cream highlights, soft edges."""
    import cv2
    import numpy as np
    im = img.astype(np.float32) / 255.0
    hi = np.clip((im - 0.6) / 0.4, 0, 1)
    im = 1 - (1 - im) * (1 - 0.35 * cv2.GaussianBlur(hi, (0, 0), 14))
    im = np.clip(im * maps, 0, 1)
    lum = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)[..., None]
    sh, hl = np.array([0.42, 0.36, 0.22], np.float32), np.array([0.82, 0.95, 1.0], np.float32)
    im = im + (sh - im) * 0.14 * (1 - lum) ** 2
    im = np.clip(im + (hl - im) * 0.14 * lum ** 2, 0, 1)
    im = cv2.addWeighted(im, 0.6, cv2.GaussianBlur(im, (0, 0), 1.2), 0.4, 0)
    return (np.clip(im, 0, 1) * 255).astype(np.uint8)


def bleed_pass(img):
    """Colour bleed: edge-preserving smoothing that melts neighbouring colours into soft gradients."""
    import cv2
    return cv2.edgePreservingFilter(img, flags=1, sigma_s=30, sigma_r=0.25)


def paint_image(src, dst, size=4, look=False, bleed=False):
    """Oil paint, optional colour bleed, optional look pass on one image (OpenCV, Colab only)."""
    import cv2
    img = cv2.xphoto.oilPainting(cv2.imread(src), size, 1)
    if bleed:
        img = bleed_pass(img)
    if look:
        img = look_pass(img, _look_maps(*img.shape[:2]))
    cv2.imwrite(dst, img)


def paint_video(src, dst, size=4, look=False, bleed=False):
    """Soft oil-paint pass on every frame of a video, re-encoded with ffmpeg (Colab only)."""
    import cv2
    cap = cv2.VideoCapture(src)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    maps = _look_maps(h, w) if look else None
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", dst], stdin=subprocess.PIPE)
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        out = cv2.xphoto.oilPainting(frame, size, 1)
        if bleed:
            out = bleed_pass(out)
        if look:
            out = look_pass(out, maps)
        ff.stdin.write(out.tobytes())
        i += 1
        if i % 24 == 0:
            print(f"paint {i}/{total}", flush=True)
    cap.release()
    ff.stdin.close()
    ff.wait()
    print("PAINT DONE", flush=True)


def write_scene(OUT, GEO, programs, materials, buffers, geometry, nodes, tracks, DUR, FPS, render_resolution):
    """Write the scene JSON and geometry buffers to disk."""
    # Write geometry buffers
    import numpy as np
    for mat, (P, N) in M.items():
        for key, arr, typ in [("p", np.array(P, np.float32), "vec3"),
                              ("n", np.array(N, np.float32), "vec3"),
                              ("i", np.arange(len(P), dtype=np.uint32), "u32")]:
            arr.tofile(os.path.join(GEO, f"{mat}_{key}.bin"))
            buffers[f"{mat}_{key}"] = {"file": f"geo/{mat}_{key}.bin", "type": typ, "count": len(arr)}
        geometry["m_"+mat] = {"attributes": {"POSITION": f"{mat}_p", "NORMAL": f"{mat}_n"}, "indices": f"{mat}_i"}
        node = {"name": "m_"+mat, "type": "mesh", "geometry": "m_"+mat, "materials": [mat]}
        if mat in ("leaf", "leafHi", "fg", "bush", "grassA", "grassB", "far", "mid"):
            node["visible_shadow"] = False
        nodes.append(node)

    json.dump({"version": 2, "programs": programs, "materials": materials, "buffers": buffers,
               "geometry": geometry, "nodes": nodes, "animation": [{"name": "wind", "tracks": tracks}],
               "render": {"resolution": render_resolution, "duration": DUR, "fps": FPS},
               "composition": {"space": "3d", "view": {"program": "std/standard"}}},
              open(os.path.join(OUT, "ghibli.json"), "w"))
    print("scene written", flush=True)


def render_scene(VORK, OUT, profile="std/final", resolution=None, at=None, out_file=None, paint=0, look=False, bleed=False):
    """Run vork render. Returns the output video path."""
    scene_json = os.path.join(OUT, "ghibli.json")
    if at:  # STILL quick-render branch
        out = out_file or "/content/still.png"
        subprocess.run([VORK, "render", scene_json, "--profile", profile, "--at", at,
                        "--set", f"resolution={resolution}", "--out", out], check=True)
        if paint:
            paint_image(out, out, paint, look, bleed)
        print("STILL DONE", flush=True)
        raise SystemExit(0)

    # Full render
    out = out_file or os.path.join(OUT, "ghibli_silent.mp4")
    if paint:
        raw = os.path.join(OUT, "ghibli_raw.mp4")
        subprocess.run([VORK, "render", scene_json, "--profile", profile, "--out", raw], check=True)
        paint_video(raw, out, paint, look, bleed)
    else:
        subprocess.run([VORK, "render", scene_json, "--profile", profile, "--out", out], check=True)
    return out


# Reusable sound helpers
def tone(midi, length, decay, harmonics=((1, 1.0), (2, 0.25), (3, 0.08)), SR=44100):
    """Generate a tone with harmonics and envelope."""
    import numpy as np
    t = np.arange(int(length*SR))/SR
    f = 440*2**((midi-69)/12)
    s = sum(a*np.sin(2*np.pi*f*h*t) for h, a in harmonics)
    env = np.minimum(1, t/0.012)*np.exp(-t/decay)*np.minimum(1, (length-t)/0.08)
    return s*env


def smooth(x, n):
    """Smooth signal with moving average."""
    import numpy as np
    return np.convolve(x, np.ones(n)/n, mode="same")


def add_sound(mix, sig, at, pan=0.0, gain=1.0, SR=44100):
    """Add a signal to the mix at time 'at' with panning and gain."""
    i = int(at*SR)
    sig = sig[:max(0, mix.shape[0]-i)]
    mix[i:i+len(sig), 0] += sig*gain*(1-pan)*0.5
    mix[i:i+len(sig), 1] += sig*gain*(1+pan)*0.5


def write_wav(mix, filepath, SR=44100):
    """Write the mix to a WAV file."""
    import numpy as np
    mix *= 0.8/np.abs(mix).max()
    with wave.open(filepath, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((mix*32767).astype(np.int16).tobytes())


def merge_audio_video(video_path, audio_path, output_path, bitrate="192k"):
    """Merge video and audio with ffmpeg."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-i", audio_path,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", bitrate, "-shortest", output_path], check=True)
    print(f"DONE: {output_path}")