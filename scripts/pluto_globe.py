"""Procedural 3D Pluto globe + starfield + Charon + New Horizons silhouette (numpy, renders at output size).

    globe(W, H, cx, cy, R, rot, light=(lx, ly, lz), t=0) -> float RGB image (linear-ish, 0..~2), alpha mask
    stars(W, H, seed, t) -> float RGB
    charon_layer(W, H, cx, cy, R, light) -> (rgb, alpha)
    probe(im_pil, x, y, s, ang)  draws a New Horizons silhouette (lit body, dish, RTG)
Surface features (approximate, artistic): bright heart 'Tombaugh Regio' (smooth left lobe 'Sputnik Planitia' with
cells), dark red equatorial 'Cthulhu' belt west of it, beige mottled terrain, darker north polar cap tint.
"""
import numpy as np, math, cv2
from PIL import Image, ImageDraw

TN = 2048
def _fbm(seed, n=TN, oct=7, g_=0.5):
    r = np.random.default_rng(seed); out = np.zeros((n // 2, n), np.float32); a = 1.0
    for o in range(oct):
        s = 3 * 2 ** o; g = r.random((max(2, s // 2), s)).astype(np.float32)
        g = np.concatenate([g, g[:, :1]], 1)
        up = cv2.resize(g, (n + n // s + 1, n // 2), interpolation=cv2.INTER_CUBIC)[:, :n]
        out += a * up; a *= g_
    return (out - out.min()) / (out.max() - out.min())

def _texture():
    H2, W2 = TN // 2, TN
    lat = (0.5 - (np.arange(H2) + 0.5) / H2)[:, None] * math.pi          # +pi/2 .. -pi/2
    lon = ((np.arange(W2) + 0.5) / W2 * 2 * math.pi - math.pi)[None, :]  # -pi .. pi
    f1, f2, f3 = _fbm(1), _fbm(2), _fbm(3)
    col = np.zeros((H2, W2, 3), np.float32)
    base = np.array([0.80, 0.66, 0.52], np.float32)
    f4 = _fbm(4, oct=10, g_=0.68)
    col[:] = base * (0.62 + 0.75 * (f1[..., None] - 0.5) + 0.35 * (f4[..., None] - 0.5))
    # warm/orange tholin mottling
    warm = np.clip((f2 - 0.5) * 2.2, 0, 1)[..., None]
    col = col * (1 - warm * 0.6) + np.array([0.66, 0.36, 0.18]) * warm * 0.6
    # north polar region: greyer, slightly darker
    pol = np.clip((lat - 0.75) / 0.5, 0, 1)
    col = col * (1 - 0.35 * pol[..., None]) + np.array([0.55, 0.52, 0.5]) * 0.35 * pol[..., None]
    # Cthulhu: dark red belt on the western side of the heart (lon -160..-40 deg), lat -25..+12 with ragged edges
    dlon = lon + math.radians(72); w = math.radians(55)
    belt = np.exp(-(dlon / w) ** 2 - ((lat + math.radians(6)) / math.radians(24)) ** 2)
    belt = np.clip((belt - 0.35 + (f3 - 0.5) * 0.9 + (f4 - 0.5) * 0.6) * 5, 0, 1)
    col = col * (1 - belt[..., None] * 0.92) + np.array([0.17, 0.07, 0.045]) * belt[..., None] * 0.92
    # smaller dark spots along the equator ('brass knuckles')
    for c0, wd in ((48, 10), (70, 7), (92, 6)):
        sp = np.exp(-(((lon - math.radians(c0)) / math.radians(wd)) ** 2 + ((lat + math.radians(4)) / math.radians(9)) ** 2) * 1.6)
        sp = np.clip(sp * 1.5 + (f4 - 0.5) * 1.2 - 0.35, 0, 1)
        col = col * (1 - sp[..., None] * 0.7) + np.array([0.22, 0.11, 0.07]) * sp[..., None] * 0.7
    # the heart (Tombaugh Regio) centred lon 0, lat +18
    x = (lon - 0.0) * np.cos(lat) / math.radians(33)
    y = (lat - math.radians(16)) / math.radians(31)
    x = x + (f4 - 0.5) * 0.3 + (f3 - 0.5) * 0.3; y = y + (f2 - 0.5) * 0.25
    hv = (x ** 2 + y ** 2 - 1) ** 3 - x ** 2 * y ** 3
    heart = np.clip(-hv * 14, 0, 1)
    heart = cv2.GaussianBlur(heart.astype(np.float32), (0, 0), 1.5)
    heart = cv2.GaussianBlur(np.clip((heart - 0.5 + (f4 - 0.5) * 0.7) * 1.8 + 0.5, 0, 1).astype(np.float32), (0, 0), 3)
    col = col * (1 - heart[..., None]) + np.array([0.95, 0.88, 0.78]) * (0.86 + 0.24 * f4[..., None]) * heart[..., None]
    # Sputnik Planitia (left lobe): smooth, faint cell pattern
    left = heart * np.clip((-x + 0.05) * 3, 0, 1)
    from scipy.spatial import cKDTree
    r = np.random.default_rng(9); pts = r.random((900, 2)) * [W2, H2]
    yy, xx = np.mgrid[0:H2, 0:W2]; d, _ = cKDTree(pts).query(np.stack([xx.ravel(), yy.ravel()], 1), k=2)
    cell = np.clip((d[:, 1] - d[:, 0]).reshape(H2, W2) / 3.0, 0, 1)
    col = col * (1 - (left * (1 - cell) * 0.18)[..., None])
    # fine craters / grain
    hg = _fbm(5, oct=10, g_=0.62)
    rc = np.random.default_rng(13)
    for _ in range(140):
        cx_, cy_ = rc.random() * W2, H2 * (0.1 + 0.8 * rc.random()); rr_ = (rc.random() ** 3) * 28 + 3
        dx_ = np.minimum(np.abs(xx - cx_), W2 - np.abs(xx - cx_)) * np.cos(lat); dy_ = yy - cy_
        dd = np.sqrt(dx_ ** 2 + dy_ ** 2) / rr_
        m = dd < 1.6
        if not m.any(): continue
        prof = np.where(dd < 1, -0.35 * (1 - dd ** 2), 0.25 * np.exp(-((dd - 1.05) / 0.18) ** 2))
        hg = hg + prof * (1 - heart * 0.9) * 0.4
    col *= (0.82 + 0.36 * hg)[..., None]
    global BUMP
    BUMP = (cv2.GaussianBlur(hg.astype(np.float32), (0, 0), 0.8) * (1 - cv2.GaussianBlur(heart.astype(np.float32), (0, 0), 10) * 0.8)).astype(np.float32)
    return np.clip(col, 0, 1).astype(np.float32)

BUMP = None
import os as _os
_C = _os.environ.get("PLUTO_TEX_CACHE", "/home/claude/pluto_tex.npy")
if _os.path.exists(_C) and _os.path.exists(_C.replace("tex", "bump")):
    TEX = np.load(_C); BUMP = np.load(_C.replace("tex", "bump"))
else:
    TEX = _texture()

def globe(W, H, cx, cy, R, rot, light=(-0.55, 0.35, 0.76), tilt=0.12, haze=1.0):
    """orthographic sphere. rot = longitude facing the viewer (radians). Returns rgb float, alpha."""
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xs - cx) / R; ny = -(ys - cy) / R
    r2 = nx * nx + ny * ny; inside = r2 < 1
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    # tilt about x axis
    ct, st = math.cos(tilt), math.sin(tilt)
    y2 = ny * ct + nz * st; z2 = -ny * st + nz * ct
    lat = np.arcsin(np.clip(y2, -1, 1)); lon = np.arctan2(nx, z2) + rot
    u = ((lon / (2 * math.pi) + 0.5) % 1.0) * TEX.shape[1]; v = (0.5 - lat / math.pi) * TEX.shape[0]
    tex = cv2.remap(TEX, u.astype(np.float32), np.clip(v, 0, TEX.shape[0] - 1).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    lx, ly, lz = light; ln = math.sqrt(lx * lx + ly * ly + lz * lz); lx, ly, lz = lx / ln, ly / ln, lz / ln
    hb = cv2.remap(BUMP, u.astype(np.float32), np.clip(v, 0, TEX.shape[0] - 1).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    gx = np.zeros_like(hb); gy = np.zeros_like(hb)
    gx[:, 1:-1] = hb[:, 2:] - hb[:, :-2]; gy[1:-1] = hb[:-2] - hb[2:]
    k = 5000.0 / R
    bx = nx - gx * k; by = ny - gy * k; bz = nz
    bn = np.sqrt(bx * bx + by * by + bz * bz) + 1e-6
    ndl = (bx * lx + by * ly + bz * lz) / bn * 0.6 + (nx * lx + ny * ly + nz * lz) * 0.4
    diff = np.clip(ndl, 0, 1) ** 0.85
    term = np.clip((ndl + 0.06) / 0.12, 0, 1)        # soft terminator
    shade = diff * term * 1.35 + 0.01
    rgb = tex * shade[..., None]
    # limb darkening / atmosphere rim inside
    rim = (1 - nz) ** 3
    rgb += np.stack([0.10, 0.22, 0.50]) * (rim * np.clip(ndl + 0.3, 0, 1) * 0.8 * haze)[..., None]
    rgb *= inside[..., None]
    # thin blue haze halo outside the limb (stronger on the lit side and backlit edge)
    rr = np.sqrt(r2); ring = np.exp(-np.clip(rr - 1, 0, None) / 0.012) * (rr >= 1)
    side = np.clip((nx * lx + ny * ly) / (np.maximum(rr, 1e-3)) * 0.8 + 0.45, 0, 1)
    rgb += np.stack([0.18, 0.42, 1.0]) * (ring * side * 0.9 * haze)[..., None]
    # anti-aliased edge alpha
    alpha = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
    return rgb, alpha

def stars(W, H, seed=3, t=0.0, n=900, drift=(0, 0)):
    r = np.random.default_rng(seed); img = np.zeros((H, W, 3), np.float32)
    xs = (r.random(n) * W + drift[0] * t) % W; ys = (r.random(n) * H + drift[1] * t) % H
    b = r.random(n) ** 6 * 1.6 + 0.04
    tw = 1 + 0.25 * np.sin(t * (2 + r.random(n) * 4) + r.random(n) * 6)
    cols = np.stack([0.85 + 0.15 * r.random(n), 0.9 + 0.1 * r.random(n), np.ones(n)], 1)
    for x, y, bb, c, k in zip(xs, ys, b, cols, tw):
        img[int(y), int(x)] += c * bb * k
    img = cv2.GaussianBlur(img, (0, 0), 0.9) * 3 + cv2.GaussianBlur(img, (0, 0), 3.0) * 0.6
    return img

def charon_layer(W, H, cx, cy, R, light=(-0.7, 0.3, 0.6)):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xs - cx) / R; ny = -(ys - cy) / R; r2 = nx * nx + ny * ny; nz = np.sqrt(np.clip(1 - r2, 0, 1))
    lx, ly, lz = light; ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    ndl = np.clip((nx * lx + ny * ly + nz * lz) / ln, 0, 1)
    u = ((np.arctan2(nx, nz) / (2 * math.pi) + 0.5) * TEX.shape[1] * 3) % TEX.shape[1]
    v = (0.5 - np.arcsin(np.clip(ny, -1, 1)) / math.pi) * TEX.shape[0]
    n = cv2.remap(_CH, u.astype(np.float32), np.clip(v, 0, _CH.shape[0] - 1).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    col = np.stack([0.55, 0.53, 0.52]) * (0.75 + 0.5 * (n[..., None] - 0.5))
    pole = np.clip((ny - 0.65) / 0.3, 0, 1)[..., None]               # reddish Mordor Macula
    col = col * (1 - pole * 0.6) + np.array([0.35, 0.16, 0.1]) * pole * 0.6
    rgb = col * (ndl ** 0.9 * 1.5 + 0.01)[..., None]
    alpha = np.clip((1 - np.sqrt(r2)) * R * 0.8 + 0.5, 0, 1)
    return rgb * (r2 < 1)[..., None], alpha
_CH = _fbm(11)

def probe(im, x, y, s, ang=0.0):
    """New Horizons-like silhouette lit from the left: triangular body, big dish, RTG boom."""
    d = ImageDraw.Draw(im, "RGBA")
    ca, sa = math.cos(ang), math.sin(ang)
    def P(px, py): return (x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s)
    body = [P(-0.9, 0.2), P(0.9, 0.2), P(0.55, 1.15), P(-0.55, 1.15)]
    d.polygon(body, fill=(150, 120, 60, 255)); d.polygon([P(-0.9, 0.2), P(0, 0.2), P(-0.1, 1.15), P(-0.55, 1.15)], fill=(205, 170, 90, 255))
    d.line(body + [body[0]], fill=(240, 215, 140, 255), width=max(1, int(s * 0.05)))
    def E(ex, ey, rx, ry, **kw):
        pts = [P(ex + rx * math.cos(q), ey + ry * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 40)]
        d.polygon(pts, **kw)
    E(0, -0.1, 1.15, 0.45, fill=(215, 215, 210, 255), outline=(250, 250, 245, 255))
    E(0, -0.1, 0.75, 0.25, fill=(170, 170, 168, 255))
    d.line([P(0, -0.1), P(0, -0.9)], fill=(230, 230, 225, 255), width=max(1, int(s * 0.06)))
    d.line([P(0.7, 0.9), P(1.9, 1.5)], fill=(60, 60, 60, 255), width=max(2, int(s * 0.12)))
    E(1.95, 1.52, 0.2, 0.17, fill=(70, 70, 70, 255))
    return im
