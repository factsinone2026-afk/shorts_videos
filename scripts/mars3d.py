"""Tiny CPU path/ray-marcher for 3D Mars landscapes (numba). render(cam, sun_elev_deg, mode, palette, w, h) -> float RGB [0..1]
mode 0 = day sky, 1 = sunset. palette 'mars' or 'earth'.
"""
import numpy as np, math
from numba import njit, prange

N = 1024; WORLD = 1600.0
def _fbm(seed):
    rng = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); amp = 1.0
    import cv2
    for o in range(7):
        s = 4 * 2 ** o
        g = rng.random((s, s)).astype(np.float32)
        g = np.tile(g, (2, 2)); up = cv2.resize(g, (2 * N, 2 * N), interpolation=cv2.INTER_CUBIC)[N // 2:N // 2 + N, N // 2:N // 2 + N]
        out += amp * up; amp *= 0.5
    out -= out.min(); out /= out.max(); return out
_h1 = _fbm(3); _h2 = _fbm(9)
# dunes: ridged big shapes + fine ripples
HF = (np.abs(_h1 - 0.5) * -2 + 1) ** 2 * 55 + _h2 * 18
yy, xx = np.mgrid[0:N, 0:N] / N
HF += 2.2 * np.sin((xx * 1.0 + yy * 0.3) * 260 + _h2 * 6)  # wind ripples
_h3 = _fbm(33)
rocks = np.clip((_fbm(44) - 0.62) * 25, 0, 1) ** 2 * 2.5
HF += (_h3 - 0.5) * 7 + rocks
HF = HF.astype(np.float32)
ALB = (0.85 + 0.3 * (_fbm(21) - 0.5)).astype(np.float32)

@njit(cache=True, fastmath=True)
def hsample(H, x, z):
    u = (x / WORLD) * N; v = (z / WORLD) * N
    i0 = int(math.floor(u)); j0 = int(math.floor(v)); fu = u - i0; fv = v - j0
    i0 %= N; j0 %= N; i1 = (i0 + 1) % N; j1 = (j0 + 1) % N
    a = H[j0, i0] * (1 - fu) + H[j0, i1] * fu; b = H[j1, i0] * (1 - fu) + H[j1, i1] * fu
    return a * (1 - fv) + b * fv

@njit(cache=True, fastmath=True)
def sky(dx, dy, dz, sx, sy, sz, mode, pal, disk=True):
    mu = dx * sx + dy * sy + dz * sz
    if mu < 0: mu0 = 0.0
    else: mu0 = mu
    y = max(dy, -0.05)
    t = min(1.0, max(0.0, y * 2.2))
    if pal == 0:  # mars
        # day: butterscotch
        dr = 0.88 * (1 - t) + 0.50 * t; dg = 0.56 * (1 - t) + 0.30 * t; db = 0.33 * (1 - t) + 0.18 * t
        dr += 0.50 * mu0 ** 12; dg += 0.42 * mu0 ** 12; db += 0.30 * mu0 ** 12
        # sunset: dusky with blue forward lobe
        hz = math.exp(-max(y, 0.0) * 7.0)
        sr = 0.05 + 0.26 * hz; sg = 0.04 + 0.13 * hz; sb = 0.06 + 0.08 * hz
        lobe = 1.6 * mu0 ** 60 + 0.45 * mu0 ** 14 + 0.05 * mu0 ** 3
        sr += 0.42 * lobe; sg += 0.62 * lobe; sb += 1.05 * lobe
    else:  # earth: blue day, red sunset
        dr = 0.55 * (1 - t) + 0.20 * t; dg = 0.72 * (1 - t) + 0.40 * t; db = 0.95 * (1 - t) + 0.85 * t
        dr += 0.4 * mu0 ** 10; dg += 0.4 * mu0 ** 10; db += 0.35 * mu0 ** 10
        hz = math.exp(-max(y, 0.0) * 5.0)
        sr = 0.18 + 0.85 * hz; sg = 0.16 + 0.32 * hz; sb = 0.30 + 0.06 * hz
        lobe = 1.1 * mu0 ** 30 + 0.5 * mu0 ** 6
        sr += 1.0 * lobe; sg += 0.45 * lobe; sb += 0.15 * lobe
    r = dr * (1 - mode) + sr * mode; g = dg * (1 - mode) + sg * mode; b = db * (1 - mode) + sb * mode
    if disk and mu > 0.99985:  # sun disk (small on Mars)
        r += 3.5; g += 3.5; b += 3.5
    elif disk and mu > 0.9990:
        k = (mu - 0.9990) / 0.00085; r += 2.0 * k * k; g += 2.0 * k * k; b += 2.2 * k * k
    return r, g, b

@njit(parallel=True, cache=True, fastmath=True)
def _render(H, A, w, h, cx, cy, cz, yaw, pitch, fov, sx, sy, sz, mode, pal, out, depth):
    th = math.tan(fov * 0.5); asp = w / h
    cyaw = math.cos(yaw); syaw = math.sin(yaw); cp = math.cos(pitch); sp = math.sin(pitch)
    for j in prange(h):
        for i in range(w):
            px = (2 * (i + 0.5) / w - 1) * th * asp; py = (1 - 2 * (j + 0.5) / h) * th
            # camera space -> world (forward = +z rotated by yaw/pitch)
            dx0 = px; dy0 = py * cp + sp; dz0 = -py * sp + cp
            dx = dx0 * cyaw + dz0 * syaw; dz = -dx0 * syaw + dz0 * cyaw; dy = dy0
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            t = 0.5; hit = False
            for _ in range(420):
                x = cx + dx * t; y = cy + dy * t; z = cz + dz * t
                hh = hsample(H, x, z); d = y - hh
                if d < 0.02 * t * 0.01 + 0.03:
                    hit = True; break
                t += max(0.3 * d, 0.02 + t * 0.0008)
                if t > 2400: break
            skr, skg, skb = sky(dx, dy, dz, sx, sy, sz, mode, pal)
            if not hit:
                out[j, i, 0] = skr; out[j, i, 1] = skg; out[j, i, 2] = skb; depth[j, i] = 1e9; continue
            e = 0.6
            nx = hsample(H, x - e, z) - hsample(H, x + e, z); nz = hsample(H, x, z - e) - hsample(H, x, z + e); ny = 2 * e
            nn = math.sqrt(nx * nx + ny * ny + nz * nz); nx /= nn; ny /= nn; nz /= nn
            ndl = max(nx * sx + ny * sy + nz * sz, 0.0)
            # soft shadow
            sh = 1.0; st = 0.8
            if ndl > 0:
                for _ in range(40):
                    qx = x + sx * st; qy = y + sy * st + 0.2; qz = z + sz * st
                    dd = qy - hsample(H, qx, qz)
                    sh = min(sh, 12.0 * dd / st)
                    if sh < 0: break
                    st += max(dd * 0.5, 0.6 + st * 0.03)
                    if st > 400: break
                sh = max(0.0, min(1.0, sh))
            alb = A[int((z / WORLD) * N) % N, int((x / WORLD) * N) % N]
            if pal == 0: ar = 0.58 * alb; ag = 0.26 * alb; ab = 0.13 * alb
            else: ar = 0.16 * alb; ag = 0.17 * alb; ab = 0.12 * alb
            if mode > 0.5:
                lr = 1.2 * (1 - mode) + 0.85 * mode; lg = 1.05 * (1 - mode) + 0.80 * mode; lb = 0.9 * (1 - mode) + 0.85 * mode
                inten = 1.6 * (1 - mode) + 0.9 * mode
            else:
                lr = 1.2; lg = 1.05; lb = 0.9; inten = 1.6 * (1 - mode) + 0.9 * mode
            amb = (0.30 * (1 - mode) + 0.10 * mode) * (0.5 + 0.5 * ny)
            r = ar * (inten * lr * ndl * sh + amb * (skr + 0.3)); g = ag * (inten * lg * ndl * sh + amb * (skg + 0.3)); b = ab * (inten * lb * ndl * sh + amb * (skb + 0.3))
            # aerial perspective
            k = 0.0011 * (1 - mode) + 0.0013 * mode
            f = 1 - math.exp(-t * k)
            fr, fg, fb = sky(dx, max(dy, 0.02), dz, sx, sy, sz, mode, pal, False)
            out[j, i, 0] = r * (1 - f) + fr * f; out[j, i, 1] = g * (1 - f) + fg * f; out[j, i, 2] = b * (1 - f) + fb * f
            depth[j, i] = t

def render(cam, sun_elev, sun_az, mode, pal="mars", w=720, h=1280, fov_deg=62):
    cx, cz, height, yaw, pitch = cam
    cy = float(hsample(HF, cx, cz)) + height
    el = math.radians(sun_elev); az = yaw + math.radians(sun_az)
    sx = math.cos(el) * math.sin(az); sy = math.sin(el); sz = math.cos(el) * math.cos(az)
    out = np.zeros((h, w, 3), np.float32); depth = np.zeros((h, w), np.float32)
    _render(HF, ALB, w, h, cx, cy, cz, yaw, math.radians(pitch), math.radians(fov_deg), sx, sy, sz, float(mode), 0 if pal == "mars" else 1, out, depth)
    return out, depth, (sx, sy, sz, cx, cy, cz, yaw, math.radians(pitch), math.radians(fov_deg))

def project(world, cam_info, w, h):
    """world point -> screen (x,y,depth) for overlay objects."""
    sx, sy, sz, cx, cy, cz, yaw, pitch, fov = cam_info
    x, y, z = world[0] - cx, world[1] - cy, world[2] - cz
    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    x0 = x * cyaw - z * syaw; z0 = x * syaw + z * cyaw
    cp, sp = math.cos(pitch), math.sin(pitch)
    y1 = y * cp - z0 * sp; z1 = y * sp + z0 * cp
    if z1 <= 0.1: return None
    th = math.tan(fov / 2); asp = w / h
    u = (x0 / z1) / (th * asp); v = (y1 / z1) / th
    return ((u + 1) / 2 * w, (1 - v) / 2 * h, z1)

def sun_screen(cam_info, w, h, far=1e5):
    sx, sy, sz, cx, cy, cz = cam_info[:6]
    return project((cx + sx * far, cy + sy * far, cz + sz * far), cam_info, w, h)

def post(img, sun_xy=None, rays=0.0, bloom=0.6, exposure=1.0, seed=0):
    """tone map + bloom + god rays + vignette + grain. img float RGB linear-ish. returns uint8."""
    import cv2
    x = img * exposure
    h, w = x.shape[:2]
    br = np.clip(x - 1.6, 0, None)
    if bloom > 0:
        b = cv2.GaussianBlur(br, (0, 0), w / 90) * 0.7 + cv2.GaussianBlur(br, (0, 0), w / 30) * 0.3
        x = x + b * bloom
    if rays > 0 and sun_xy is not None:
        acc = np.zeros_like(x); src = np.clip(x - 0.9, 0, None)
        sxp, syp = sun_xy
        for k in range(1, 24):
            s = 1 - k * 0.025
            M = np.float32([[s, 0, sxp * (1 - s)], [0, s, syp * (1 - s)]])
            acc += cv2.warpAffine(src, M, (w, h)) * (0.96 ** k)
        x = x + acc / 24 * rays
    x = x * 0.75
    x = x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)  # ACES
    x = np.clip(x, 0, 1) ** (1 / 1.6)
    lum = x.mean(-1, keepdims=True); x = lum + (x - lum) * 1.25
    yy, xx = np.mgrid[0:h, 0:w]
    vig = 1 - 0.32 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) ** 1.4
    x = x * vig[..., None]
    rng = np.random.default_rng(seed); x = x + rng.normal(0, 0.012, x.shape[:2])[..., None]
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)
