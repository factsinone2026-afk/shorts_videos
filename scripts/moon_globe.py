"""Procedural 3D Moon + Earth globes with arbitrary camera/orientation (numpy, rendered at output size, bbox only).

    tex: MOON (grey highlands + near-side maria + far-side highlands, craters with bump), EARTH (oceans, land, clouds)
    sphere(img, alpha, cx, cy, R, body, view, light, kind)  composites one sphere into float img (in place)
       body  = 3x3 rows (east, north, front) of the body frame in world coords; front = lon 0 (Moon: near side centre)
       view  = 3x3 rows (screen-right, screen-up, toward-camera) in world coords
       light = world direction toward the Sun
    stars(W, H, seed, t, drift) -> float RGB;  sun_glow(W, H, x, y, r) -> float RGB
Maria positions are approximate (Imbrium, Serenitatis, Tranquillitatis, Crisium, Fecunditatis, Nubium, Procellarum,
Humorum, Nectaris; far side: Moscoviense, Tsiolkovsky, darker South Pole-Aitken basin). Artistic, not a survey map.
"""
import numpy as np, math, cv2, os

TW, TH = 2048, 1024
LAT = (0.5 - (np.arange(TH) + 0.5) / TH)[:, None] * math.pi
LON = ((np.arange(TW) + 0.5) / TW * 2 * math.pi - math.pi)[None, :]

