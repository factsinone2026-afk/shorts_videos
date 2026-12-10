"""Great Wall 3D (numba heightfield ray-marching): green mountain ridges with the wall (≈6 m wide, crenellated, with
watchtowers) following a winding crest; 1 world unit = 1 metre, 2048 m tile. Plus an HD Earth-from-orbit limb view.

    render(cam=(x, z, height_above_ground, yaw, pitch_deg), sun_elev, sun_az, w, h, fov_deg) -> img, depth
    earth_limb(W, H, t, R, cy, rot, light) -> rgb float
"""
import numpy as np, math, cv2
from numba import njit, prange

N = 2048; WS = 2048.0
def _fbm(seed, oct=8, g_=0.5, n=N):
    r = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); a = 1.0
    for k in range(oct):
        s = 4 * 2 ** k
        if s > n: break
        g = r.random((s, s)).astype(np.float32); g = np.tile(g, (3, 3))
        o += a * cv2.resize(g, (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]; a *= g_
    return (o - o.min()) / (o.max() - o.min())

def _build():
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    # winding crest line z = c(x)
    cz = N / 2 + 140 * np.sin(xx / N * 2 * np.pi * 2 + 0.6) + 60 * np.sin(xx / N * 2 * np.pi * 5)
    dz = (yy - cz)
    ridge = 260 * np.exp(-(dz / 210) ** 2)                         # main ridge under the wall
    f1 = _fbm(1, g_=0.55); f2 = _fbm(2, g_=0.5)
    rid = (1 - np.abs(f1 - 0.5) * 2) ** 2.2
    hills = rid * 230 + f2 * 120
    hf = ridge * (0.75 + 0.25 * f2) + hills * (1 - 0.5 * np.exp(-(dz / 120) ** 2))
    hf = cv2.GaussianBlur(hf.astype(np.float32), (0, 0), 1.2)
    # wall: follow the local crest (highest point near the line), 6 m wide, +7 m, merlons, towers every ~260 m
    wall = np.zeros((N, N), np.float32); mask = np.zeros((N, N), np.uint8)
    crest = np.zeros(N, np.float32)
    for x in range(N):
        z0 = int(cz[0, x]); lo, hi = max(0, z0 - 70), min(N, z0 + 70)
        crest[x] = lo + np.argmax(hf[lo:hi, x])
    crest = cv2.GaussianBlur(crest.reshape(1, -1), (0, 0), 6).ravel()
    for x in range(N):
        zc = crest[x]; base = hf[int(zc) % N, x]
        for zz in range(int(zc) - 6, int(zc) + 7):
            d = abs(zz - zc); z_ = zz % N
            if d <= 3.2:
                top = base + 7.0
                if d > 2.4 and (x // 2) % 2 == 0: top += 1.6        # merlons on the parapet
                wall[z_, x] = max(wall[z_, x], top); mask[z_, x] = 1
        if x % 260 < 12:                                             # watchtower
            for zz in range(int(zc) - 6, int(zc) + 7):
                wall[zz % N, x] = max(wall[zz % N, x], base + 13.0); mask[zz % N, x] = 2
    hf = np.maximum(hf, wall)
    veg = _fbm(5, g_=0.6)
    return hf.astype(np.float32), mask, veg.astype(np.float32), crest.astype(np.float32)
HF, MASK, VEG, CREST = _build()

@njit(cache=True, fastmath=True)
def hs(H, x, z):
    u = x % WS; v = z % WS
    i = int(u); j = int(v); fu = u - i; fv = v - j; i1 = (i + 1) % N; j1 = (j + 1) % N
    return (H[j, i] * (1 - fu) + H[j, i1] * fu) * (1 - fv) + (H[j1, i] * (1 - fu) + H[j1, i1] * fu) * fv

@njit(parallel=True, cache=True, fastmath=True)
def _render(H, MK, V, w, h, cx, cy, cz, yaw, pitch, th, sx, sy, sz, out, depth):
    asp = w / h; cyw = math.cos(yaw); syw = math.sin(yaw); cp = math.cos(pitch); sp = math.sin(pitch)
    for j in prange(h):
        for i in range(w):
            px = (2 * (i + 0.5) / w - 1) * th * asp; py = (1 - 2 * (j + 0.5) / h) * th
            dx0 = px; dy0 = py * cp + sp; dz0 = -py * sp + cp
            dx = dx0 * cyw + dz0 * syw; dz = -dx0 * syw + dz0 * cyw; dy = dy0
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            # sky
            mu = max(0.0, dx * sx + dy * sy + dz * sz); yv = max(dy, 0.0)
            skr = 0.55 - 0.35 * yv ** 0.5 + 0.6 * mu ** 60; skg = 0.70 - 0.35 * yv ** 0.5 + 0.55 * mu ** 60; skb = 0.92 - 0.25 * yv ** 0.5 + 0.4 * mu ** 60
            t = 0.5; hit = False; x = cx; y = cy; z = cz
            for _ in range(700):
                x = cx + dx * t; y = cy + dy * t; z = cz + dz * t
                d = y - hs(H, x, z)
                if d < 0.002 * t + 0.02:
                    hit = True; break
                t += max(0.4 * d, 0.05 + t * 0.0015)
                if t > 9000 or (y > 600 and dy > 0): break
            if not hit:
                out[j, i, 0] = skr; out[j, i, 1] = skg; out[j, i, 2] = skb; depth[j, i] = 1e9; continue
            e = 0.35 + t * 0.0008
            nx = hs(H, x - e, z) - hs(H, x + e, z); nz = hs(H, x, z - e) - hs(H, x, z + e); ny = 2 * e
            nn = math.sqrt(nx * nx + ny * ny + nz * nz); nx /= nn; ny /= nn; nz /= nn
            u = int(x % WS) % N; v = int(z % WS) % N
            mk = MK[v, u]; vg = V[v, u]
            if mk > 0:
                cr = 0.62; cg = 0.58; cb = 0.52
                if mk == 2: cr = 0.58; cg = 0.53; cb = 0.47
            else:
                slope = 1 - ny
                cr = 0.07 + 0.07 * vg + 0.22 * slope; cg = 0.12 + 0.09 * vg + 0.10 * slope; cb = 0.05 + 0.03 * vg + 0.07 * slope
            ndl = max(0.0, nx * sx + ny * sy + nz * sz)
            # soft shadow
            sh = 1.0; st = 1.0; qx = x; qy = y + 0.3; qz = z
            for _ in range(48):
                qx = x + sx * st; qy = y + 0.3 + sy * st; qz = z + sz * st
                dd = qy - hs(H, qx, qz)
                if dd < 0: sh = 0.0; break
                sh = min(sh, 10.0 * dd / st); st += max(1.0, st * 0.12)
                if st > 900: break
            sh = max(0.0, min(1.0, sh))
            amb = 0.30 + 0.25 * ny
            r = cr * (2.0 * ndl * sh + amb * 0.55); g = cg * (2.0 * ndl * sh + amb * 0.62); b = cb * (2.0 * ndl * sh + amb * 0.85)
            f = 1 - math.exp(-t * 0.00035)
            out[j, i, 0] = r * (1 - f) + 0.62 * f; out[j, i, 1] = g * (1 - f) + 0.74 * f; out[j, i, 2] = b * (1 - f) + 0.92 * f
            depth[j, i] = t

def crest_z(x):
    return float(CREST[int(x) % N])

def render(cam, sun_elev=38, sun_az=140, w=540, h=960, fov_deg=55, abs_height=False):
    cx, cz, hgt, yaw, pitch = cam
    cy = hgt if abs_height else float(hs(HF, cx, cz)) + hgt
    el = math.radians(sun_elev); az = yaw + math.radians(sun_az)
    s = (math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az))
    out = np.zeros((h, w, 3), np.float32); dep = np.zeros((h, w), np.float32)
    _render(HF, MASK, VEG, w, h, cx, cy, cz, yaw, math.radians(pitch), math.tan(math.radians(fov_deg) / 2), *s, out, dep)
    return out, dep

# ---------- Earth limb from orbit ----------
EW, EH = 4096, 2048
def _earth():
    lat = (0.5 - (np.arange(EH) + 0.5) / EH)[:, None] * math.pi
    land = _fbm(31, oct=10, g_=0.68, n=EW)[:EH] ; hgt = _fbm(32, oct=10, g_=0.6, n=EW)[:EH]
    isl = land > 0.58
    col = np.where(isl[..., None], np.stack([0.10 + 0.22 * hgt, 0.15 + 0.12 * hgt, 0.06 + 0.06 * hgt], -1),
                   np.stack([0.01 + 0 * hgt, 0.06 + 0.05 * hgt, 0.17 + 0.08 * hgt], -1)).astype(np.float32)
    desert = np.clip((hgt - 0.68) * 3, 0, 1) * isl * 0.7
    col = col * (1 - desert[..., None]) + np.array([0.62, 0.48, 0.30], np.float32) * desert[..., None]
    cl = _fbm(33, oct=10, g_=0.66, n=EW)[:EH]
    cl2 = _fbm(34, oct=10, g_=0.7, n=EW)[:EH]
    clouds = np.clip((cl - 0.40) * 2.4, 0, 1) ** 1.3 * (0.5 + 0.5 * cl2)
    return col, clouds.astype(np.float32)
ECOL, ECLOUD = _earth()

def earth_limb(W, H, t, R=2600, cy=None, rot=0.0, light=(-0.5, 0.6, 0.6), cx=None, tilt=0.9):
    cx = W / 2 if cx is None else cx; cy = H + R - 900 if cy is None else cy
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xs - cx) / R; ny = -(ys - cy) / R; r2 = nx * nx + ny * ny; nz = np.sqrt(np.clip(1 - r2, 0, 1))
    ct, st = math.cos(tilt), math.sin(tilt)
    y2 = ny * ct + nz * st; z2 = -ny * st + nz * ct
    lat = np.arcsin(np.clip(y2, -1, 1)); lon = np.arctan2(nx, z2) + rot
    u = ((lon / (2 * math.pi) + 0.5) % 1.0) * EW; v = (0.5 - lat / math.pi) * EH
    u = u.astype(np.float32); v = np.clip(v, 0, EH - 1).astype(np.float32)
    col = cv2.remap(ECOL, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    cl = cv2.remap(ECLOUD, (u + t * 6) % EW, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    col = col * (1 - cl[..., None]) + cl[..., None] * 0.95
    lx, ly, lz = light; ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    ndl = np.clip((nx * lx + ny * ly + nz * lz) / ln, 0, 1)
    rgb = col * (ndl * 1.25 + 0.02)[..., None]
    rim = (1 - nz) ** 3
    rgb = rgb * (1 - rim[..., None] * 0.6) + np.array([0.25, 0.5, 1.0]) * (rim * 0.9)[..., None]
    inside = (r2 < 1)
    rr = np.sqrt(r2); halo = np.exp(-np.clip(rr - 1, 0, None) * R / 22) * (rr >= 1)
    rgb = rgb * inside[..., None] + np.array([0.3, 0.6, 1.2]) * halo[..., None]
    a = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
    return rgb.astype(np.float32), a.astype(np.float32)
