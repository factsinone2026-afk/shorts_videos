"""Procedural 3D space station (generic ISS-like truss station, no logos) — flat-shaded polygon renderer.
    draw_station(img, cx, cy, scale, rot, light, persp=0.06)  composites into float img (H,W,3) in place.
rot = 3x3 rotation (model -> camera; camera looks down -z, +y up). scale = pixels per model unit (station ~11 units wide).
"""
import math, numpy as np, cv2
from PIL import Image, ImageDraw

def rot(yaw=0.0, pitch=0.0, roll=0.0):
    cy, sy = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch); cr, sr = math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry

def _box(c, s, col, kind="hull"):
    c = np.array(c, float); s = np.array(s, float) / 2
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * s + c
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return [(v[list(f)], col, kind) for f in faces]

def _cyl(c, r, length, axis, col, n=14):
    c = np.array(c, float); out = []
    a = np.linspace(0, 2 * math.pi, n + 1)
    def P(ang, h):
        u, w = r * math.cos(ang), r * math.sin(ang)
        p = {0: (h, u, w), 1: (u, h, w), 2: (u, w, h)}[axis]; return c + np.array(p)
    for i in range(n):
        out.append((np.array([P(a[i], -length / 2), P(a[i + 1], -length / 2), P(a[i + 1], length / 2), P(a[i], length / 2)]), col, "hull"))
    for h in (-length / 2, length / 2):
        out.append((np.array([P(a[i], h) for i in range(n)]), tuple(x * 0.85 for x in col), "hull"))
    return out

def _panel(x, y0, y1, width, col):
    """solar wing: grid of cells in the x-y plane (thin)"""
    out = []; nx, ny = 2, 8
    xs = np.linspace(x - width / 2, x + width / 2, nx + 1); ys = np.linspace(y0, y1, ny + 1)
    for i in range(nx):
        for j in range(ny):
            g = 0.03
            q = np.array([[xs[i] + g, ys[j] + g, 0], [xs[i + 1] - g, ys[j] + g, 0], [xs[i + 1] - g, ys[j + 1] - g, 0], [xs[i] + g, ys[j + 1] - g, 0]])
            k = 0.92 + 0.08 * ((i + j) % 2)
            out.append((q, tuple(c * k for c in col), "panel"))
    return out

def _model():
    F = []
    WHITE, GREY, GOLD, RAD = (0.80, 0.80, 0.78), (0.55, 0.56, 0.58), (0.62, 0.42, 0.20), (0.88, 0.88, 0.86)
    F += _box((0, 0.35, 0), (11.0, 0.28, 0.28), GREY)                       # main truss
    for x in (-3.0, 3.0): F += _box((x, 0.35, 0), (0.35, 0.36, 0.36), WHITE)  # joints
    for x in (-4.9, -3.7, 3.7, 4.9):                                         # 4 pairs of solar wings
        F += _panel(x, 0.55, 3.9, 0.95, GOLD); F += _panel(x, -3.2, 0.15, 0.95, GOLD)
        F += _box((x, 0.35, 0), (0.12, 7.2, 0.08), GREY)
    for x in (-1.9, 1.9): F += _box((x, 0.35, 1.3), (0.9, 0.05, 2.2), RAD)    # radiators
    F += _cyl((0, -0.15, 0), 0.38, 6.0, 2, WHITE)                           # pressurised modules (along z)
    F += _cyl((0, -0.15, 0), 0.34, 2.6, 0, WHITE)                           # node / side modules
    F += _cyl((0, -0.15, -3.6), 0.30, 1.4, 2, (0.75, 0.74, 0.70))
    F += [(np.array([[-1.6, -0.15, -3.8], [1.6, -0.15, -3.8], [1.6, -0.15, -3.4], [-1.6, -0.15, -3.4]]), GOLD, "panel")]
    return F

MODEL = _model()

def draw_station(img, cx, cy, scale, R, light, persp=0.06, ss=2, glow=0.0):
    H, W = img.shape[:2]; L = np.array(light, float); L /= np.linalg.norm(L)
    polys = []
    for verts, col, kind in MODEL:
        p = verts @ R.T
        n = np.cross(p[1] - p[0], p[2] - p[0]); nn = np.linalg.norm(n)
        if nn < 1e-9: continue
        n /= nn
        if kind == "panel":
            dif = abs(n @ L) * 0.95; spec = abs(n @ (L + np.array([0, 0, 1.0])) / np.linalg.norm(L + [0, 0, 1])) ** 30 * 0.6
        else:
            if n[2] < 0: n = -n                                            # face toward camera (painter sort hides backs)
            dif = max(0.0, n @ L); spec = max(0.0, n @ (L + np.array([0, 0, 1.0])) / np.linalg.norm(L + [0, 0, 1])) ** 20 * 0.5
        c = np.array(col) * (0.06 + dif * 1.25) + spec
        z = 1.0 / (1.0 - persp * p[:, 2] / 6.0)
        xy = np.stack([cx + p[:, 0] * scale * z, cy - p[:, 1] * scale * z], 1)
        polys.append((p[:, 2].mean(), xy, c))
    polys.sort(key=lambda q: q[0])
    allxy = np.concatenate([q[1] for q in polys])
    x0, y0 = np.floor(allxy.min(0)).astype(int) - 4; x1, y1 = np.ceil(allxy.max(0)).astype(int) + 4
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
    if x0 >= x1 or y0 >= y1: return
    cw, ch = (x1 - x0) * ss, (y1 - y0) * ss
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for _, xy, c in polys:
        col = tuple(int(np.clip(v / 2.0, 0, 1) * 255) for v in c)          # store /2 to keep headroom for highlights
        d.polygon([((x - x0) * ss, (y - y0) * ss) for x, y in xy], fill=col + (255,))
    a = np.asarray(layer.resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype(np.float32) / 255
    rgb = a[..., :3] * 2.0; al = a[..., 3:4]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - al) + rgb * al
    if glow > 0: img[y0:y1, x0:x1] += cv2.GaussianBlur(rgb * al, (0, 0), 6) * glow
