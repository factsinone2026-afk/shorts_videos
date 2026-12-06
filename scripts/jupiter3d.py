"""3D ray-traced gas giant (oblate, banded procedural texture, Great Red Spot, limb darkening, atmosphere glow),
optional small Earth, starfield. Used by jupiter_spin.py. render(...) returns float RGB 'linear-ish' for mars3d.post().
"""
import math, numpy as np, cv2

TW, TH = 2048, 1024
FLAT = 66854 / 71492  # polar / equatorial radius (NASA fact sheet)

def _pnoise(seed, gw, gh, W=TW, H=TH):
    """smooth noise, periodic in x."""
    r = np.random.default_rng(seed).standard_normal((gh, gw)).astype(np.float32)
    t = np.tile(r, (1, 3))
    big = cv2.resize(t, (W * 3, H), interpolation=cv2.INTER_CUBIC)
    return big[:, W:2 * W]

def _fbm(seed, base_w, base_h, octs=5):
    s = np.zeros((TH, TW), np.float32); a = 1.0; tot = 0
    for o in range(octs):
        s += a * _pnoise(seed + o, base_w * 2 ** o, base_h * 2 ** o); tot += a; a *= 0.55
    return s / tot

def _srgb2lin(c): return (np.asarray(c, np.float32) / 255.0) ** 2.2

def jupiter_texture(seed=3):
    yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32)
    lat = 90 - yy / TH * 180; lon = xx / TW * 360
    # latitude LUT of belts/zones
    pal = {"zone": (236, 222, 196), "belt": (178, 120, 82), "dbelt": (128, 80, 58), "pale": (214, 190, 156),
           "polar": (120, 118, 122), "blue": (150, 150, 160)}
    table = [(-90, "polar"), (-70, "polar"), (-58, "blue"), (-50, "pale"), (-40, "belt"), (-34, "zone"), (-26, "pale"), (-20, "zone"),
             (-17, "dbelt"), (-8, "belt"), (-5, "zone"), (5, "pale"), (8, "dbelt"), (18, "belt"), (22, "zone"),
             (30, "belt"), (36, "pale"), (46, "belt"), (52, "pale"), (60, "blue"), (70, "polar"), (90, "polar")]
    L = np.zeros((1801, 3), np.float32); lats = np.linspace(-90, 90, 1801)
    tl = [t[0] for t in table]
    for c in range(3):
        L[:, c] = np.interp(lats, tl, [pal[t[1]][c] for t in table])
    L = cv2.GaussianBlur(L[None], (0, 0), sigmaX=6)[0] if False else L
    # domain warp: turbulent band edges, more turbulence near belts
    w1 = _fbm(seed, 24, 12); w2 = _fbm(seed + 10, 60, 6, 4); w3 = _fbm(seed + 20, 6, 40, 4)
    latw = lat + 2.6 * w1 + 1.2 * w2 + 0.8 * np.sin(np.radians(lon * 7 + lat * 9)) * w3
    # Great Red Spot swirl at (-22, 60)
    gx, gy = 60.0, -22.0
    dx = (lon - gx); dy = (lat - gy)
    rr = np.sqrt((dx / 13) ** 2 + (dy / 6.5) ** 2)
    ang = np.clip(1 - rr, 0, 1) ** 2 * 4.0
    ca, sa = np.cos(ang), np.sin(ang)
    rx = dx * ca - dy * 2 * sa; ry = dx * sa / 2 + dy * ca
    wt = np.clip((1.7 - rr) / 0.7, 0, 1)
    latw = latw * (1 - wt) + (gy + ry + 0.8 * w1) * wt
    idx = np.clip((latw + 90) * 10, 0, 1800).astype(np.int32)
    col = L[idx]
    # fine horizontal streaks
    st = _fbm(seed + 30, 8, 160, 3)
    col = col * (1 + 0.10 * st[..., None])
    # red spot colour
    m = np.clip(1.25 - rr, 0, 1) ** 1.2
    spot = np.array((196, 104, 70), np.float32) * (0.9 + 0.15 * np.cos(rr * 9))[..., None]
    col = col * (1 - m[..., None]) + spot * m[..., None]
    ring = np.exp(-((rr - 1.12) / 0.08) ** 2)[..., None]
    col = col * (1 - 0.25 * ring) + np.array((240, 225, 200)) * 0.25 * ring
    # white ovals
    rng = np.random.default_rng(seed)
    for _ in range(14):
        ox, oy = rng.uniform(0, 360), rng.choice([-41, -33, 23, 33, 44]) + rng.uniform(-1.5, 1.5)
        dd = np.sqrt(((lon - ox + 180) % 360 - 180) ** 2 / 4.0 ** 2 + (lat - oy) ** 2 / 1.8 ** 2)
        k = np.clip(1.2 - dd, 0, 1)[..., None] * 0.8
        col = col * (1 - k) + np.array((246, 240, 228)) * k
    return np.clip(col, 0, 255).astype(np.uint8)

