"""3D brain renderer (numba SDF ray-marching): two hemispheres with meandering gyri/sulci (iso-lines of a 3D noise
grid), longitudinal fissure, cerebellum and brainstem; soft key + rim light, fake subsurface, sulcus occlusion and
emissive 'neural activity' (region mask from front to back + travelling waves + sparkles).

    render(t, yaw, pitch, dist, act, wave, w, h, fov_deg) -> float RGB, alpha(mask)
      act  : 0..1 fraction of the brain that glows (front-to-back region)
      wave : 0..1 strength of travelling activity waves over the whole brain
"""
import numpy as np, math, cv2
from numba import njit, prange

GN = 96; GL = 1.35   # noise grid covers [-GL, GL]^3
def _grid(seed, base=6):
    r = np.random.default_rng(seed); out = np.zeros((GN, GN, GN), np.float32); a = 1.0
    from scipy.ndimage import zoom
    for o in range(3):
        s = base * 2 ** o; g = r.random((s, s, s)).astype(np.float32)
        out += a * zoom(g, GN / s, order=3)[:GN, :GN, :GN]; a *= 0.5
    return ((out - out.min()) / (out.max() - out.min())).astype(np.float32)
NOISE = _grid(3, base=11)
SPARK = _grid(9, base=10)

@njit(cache=True, fastmath=True)
def tri(G, x, y, z):
    u = (x + GL) / (2 * GL) * (GN - 1); v = (y + GL) / (2 * GL) * (GN - 1); w = (z + GL) / (2 * GL) * (GN - 1)
    if u < 0: u = 0.0
    if v < 0: v = 0.0
    if w < 0: w = 0.0
    if u > GN - 1.001: u = GN - 1.001
    if v > GN - 1.001: v = GN - 1.001
    if w > GN - 1.001: w = GN - 1.001
    i = int(u); j = int(v); k = int(w); fu = u - i; fv = v - j; fw = w - k
    c00 = G[i, j, k] * (1 - fu) + G[i + 1, j, k] * fu
    c10 = G[i, j + 1, k] * (1 - fu) + G[i + 1, j + 1, k] * fu
    c01 = G[i, j, k + 1] * (1 - fu) + G[i + 1, j, k + 1] * fu
    c11 = G[i, j + 1, k + 1] * (1 - fu) + G[i + 1, j + 1, k + 1] * fu
    c0 = c00 * (1 - fv) + c10 * fv; c1 = c01 * (1 - fv) + c11 * fv
    return c0 * (1 - fw) + c1 * fw

@njit(cache=True, fastmath=True)
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25

@njit(cache=True, fastmath=True)
def ellip(x, y, z, rx, ry, rz):
    k0 = math.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2)
    k1 = math.sqrt((x / rx ** 2) ** 2 + (y / ry ** 2) ** 2 + (z / rz ** 2) ** 2)
    return k0 * (k0 - 1.0) / max(k1, 1e-6)

@njit(cache=True, fastmath=True)
def groove(x, y, z):
    n = tri(NOISE, x, y, z)
    s = abs(math.sin(n * 30.0))
    return 1.0 - math.sqrt(s)              # 1 in a sulcus (crease), 0 on top of a rounded gyrus

@njit(cache=True, fastmath=True)
def sdf(x, y, z):
    # cerebrum: two hemispheres (x = left/right, y = up, z = front)
    ax = abs(x)
    rx = 0.40 * (1.0 - 0.12 * z)
    hemi = ellip(ax - 0.25, y - 0.05 + 0.10 * z * z, z, rx, 0.55, 0.86)
    temp = ellip(ax - 0.33, y + 0.22, z - 0.12, 0.25, 0.2, 0.46)      # temporal lobes
    cer = smin(hemi, temp, 0.12)
    # cerebellum (back, below)
    cb = ellip(x, y + 0.42, z + 0.62, 0.46, 0.24, 0.28)
    d = smin(cer, cb, 0.08)
    # brainstem
    qx = x; qy = y + 0.55; qz = z + 0.32
    l = max(-0.38, min(0.0, qy)); st = math.sqrt(qx * qx + (qy - l) ** 2 + (qz - 0.15 * l) ** 2) - 0.13
    d = smin(d, st, 0.1)
    # longitudinal fissure
    fis = math.exp(-(x * x) / 0.0012) * max(0.0, y + 0.15)
    d += 0.09 * fis
    # gyri / sulci only on the cerebrum surface
    if d < 0.12:
        g = groove(x, y, z)
        w = 1.0 if cb > 0.03 else 0.4
        d += (0.05 * g - 0.01) * w
    return d

