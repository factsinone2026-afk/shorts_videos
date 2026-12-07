"""Black hole renderer (numba, CPU): photons traced through Schwarzschild geometry (units r_s = 1) with the
h^2/r^5 light-bending equation, thin Keplerian accretion disk (temperature profile, rotating noise, Doppler beaming,
gravitational redshift), lensed star/nebula sky. Plus helpers for a procedural Earth (normal / frozen) and the Sun.

    render(cam_dist, incl_deg, az_deg, t, w, h, fov_deg, disk=True, roll=0) -> float RGB
"""
import numpy as np, math, cv2
from numba import njit, prange

SW, SH = 2048, 1024
def _sky():
    r = np.random.default_rng(7)
    img = np.zeros((SH, SW, 3), np.float32)
    def fbm(seed, oct=7):
        rr = np.random.default_rng(seed); o = np.zeros((SH, SW), np.float32); a = 1.0
        for k in range(oct):
            s = 4 * 2 ** k; g = rr.random((max(2, s // 2), s)).astype(np.float32); g = np.concatenate([g, g[:, :1]], 1)
            o += a * cv2.resize(g, (SW + SW // s + 1, SH), interpolation=cv2.INTER_CUBIC)[:, :SW]; a *= 0.55
        return (o - o.min()) / (o.max() - o.min())
    lat = (0.5 - (np.arange(SH) + 0.5) / SH)[:, None] * math.pi
    band = np.exp(-((lat - 0.35 * np.sin(np.linspace(0, 2 * math.pi, SW))[None, :]) / 0.28) ** 2)
    n1, n2 = fbm(1), fbm(2)
    neb = np.clip((n1 - 0.45) * 2.2, 0, 1) * band
    img += neb[..., None] * np.array([0.10, 0.06, 0.16]) + (np.clip((n2 - 0.5) * 2, 0, 1) * band)[..., None] * np.array([0.03, 0.06, 0.12])
    dust = np.clip((fbm(3) - 0.55) * 3, 0, 1) * band
    img *= (1 - 0.7 * dust[..., None])
    n = 26000
    ys = r.integers(0, SH, n); xs = r.integers(0, SW, n)
    b = r.random(n) ** 10 * 2.5 + 0.06
    c = np.stack([0.8 + 0.2 * r.random(n), 0.85 + 0.15 * r.random(n), np.ones(n)], 1)
    hot = r.random(n) < 0.15; c[hot] = [1.0, 0.85, 0.65]
    np.add.at(img, (ys, xs), c * b[:, None])
    img = img + cv2.GaussianBlur(img, (0, 0), 1.2) * 0.8
    return img.astype(np.float32)
SKY = _sky()

def _disk_noise():
    r = np.random.default_rng(11); N = 1024
    o = np.zeros((256, N), np.float32); a = 1.0
    for k in range(7):
        s = 4 * 2 ** k; g = r.random((max(2, s // 4), s)).astype(np.float32); g = np.concatenate([g, g[:, :1]], 1)
        o += a * cv2.resize(g, (N + N // s + 1, 256), interpolation=cv2.INTER_CUBIC)[:, :N]; a *= 0.6
    o = (o - o.min()) / (o.max() - o.min())
    # streaky along the orbit direction
    o = cv2.GaussianBlur(o, (31, 1), 0)
    return o.astype(np.float32)
DN = _disk_noise()

@njit(cache=True, fastmath=True)
def sky_sample(S, dx, dy, dz):
    lon = math.atan2(dx, -dz); lat = math.asin(max(-1.0, min(1.0, dy)))
    u = (lon / (2 * math.pi) + 0.5) * S.shape[1]; v = (0.5 - lat / math.pi) * S.shape[0]
    i = int(u) % S.shape[1]; j = min(S.shape[0] - 1, max(0, int(v)))
    return S[j, i, 0], S[j, i, 1], S[j, i, 2]

@njit(cache=True, fastmath=True)
def disk_emit(D, x, z, t, rin, rout, vx_ph, vy_ph, vz_ph):
    r = math.sqrt(x * x + z * z)
    if r < rin or r > rout: return 0.0, 0.0, 0.0, 0.0
    phi = math.atan2(z, x)
    om = 1.0 / (math.sqrt(2.0) * r ** 1.5)          # Keplerian (r_s = 1, GM = 1/2)
    ph = (phi - om * t * 6.0) / (2 * math.pi)
    u = (ph % 1.0) * D.shape[1]; v = (r - rin) / (rout - rin) * (D.shape[0] - 1)
    n = D[int(v), int(u) % D.shape[1]]
    temp = (r / rin) ** -0.75 * (1 - math.sqrt(rin / r)) ** 0.25 * 3.4
    # orbital velocity (approx) and Doppler factor towards the observer (photon travels opposite to traced ray)
    vel = min(0.6, math.sqrt(0.5 / max(r - 1.0, 0.3)))
    tx = -math.sin(phi); tz = math.cos(phi)
    cosang = -(tx * vx_ph + tz * vz_ph)
    g = 1.0 / ((1.0 / math.sqrt(1 - vel * vel)) * (1 - vel * cosang))
    g *= math.sqrt(max(0.05, 1 - 1.0 / r))          # gravitational redshift
    I = temp * (0.15 + 1.6 * n ** 1.6) * g ** 3
    edge = min(1.0, (r - rin) / 0.6) * min(1.0, (rout - r) / (0.35 * rout))
    I *= edge
    # colour: hotter/bluer when boosted
    T = min(1.0, temp * g * 0.6)
    cr = 1.0; cg = 0.28 + 0.62 * T; cb = 0.06 + 0.75 * T * T
    a = min(1.0, edge * (0.35 + 0.65 * n) * 1.2)
    return I * cr, I * cg, I * cb, a

@njit(parallel=True, cache=True, fastmath=True)
def _trace(S, D, w, h, px, py, pz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th, t, disk, rin, rout, out):
    asp = w / h
    for j in prange(h):
        for i in range(w):
            sx = (2 * (i + 0.5) / w - 1) * th * asp; sy = (1 - 2 * (j + 0.5) / h) * th
            dx = fx + sx * rx + sy * ux; dy = fy + sx * ry + sy * uy; dz = fz + sx * rz + sy * uz
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            x = px; y = py; z = pz
            hx = y * dz - z * dy; hy = z * dx - x * dz; hz = x * dy - y * dx
            h2 = hx * hx + hy * hy + hz * hz
            cr = 0.0; cg = 0.0; cb = 0.0; trans = 1.0; captured = False
            for _ in range(900):
                r2 = x * x + y * y + z * z; r = math.sqrt(r2)
                if r < 1.0:
                    captured = True; break
                if r > 80.0 and (x * dx + y * dy + z * dz) > 0: break
                dt = min(2.0, max(0.015, 0.06 * (r - 0.9)))
                # velocity Verlet with a = -1.5 h^2 x / r^5
                k = -1.5 * h2 / (r2 * r2 * r)
                vx = dx + 0.5 * dt * k * x; vy = dy + 0.5 * dt * k * y; vz = dz + 0.5 * dt * k * z
                nx = x + dt * vx; ny = y + dt * vy; nz = z + dt * vz
                r2n = nx * nx + ny * ny + nz * nz; rn = math.sqrt(r2n)
                kn = -1.5 * h2 / (r2n * r2n * rn)
                dx = vx + 0.5 * dt * kn * nx; dy = vy + 0.5 * dt * kn * ny; dz = vz + 0.5 * dt * kn * nz
                if disk and (y > 0) != (ny > 0):
                    f = y / (y - ny); hxp = x + (nx - x) * f; hzp = z + (nz - z) * f
                    dn = math.sqrt(dx * dx + dy * dy + dz * dz)
                    er, eg, eb, a = disk_emit(D, hxp, hzp, t, rin, rout, dx / dn, dy / dn, dz / dn)
                    if a > 0:
                        cr += trans * er * a; cg += trans * eg * a; cb += trans * eb * a; trans *= (1 - a * 0.92)
                        if trans < 0.02: break
                x = nx; y = ny; z = nz
            if not captured and trans > 0.02:
                dn = math.sqrt(dx * dx + dy * dy + dz * dz)
                br, bg, bb = sky_sample(S, dx / dn, dy / dn, dz / dn)
                cr += trans * br; cg += trans * bg; cb += trans * bb
            out[j, i, 0] = cr; out[j, i, 1] = cg; out[j, i, 2] = cb

def render(dist, incl_deg, az_deg, t, w=540, h=960, fov_deg=48, disk=True, roll=0.0, rin=3.0, rout=10.0, target=(0, 0, 0)):
    inc = math.radians(incl_deg); az = math.radians(az_deg)
    p = np.array([dist * math.sin(inc) * math.sin(az), dist * math.cos(inc), dist * math.sin(inc) * math.cos(az)])
    f = np.array(target, float) - p; f /= np.linalg.norm(f)
    up = np.array([math.sin(roll), math.cos(roll), 0.0])
    rgt = np.cross(f, up); rgt /= np.linalg.norm(rgt); u = np.cross(rgt, f)
    out = np.zeros((h, w, 3), np.float32)
    _trace(SKY, DN, w, h, *p, *f, *rgt, *u, math.tan(math.radians(fov_deg) / 2), float(t), bool(disk), rin, rout, out)
    return out

# ---------------- Earth / Sun overlays (output resolution) ----------------
def _earth_tex():
    r = np.random.default_rng(21); EW, EH = 1024, 512
    def fbm(seed, oct=8, g_=0.55):
        rr = np.random.default_rng(seed); o = np.zeros((EH, EW), np.float32); a = 1.0
        for k in range(oct):
            s = 3 * 2 ** k; g = rr.random((max(2, s // 2), s)).astype(np.float32); g = np.concatenate([g, g[:, :1]], 1)
            o += a * cv2.resize(g, (EW + EW // s + 1, EH), interpolation=cv2.INTER_CUBIC)[:, :EW]; a *= g_
        return (o - o.min()) / (o.max() - o.min())
    lat = (0.5 - (np.arange(EH) + 0.5) / EH)[:, None] * math.pi
    land = fbm(1) > 0.56
    hgt = fbm(2)
    col = np.where(land[..., None], np.stack([0.22 + 0.25 * hgt, 0.32 + 0.12 * hgt, 0.12 + 0.05 * hgt], -1), np.array([0.02, 0.09, 0.22]) * (0.8 + 0.4 * fbm(3))[..., None])
    ice = np.abs(lat) > 1.15
    col[np.broadcast_to(ice, (EH, EW))] = [0.9, 0.93, 0.97]
    cl = np.clip((fbm(4, g_=0.62) - 0.58) * 2.8, 0, 1)
    return col.astype(np.float32), cl.astype(np.float32)
ETEX, ECL = _earth_tex()

def sphere(W, H, cx, cy, R, rot, light, frozen=0.0):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xs - cx) / R; ny = -(ys - cy) / R; r2 = nx * nx + ny * ny; nz = np.sqrt(np.clip(1 - r2, 0, 1))
    lat = np.arcsin(np.clip(ny, -1, 1)); lon = np.arctan2(nx, nz) + rot
    u = ((lon / (2 * math.pi) + 0.5) % 1.0) * ETEX.shape[1]; v = (0.5 - lat / math.pi) * ETEX.shape[0]
    col = cv2.remap(ETEX, u.astype(np.float32), np.clip(v, 0, ETEX.shape[0] - 1).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    cl = cv2.remap(ECL, ((u + 40) % ETEX.shape[1]).astype(np.float32), np.clip(v, 0, ETEX.shape[0] - 1).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    ice = np.array([0.75, 0.82, 0.92]) * (0.8 + 0.2 * cl[..., None])
    col = col * (1 - frozen) + ice * frozen
    col = col * (1 - cl[..., None] * (1 - 0.5 * frozen)) + cl[..., None] * (1 - 0.5 * frozen)
    lx, ly, lz = light; ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    ndl = (nx * lx + ny * ly + nz * lz) / ln
    sh = np.clip(ndl, 0, 1) * 1.3 + 0.012
    rgb = col * sh[..., None]
    rim = (1 - nz) ** 2.5
    rgb += np.array([0.15, 0.35, 0.9]) * (rim * np.clip(ndl + 0.25, 0, 1) * (1 - 0.7 * frozen))[..., None]
    rr = np.sqrt(r2); halo = np.exp(-np.clip(rr - 1, 0, None) / 0.02) * (rr >= 1) * np.clip(((nx * lx + ny * ly) / ln / np.maximum(rr, 1e-3)) + 0.3, 0, 1)
    rgb = rgb * (r2 < 1)[..., None] + np.array([0.2, 0.45, 1.0]) * (halo * 0.7 * (1 - 0.8 * frozen))[..., None]
    a = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
    return rgb, a

def sun(W, H, cx, cy, R, t=0.0):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) / max(R, 1e-3)
    mu = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    gran = 0.92 + 0.08 * np.sin(xs * 0.09 + t * 2 + np.sin(ys * 0.07)) * np.sin(ys * 0.08 - t * 1.5)
    disk = (rr < 1) * (0.45 + 0.55 * mu ** 0.6) * gran
    rgb = np.stack([2.6 * disk, 1.7 * disk, 0.8 * disk], -1)
    glow = np.exp(-np.clip(rr - 1, 0, None) * 2.2) * (rr >= 1) * 0.9 + np.exp(-np.clip(rr - 1, 0, None) * 0.5) * (rr >= 1) * 0.25
    rgb += np.stack([1.4 * glow, 0.75 * glow, 0.3 * glow], -1)
    a = np.clip((1 - rr) * R * 0.8 + 0.5, 0, 1)
    return rgb.astype(np.float32), a