def fbm(seed, oct=8, g_=0.55, start=0):
    r = np.random.default_rng(seed); out = np.zeros((TH, TW), np.float32); a = 1.0
    for o in range(oct):
        s = 4 * 2 ** (o + start); g = r.random((max(2, s // 2), s)).astype(np.float32)
        up = cv2.resize(np.concatenate([g, g, g], 1), (3 * TW, TH), interpolation=cv2.INTER_CUBIC)[:, TW:2 * TW]
        out += a * up; a *= g_
    return (out - out.min()) / (out.max() - out.min())

def blob(lat0, lon0, rlat, rlon, warp=None):
    dl = (LON - math.radians(lon0) + math.pi) % (2 * math.pi) - math.pi
    x = dl * np.cos(LAT) / math.radians(rlon); y = (LAT - math.radians(lat0)) / math.radians(rlat)
    d = np.sqrt(x * x + y * y)
    if warp is not None: d = d + (warp - 0.5) * 0.9
    return np.clip(1.0 - d, 0, 1)

def _moon():
    f1, f2, f3 = fbm(21), fbm(22, oct=10, g_=0.62), fbm(23)
    alb = 0.60 + 0.30 * (f1 - 0.5) + 0.28 * (f2 - 0.5)
    maria = np.zeros((TH, TW), np.float32)
    for la, lo, rl, ro in ((33, -16, 17, 19), (28, 17, 10, 11), (8, 31, 11, 13), (17, 59, 7, 8), (-8, 51, 9, 8),
                           (-21, -17, 9, 12), (15, -57, 28, 18), (-24, -39, 6, 6), (-15, 35, 5, 5), (-1, -10, 6, 10),
                           (40, 5, 6, 16), (27, 147, 4, 4), (-20, 129, 2.5, 2.5)):
        maria = np.maximum(maria, blob(la, lo, rl * 1.9, ro * 1.9))
    f5 = fbm(25, oct=9, g_=0.6); fh = fbm(26, oct=6, g_=0.65, start=3)
    maria = np.clip((maria * 1.8 - 0.6 + (f5 - 0.5) * 0.6 + (fh - 0.5) * 0.9) * 3.5, 0, 1)
    maria = cv2.GaussianBlur(maria, (0, 0), 1.5)
    spa = blob(-53, 169, 38, 45, f1) * 0.25
    alb = alb * (1 - maria * (0.62 + 0.25 * (f5 - 0.5))) * (1 - spa)
    bump = f2 * 0.5
    rc = np.random.default_rng(7); pad = 120
    big = np.zeros((TH, TW + 2 * pad), np.float32); albp = np.ones((TH, TW + 2 * pad), np.float32)
    for i in range(2600):
        rr = (rc.random() ** 6) * 40 + 1.5
        cy = int(TH * (0.06 + 0.88 * rc.random())); cx = int(rc.random() * TW) + pad
        sx = rr / max(0.25, math.cos(LAT[cy, 0]))
        y0, y1 = max(0, int(cy - 1.8 * rr)), min(TH, int(cy + 1.8 * rr) + 1)
        x0, x1 = max(0, int(cx - 1.8 * sx)), min(TW + 2 * pad, int(cx + 1.8 * sx) + 1)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dd = np.sqrt(((xx - cx) / sx) ** 2 + ((yy - cy) / rr) ** 2)
        prof = np.where(dd < 1, -0.45 * np.clip(1 - dd ** 2, 0, 1) ** 1.2, 0.0) + 0.22 * np.exp(-((dd - 0.98) / 0.22) ** 2) * (1 - 0.6 * (dd < 1))
        mm = maria[cy, (cx - pad) % TW]
        big[y0:y1, x0:x1] += prof * min(1.0, rr / 14) * (1 - 0.85 * mm)
        if rr < 3 and rc.random() < 0.3: albp[y0:y1, x0:x1] *= 1 + 0.35 * np.exp(-(dd / 0.9) ** 2)
    big[:, TW:TW + pad] += big[:, :pad]; big[:, pad:2 * pad] += big[:, TW + pad:]          # fold the wrap margins
    albp[:, TW:TW + pad] *= albp[:, :pad]; albp[:, pad:2 * pad] *= albp[:, TW + pad:]
    bump = bump + big[:, pad:pad + TW]; alb = alb * albp[:, pad:pad + TW]
    # Tycho with bright rays (south of centre of the near side)
    dl = (LON - math.radians(-11) + math.pi) % (2 * math.pi) - math.pi
    ang = np.arctan2(LAT - math.radians(-43), dl * np.cos(LAT)); dist = np.sqrt((dl * np.cos(LAT)) ** 2 + (LAT - math.radians(-43)) ** 2)
    rays = np.clip(np.sin(ang * 13 + f3 * 6) * 2 - 1.3, 0, 1) * np.exp(-dist / 0.55) * (dist > 0.04)
    alb = alb + rays * 0.22 + np.exp(-(dist / 0.03) ** 2) * 0.3
    tex = np.clip(alb, 0, 1)[..., None] * np.array([1.0, 0.985, 0.955], np.float32)
    return tex.astype(np.float32), cv2.GaussianBlur(bump.astype(np.float32), (0, 0), 2.0)

def _earth():
    f1, f2, f3 = fbm(31, oct=9, g_=0.58), fbm(32, oct=9, g_=0.6), fbm(33, oct=9, g_=0.62)
    land = np.clip((f1 - 0.56) * 14, 0, 1)
    ice = np.clip((np.abs(LAT) - 1.15) * 6, 0, 1)
    ocean = np.array([0.02, 0.10, 0.30]) * (0.8 + 0.4 * f2[..., None])
    green = np.array([0.10, 0.26, 0.08]) * (1 - f3[..., None]) + np.array([0.45, 0.36, 0.20]) * f3[..., None]
    col = ocean * (1 - land[..., None]) + green * land[..., None]
    col = col * (1 - ice[..., None]) + 0.9 * ice[..., None]
    cl = np.clip((f2 * 0.6 + f3 * 0.6 - 0.62) * 3.2, 0, 1)
    col = col * (1 - cl[..., None] * 0.85) + 0.95 * cl[..., None] * 0.85
    return np.clip(col, 0, 1).astype(np.float32), np.zeros((TH, TW), np.float32)

_C = "/home/claude/moon_tex.npz"
if os.path.exists(_C):
    z = np.load(_C); MOON, MBUMP, EARTH = z["m"], z["b"], z["e"]
else:
    MOON, MBUMP = _moon(); EARTH, _ = _earth(); np.savez(_C, m=MOON, b=MBUMP, e=EARTH)

def frame_basis(front, north=(0, 1, 0)):
    f = np.array(front, float); f /= np.linalg.norm(f)
    n = np.array(north, float); n = n - f * (n @ f); n /= np.linalg.norm(n)
    e = np.cross(n, f)
    return np.stack([e, n, f])

def view_basis(elev, yaw=0.0):
    """camera on a sphere: elev = angle above the orbit plane, yaw around world y. rows: right, up, toward camera."""
    vz = np.array([math.sin(yaw) * math.cos(elev), math.sin(elev), math.cos(yaw) * math.cos(elev)])
    vx = np.array([math.cos(yaw), 0, -math.sin(yaw)])
    vy = np.cross(vz, vx)
    return np.stack([vx, vy, vz])

def spin(body, ang):
    """rotate body around its own north axis (positive = surface moves east->west as seen from front)."""
    c, s = math.cos(ang), math.sin(ang); e, n, f = body
    return np.stack([e * c - f * s, n, f * c + e * s])

def sphere(img, cx, cy, R, body, view, light, kind="moon", amb=0.012, earthshine=None):
    H, W = img.shape[:2]
    pad = 3 if kind == "moon" else int(R * 0.15) + 4      # earth halo extends beyond the disc
    x0, x1 = max(0, int(cx - R - pad)), min(W, int(cx + R + pad + 1)); y0, y1 = max(0, int(cy - R - pad)), min(H, int(cy + R + pad + 1))
    if x0 >= x1 or y0 >= y1: return
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    sx = (xs - cx) / R; sy = -(ys - cy) / R; r2 = sx * sx + sy * sy; sz = np.sqrt(np.clip(1 - r2, 0, 1))
    nw = sx[..., None] * view[0] + sy[..., None] * view[1] + sz[..., None] * view[2]   # world normal
    b = nw @ body.T                                                                    # body coords (e, n, f)
    lat = np.arcsin(np.clip(b[..., 1], -1, 1)); lon = np.arctan2(b[..., 0], b[..., 2])
    u = ((lon / (2 * math.pi) + 0.5) % 1.0 * TW).astype(np.float32); v = np.clip((0.5 - lat / math.pi) * TH, 0, TH - 1).astype(np.float32)
    L = np.array(light, float); L /= np.linalg.norm(L)
    ndl = nw @ L
    if kind == "moon":
        tex = cv2.remap(MOON, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        hb = cv2.remap(MBUMP, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        gx = np.zeros_like(hb); gy = np.zeros_like(hb); gx[:, 1:-1] = hb[:, 2:] - hb[:, :-2]; gy[1:-1] = hb[:-2] - hb[2:]
        k = 0.0115 * R
        bn = nw - (gx * k)[..., None] * view[0] - (gy * k)[..., None] * view[1]
        bn /= np.linalg.norm(bn, axis=-1, keepdims=True) + 1e-6
        nd = bn @ L
        # Lommel-Seeliger-ish: flat lunar disc look, crisp terminator
        mu0 = np.clip(nd, 0, 1); mu = np.clip(sz, 0.05, 1)
        shade = (mu0 / (mu0 + mu) * 2.0 * 0.75 + mu0 * 0.35) * np.clip((ndl + 0.02) / 0.05, 0, 1)
        shade = shade * 0.8 + amb
        if earthshine is not None:
            E = np.array(earthshine, float); E /= np.linalg.norm(E)
            shade = shade + np.clip(nw @ E, 0, 1) * 0.022 * (1 - np.clip(ndl * 8, 0, 1))
        rgb = tex * shade[..., None]
    else:
        tex = cv2.remap(EARTH, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        dif = np.clip(ndl, 0, 1); term = np.clip((ndl + 0.08) / 0.16, 0, 1)
        rgb = tex * (dif ** 0.8 * term * 1.5 + 0.01)[..., None]
        spec = np.clip((nw @ (L + view[2]) / np.linalg.norm(L + view[2] + 1e-9)), 0, 1) ** 40 * (tex[..., 2] > tex[..., 1])
        rgb += spec[..., None] * 0.35 * term[..., None]
        rim = (1 - sz) ** 2.5
        rgb += np.array([0.25, 0.5, 1.0]) * (rim * np.clip(ndl + 0.25, 0, 1) * 0.9)[..., None]
    rr = np.sqrt(r2); alpha = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)[..., None]
    if kind == "earth":
        halo = np.exp(-np.clip(rr - 1, 0, None) / 0.03) * (rr >= 1) * np.clip((sx * (L @ view[0]) + sy * (L @ view[1])) / np.maximum(rr, 1e-3) * 0.8 + 0.4, 0, 1)
        img[y0:y1, x0:x1] += np.array([0.2, 0.45, 1.0]) * halo[..., None] * 0.7
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - alpha) + rgb * alpha

def stars(W, H, seed=3, t=0.0, n=1100, drift=(0, 0)):
    r = np.random.default_rng(seed); img = np.zeros((H, W, 3), np.float32)
    xs = (r.random(n) * W + drift[0] * t) % W; ys = (r.random(n) * H + drift[1] * t) % H
    b = r.random(n) ** 6 * 1.5 + 0.03
    tw = 1 + 0.2 * np.sin(t * (2 + r.random(n) * 4) + r.random(n) * 6)
    cols = np.stack([0.85 + 0.15 * r.random(n), 0.9 + 0.1 * r.random(n), np.ones(n)], 1)
    np.add.at(img, (ys.astype(int), xs.astype(int)), cols * (b * tw)[:, None])
    return cv2.GaussianBlur(img, (0, 0), 0.9) * 3 + cv2.GaussianBlur(img, (0, 0), 3.0) * 0.5

def sun_glow(W, H, x, y, r):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); d = np.sqrt((xs - x) ** 2 + (ys - y) ** 2) / r
    core = np.clip(1.2 - d, 0, 1) ** 0.5 * 2.2
    ang = np.arctan2(ys - y, xs - x)
    rays = (0.6 + 0.4 * np.cos(ang * 9) ** 8) * np.exp(-d / 3.5) * 0.6
    g = core + np.exp(-d / 1.4) * 0.9 + rays
    return g[..., None] * np.array([1.0, 0.88, 0.68], np.float32)

def post(img, bloom=0.5, exposure=1.0, seed=0, grain=3.0):
    x = np.clip(img * exposure, 0, None).astype(np.float32)
    br = np.clip(x - 0.85, 0, None)
    x = x + (cv2.GaussianBlur(br, (0, 0), 9) * 0.6 + cv2.GaussianBlur(br, (0, 0), 30) * 0.5) * bloom
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    x = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1) ** (1 / 1.9)
    x = x * 255 + np.random.default_rng(seed).normal(0, grain, x.shape[:2])[..., None]
    return np.clip(x, 0, 255).astype(np.uint8)