@njit(cache=True, fastmath=True)
def normal(x, y, z):
    e = 0.004
    nx = sdf(x + e, y, z) - sdf(x - e, y, z); ny = sdf(x, y + e, z) - sdf(x, y - e, z); nz = sdf(x, y, z + e) - sdf(x, y, z - e)
    n = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    return nx / n, ny / n, nz / n

@njit(parallel=True, cache=True, fastmath=True)
def _render(w, h, px, py, pz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th, t, act, wave, base, scan, dmg, gr, gg, gb, out, alpha):
    asp = w / h
    for j in prange(h):
        for i in range(w):
            sx = (2 * (i + 0.5) / w - 1) * th * asp; sy = (1 - 2 * (j + 0.5) / h) * th
            dx = fx + sx * rx + sy * ux; dy = fy + sx * ry + sy * uy; dz = fz + sx * rz + sy * uz
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            # bounding sphere r = 1.25
            b = px * dx + py * dy + pz * dz; c = px * px + py * py + pz * pz - 1.25 * 1.25
            disc = b * b - c
            if disc < 0:
                continue
            tt = max(0.0, -b - math.sqrt(disc)); tmax = -b + math.sqrt(disc)
            hit = False
            for _ in range(160):
                x = px + dx * tt; y = py + dy * tt; z = pz + dz * tt
                d = sdf(x, y, z)
                if d < 0.0012:
                    hit = True; break
                tt += d * 0.7
                if tt > tmax: break
            if not hit: continue
            nx, ny, nz = normal(x, y, z)
            g = groove(x, y, z)
            # lights: warm key from upper-left-front, cool rim from behind
            k1 = max(0.0, nx * -0.5 + ny * 0.65 + nz * 0.57)
            k2 = max(0.0, nx * 0.6 + ny * 0.2 - nz * 0.77)
            vd = -(dx * nx + dy * ny + dz * nz)
            rim = (1 - max(0.0, vd)) ** 3
            occ = 1.0 - 0.55 * g
            br = 0.80; bg = 0.56; bb = 0.55
            sss = 0.22 * (1 - k1)
            r = br * (0.08 + 0.95 * k1) * occ + 0.20 * k2 + sss * 0.9
            gg_ = bg * (0.08 + 0.95 * k1) * occ + 0.30 * k2 + sss * 0.25
            b_ = bb * (0.10 + 0.95 * k1) * occ + 0.45 * k2 + sss * 0.25
            # specular (wet tissue)
            hx = -0.5 - dx; hy = 0.65 - dy; hz = 0.57 - dz; hl = math.sqrt(hx * hx + hy * hy + hz * hz)
            spec = max(0.0, (nx * hx + ny * hy + nz * hz) / hl) ** 40 * 0.35 * (1 - g)
            r += spec; gg_ += spec; b_ += spec
            r += rim * 0.25; gg_ += rim * 0.32; b_ += rim * 0.45
            # activity
            u = (z + 0.95) / 1.9                       # 1 = front
            region = min(1.0, max(0.0, (u - (1.0 - act * 1.05)) / 0.06))
            wv = (0.5 + 0.5 * math.sin((x * 3.1 + y * 4.0 + z * 5.0) * 3.0 - t * 6.0)) ** 10
            wv2 = (0.5 + 0.5 * math.sin((x * -4.0 + y * 2.0 + z * 3.0) * 2.6 - t * 4.7)) ** 10
            sp = tri(SPARK, x * 0.9 + 0.1 * math.sin(t), y * 0.9, z * 0.9 + 0.1 * math.cos(t * 0.7))
            spark = max(0.0, (sp - 0.55) * 9.0) * (0.6 + 0.4 * math.sin(t * 9 + sp * 40))
            e = region * (base + 0.9 * wv + 0.9 * spark) + wave * (0.3 * (wv + wv2) + 1.1 * spark)
            e *= (1.0 - 0.75 * g)                    # gyri glow, sulci darker
            r += gr * e * 1.1; gg_ += gg * e * 1.1; b_ += gb * e * 1.1
            # scanner sweep (top -> bottom): scanned part shows activity heat-map, bright scan line
            if scan > -5.0:
                if y > scan:
                    hv = max(0.0, (sp - 0.42) * 2.6) * (1.0 - 0.6 * g)
                    hv = min(1.0, hv * (0.8 + 0.2 * math.sin(t * 4 + sp * 30)))
                    r += 1.6 * hv; gg_ += 1.6 * hv * hv * 0.9 + 0.25 * hv; b_ += 0.15 * hv
                ln = math.exp(-((y - scan) / 0.028) ** 2)
                r += 0.6 * ln; gg_ += 2.2 * ln; b_ += 2.0 * ln
            # damaged area (left speech/temporal region): dark lesion with pulsing red rim
            if dmg > 0.0:
                dd = math.sqrt((x - 0.38) ** 2 + (y + 0.02) ** 2 + (z - 0.32) ** 2) / 0.24
                if dd < 1.25:
                    core = min(1.0, max(0.0, (1.0 - dd) * 4.0)) * dmg
                    r = r * (1 - core) + 0.10 * core; gg_ = gg_ * (1 - core) + 0.02 * core; b_ = b_ * (1 - core) + 0.03 * core
                    ring = math.exp(-((dd - 1.0) / 0.12) ** 2) * dmg * (0.7 + 0.3 * math.sin(t * 6))
                    r += 2.2 * ring; gg_ += 0.25 * ring; b_ += 0.15 * ring
            out[j, i, 0] = r; out[j, i, 1] = gg_; out[j, i, 2] = b_
            alpha[j, i] = 1.0

