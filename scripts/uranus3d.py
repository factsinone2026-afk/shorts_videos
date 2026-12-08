"""Procedural 3D Uranus (pale cyan, faint bands, bright polar hood, haze limb) with its dark narrow rings.
    planet(img, cx, cy, R, north, view, light, rings=True)  composites into float img (in place, orthographic)
       north = world direction of the spin axis; view = rows (right, up, toward camera); light = toward the Sun
Uses moon_globe for stars / sun_glow / post / view_basis / frame_basis.
"""
import numpy as np, math, cv2

def _noise(seed, n=512):
    r = np.random.default_rng(seed); out = np.zeros(n, np.float32); a = 1.0
    for o in range(6):
        k = 6 * 2 ** o; g = r.random(k + 1).astype(np.float32)
        out += a * np.interp(np.linspace(0, k, n), np.arange(k + 1), g); a *= 0.55
    return (out - out.min()) / (out.max() - out.min())
BAND = _noise(11)            # brightness vs latitude (very subtle)

RINGS = [(1.64, 0.010, 0.35), (1.68, 0.008, 0.30), (1.72, 0.009, 0.33), (1.84, 0.012, 0.40),
         (1.87, 0.010, 0.38), (1.90, 0.010, 0.42), (2.00, 0.030, 0.95)]   # radius (R), half width, opacity (epsilon ring last)

def planet(img, cx, cy, R, north, view, light, rings=True, ring_gain=0.75):
    H, W = img.shape[:2]
    n = np.array(north, float); n /= np.linalg.norm(n)
    L = np.array(light, float); L /= np.linalg.norm(L)
    ext = 2.08 if rings else 1.02
    x0, x1 = max(0, int(cx - R * ext)), min(W, int(cx + R * ext) + 1)
    y0, y1 = max(0, int(cy - R * ext)), min(H, int(cy + R * ext) + 1)
    if x0 >= x1 or y0 >= y1: return
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    sx = (xs - cx) / R; sy = -(ys - cy) / R; r2 = sx * sx + sy * sy
    disc = r2 < 1; sz = np.sqrt(np.clip(1 - r2, 0, 1))
    P0 = sx[..., None] * view[0] + sy[..., None] * view[1]
    # ---- rings (plane through the centre, normal = north), behind part first
    if rings:
        vn = view[2] @ n
        if abs(vn) < 1e-3: vn = 1e-3
        zr = -(P0 @ n) / vn
        Pr = P0 + zr[..., None] * view[2]
        rr = np.linalg.norm(Pr, axis=-1)
        a = np.zeros_like(rr)
        for rad, hw, op in RINGS:
            a = np.maximum(a, op * np.clip(1 - np.abs(rr - rad) / (hw + 0.6 / R), 0, 1))
        a *= ring_gain * min(1.0, abs(vn) * 4 + 0.35)
        # planet shadow on the rings
        lit = np.ones_like(rr)
        pl = Pr - (Pr @ L)[..., None] * L
        lit = np.where(((Pr @ L) < 0) & (np.linalg.norm(pl, axis=-1) < 1), 0.15, 1.0)
        rcol = np.array([0.42, 0.48, 0.54], np.float32) * (0.35 + 0.65 * lit)[..., None]
        behind = disc & (zr < sz)
        ab = (a * ~behind)[..., None]
        back = (zr < 0)[..., None]
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - ab * back) + rcol * ab * back
    # ---- planet
    nw = sx[..., None] * view[0] + sy[..., None] * view[1] + sz[..., None] * view[2]
    lat = np.arcsin(np.clip(nw @ n, -1, 1))
    li = np.clip(((lat / math.pi + 0.5) * (len(BAND) - 1)).astype(int), 0, len(BAND) - 1)
    band = BAND[li]
    pol = np.clip((np.abs(lat) - 0.95) / 0.35, 0, 1)
    base = np.array([0.26, 0.58, 0.66], np.float32)
    col = base * (0.9 + 0.18 * band)[..., None] + np.array([0.12, 0.10, 0.06]) * pol[..., None]
    ndl = nw @ L
    dif = np.clip(ndl, 0, 1) ** 0.85 * (0.65 + 0.35 * sz)
    term = np.clip((ndl + 0.06) / 0.12, 0, 1)
    rgb = col * (dif * term * 1.7 + 0.004)[..., None]
    rim = (1 - sz) ** 2.2
    rgb += np.array([0.25, 0.55, 0.75]) * (rim * np.clip(ndl + 0.2, 0, 1) * 0.55)[..., None]
    rr0 = np.sqrt(r2); alpha = np.clip((1 - rr0) * R * 0.8 + 0.5, 0, 1)[..., None]
    halo = np.exp(-np.clip(rr0 - 1, 0, None) / 0.025) * (rr0 >= 1) * np.clip((sx * (L @ view[0]) + sy * (L @ view[1])) / np.maximum(rr0, 1e-3) * 0.8 + 0.4, 0, 1)
    img[y0:y1, x0:x1] += np.array([0.25, 0.6, 0.8]) * halo[..., None] * 0.5
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - alpha) + rgb * alpha
    # ---- front rings
    if rings:
        af = (a * ~behind * (zr >= 0))[..., None]
        img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - af) + rcol * af