def earth_texture(seed=7):
    n = _fbm(seed, 6, 3, 6); c = _fbm(seed + 40, 10, 5, 5)
    yy = np.mgrid[0:TH, 0:TW][0].astype(np.float32); lat = 90 - yy / TH * 180
    land = n > 0.12
    col = np.zeros((TH, TW, 3), np.float32)
    col[:] = (22, 62, 140)
    col[land] = (70, 120, 60)
    dry = land & (n > 0.35); col[dry] = (170, 150, 100)
    col[np.abs(lat) > 70] = (235, 240, 245)
    cl = np.clip((c - 0.05) * 3, 0, 1)[..., None]
    col = col * (1 - cl * 0.85) + 250 * cl * 0.85
    return col.astype(np.uint8)

JT = None; ET = None
def textures():
    global JT, ET
    if JT is None:
        JT = _srgb2lin(jupiter_texture()); ET = _srgb2lin(earth_texture())
    return JT, ET

def _stars(w, h, seed=5):
    r = np.random.default_rng(seed); img = np.zeros((h, w, 3), np.float32)
    n = int(w * h / 900)
    xs, ys = r.integers(0, w, n), r.integers(0, h, n); b = r.random(n) ** 6 * 2.5
    tint = r.choice([[1, 1, 1], [0.8, 0.9, 1.2], [1.2, 1.0, 0.8]], n)
    img[ys, xs] = tint * b[:, None]
    img = cv2.GaussianBlur(img, (0, 0), 0.6) * 3
    neb = cv2.resize(r.standard_normal((h // 64, w // 64)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    neb = cv2.GaussianBlur(neb, (0, 0), 90); neb = neb / (neb.std() + 1e-6) * 0.8
    img += np.clip(neb, 0, None)[..., None] * np.array([0.010, 0.012, 0.030], np.float32)
    return img

_SC = {}
def _ellipsoid(o, d, c, R, flat):
    """ray o + t d vs ellipsoid centred c, eq radius R, polar R*flat. returns t (inf if miss), dmin (closest approach ratio)."""
    s = np.array([1 / R, 1 / (R * flat), 1 / R], np.float64)
    oo = (o.astype(np.float64) - c) * s; dd = d.astype(np.float64) * s
    a = (dd * dd).sum(-1); b = 2 * (oo * dd).sum(-1); cc = (oo * oo).sum() - 1
    disc = b * b - 4 * a * cc
    t = np.where(disc > 0, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), np.inf)
    t = np.where(t > 0, t, np.inf)
    tc = -b / (2 * a); closest = np.sqrt(np.maximum((oo * oo).sum() + b * tc + a * tc * tc, 0))
    return t.astype(np.float32), closest.astype(np.float32), s.astype(np.float32)

def _shade(o, d, t, c, R, flat, s, rot, tex, sun, tilt=0.0):
    hit = np.isfinite(t)
    p = o + d * np.where(hit, t, 0)[..., None]
    q = (p - c)
    n = q * s * s; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    u = q * s  # unit sphere coords
    # axial tilt around z
    ct, st = math.cos(tilt), math.sin(tilt)
    ux = u[..., 0] * ct + u[..., 1] * st; uy = -u[..., 0] * st + u[..., 1] * ct; uz = u[..., 2]
    lat = np.degrees(np.arcsin(np.clip(uy, -1, 1)))
    lon = (np.degrees(np.arctan2(ux, uz)) + rot) % 360
    mx = (lon / 360 * TW).astype(np.float32); my = ((90 - lat) / 180 * TH).astype(np.float32)
    col = cv2.remap(tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    ndl = (n * sun).sum(-1)
    diff = np.clip(ndl * 1.1 + 0.08, 0, 1) ** 0.9
    mu = np.clip(-(n * d).sum(-1), 0, 1)
    limb = 0.45 + 0.55 * mu ** 0.45
    return col * (diff * limb)[..., None] * 2.2, hit, ndl, mu

def render(cam, target, fov_deg, rot, w=720, h=1280, sun=(-0.75, 0.25, 0.62), earth=None, jup_c=(0, 0, 0), tilt=0.05, exposure=1.0):
    """cam/target world positions; Jupiter eq radius 1 at jup_c. earth=(centre, radius, rot) optional.
    returns (float img, info) where info has mask and screen-space equatorial/polar radii estimate."""
    JTx, ETx = textures()
    key = (w, h)
    if key not in _SC: _SC[key] = _stars(w + 800, h + 800)
    cam = np.array(cam, np.float32); tg = np.array(target, np.float32)
    fwd = tg - cam; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    f = 1 / math.tan(math.radians(fov_deg) / 2)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    px = (xs + 0.5 - w / 2) / (h / 2); py = -(ys + 0.5 - h / 2) / (h / 2)
    d = fwd * f + right * px[..., None] + up * py[..., None]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    sunv = np.array(sun, np.float32); sunv /= np.linalg.norm(sunv)
    # stars with slight parallax from camera direction
    yaw = math.atan2(fwd[0], -fwd[2]); pit = math.asin(fwd[1])
    ox = 400 + int(np.clip(yaw * 300, -399, 399)); oy = 400 + int(np.clip(-pit * 300, -399, 399))
    img = _SC[key][oy:oy + h, ox:ox + w].copy()
    jc = np.array(jup_c, np.float32)
    tj, cj, sj = _ellipsoid(cam, d, jc, 1.0, FLAT)
    zbuf = tj.copy()
    colj, hitj, ndl, mu = _shade(cam, d, tj, jc, 1.0, FLAT, sj, rot, JTx, sunv, tilt)
    # atmosphere glow around limb (lit side stronger)
    edge = np.exp(-np.maximum(cj - 1, 0) / 0.018) * (~hitj)
    rim = np.exp(-mu / 0.12) * hitj
    glowcol = np.array([0.55, 0.62, 0.9], np.float32)
    img = np.where(hitj[..., None], colj, img)
    # directional term for glow: brighter where the limb faces the sun
    ldir = np.clip((np.stack([px, py, np.zeros_like(px)], -1) * np.array([sunv[0], sunv[1], 0])).sum(-1) * 3 + 0.4, 0.05, 1)
    img = img + (edge * 0.9 + rim * 0.35)[..., None] * ldir[..., None] * glowcol
    if earth is not None:
        ec, er, erot = earth; ec = np.array(ec, np.float32)
        te, ce, se = _ellipsoid(cam, d, ec, er, 0.9966)
        cole, hite, _, mue = _shade(cam, d, te, ec, er, 0.9966, se, erot, ETx, sunv, 0.41)
        front = hite & (te < zbuf)
        img = np.where(front[..., None], cole * 0.9, img)
        eg = np.exp(-np.maximum(ce - 1, 0) / 0.05) * (~hite) * (te < zbuf)
        img = img + (eg * 0.7)[..., None] * np.array([0.3, 0.55, 1.2], np.float32) * ldir[..., None]
    img *= exposure
    # silhouette extents (for overlays)
    rows = np.where(hitj.any(1))[0]; cols = np.where(hitj.any(0))[0]
    info = dict(mask=hitj, bbox=(cols.min(), rows.min(), cols.max(), rows.max()) if len(rows) else None)
    return img, info