def render(t, yaw, pitch, dist=3.0, act=0.0, wave=0.0, w=540, h=960, fov_deg=40, glow=(0.2, 0.95, 0.85), target=(0, 0.0, 0), base=0.05, scan=-9.0, dmg=0.0):
    cy, sy = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    p = np.array([dist * cp * sy, dist * sp, dist * cp * cy]) + np.array(target)
    f = np.array(target, float) - p; f /= np.linalg.norm(f)
    up = np.array([0, 1.0, 0]); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    out = np.zeros((h, w, 3), np.float32); alpha = np.zeros((h, w), np.float32)
    _render(w, h, *p, *f, *r, *u, math.tan(math.radians(fov_deg) / 2), float(t), float(act), float(wave), float(base), float(scan), float(dmg), *glow, out, alpha)
    return out, alpha

def background(W, H, t, seed=4, n=220, tint=(0.02, 0.05, 0.09)):
    ys = np.linspace(0, 1, H)[:, None, None]
    bg = np.ones((H, W, 3), np.float32) * np.array(tint) * (0.6 + 0.8 * (1 - ys))
    yy, xx = np.mgrid[0:H, 0:W]
    bg += np.exp(-(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H * 0.55) / (H * 0.35)) ** 2))[..., None] * np.array([0.03, 0.10, 0.12])
    r = np.random.default_rng(seed); lay = np.zeros((H, W, 3), np.float32)
    for k in range(n):
        x = (r.random() * W + 6 * t * (r.random() - 0.5) * 10) % W; y = (r.random() * H - t * (8 + 30 * r.random())) % H
        rad = int(1 + r.random() ** 4 * 9); a = 0.15 + 0.6 * r.random() ** 2
        cv2.circle(lay, (int(x), int(y)), rad, (0.3 * a, 0.9 * a, 0.85 * a), -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 2.0)
    return bg + lay
