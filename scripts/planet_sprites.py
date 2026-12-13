"""Procedural planet sprites (RGBA uint8 PIL) for 2D compositing — Dec 2026.
sprite(kind, R, light=(-0.6,0.45,0.66), seed=0, rot=0.0) -> PIL RGBA of size (2R+2pad)^2, centre at (R+pad, R+pad).
kinds: mercury venus earth mars jupiter saturn uranus neptune moon. Saturn rings: rings(R, tilt) -> PIL RGBA (behind/front halves).
Textures are artistic (bands/noise), cached as equirect float arrays 1024x512."""
import numpy as np, cv2, math
from PIL import Image

TW, TH = 1024, 512
_T = {}

def _fbm(seed, oct=6, start=2, g=0.55):
    r = np.random.default_rng(seed); out = np.zeros((TH, TW), np.float32); a = 1.0
    for o in range(oct):
        s = 2 ** (o + start); n = r.random((max(2, s // 2), s)).astype(np.float32)
        up = cv2.resize(np.concatenate([n, n, n], 1), (3 * TW, TH), interpolation=cv2.INTER_CUBIC)[:, TW:2 * TW]
        out += a * up; a *= g
    return (out - out.min()) / (out.max() - out.min() + 1e-6)

LAT = (0.5 - (np.arange(TH) + 0.5) / TH)[:, None] * 180 + np.zeros((1, TW))

def _bands(table, seed, warp=3.0, streak=0.08):
    lats = np.array([t[0] for t in table], float); cols = np.array([t[1] for t in table], float) / 255
    w = _fbm(seed, 6, 2); w2 = _fbm(seed + 3, 5, 4)
    lw = LAT + warp * (w - 0.5) * 2 + warp * 0.5 * (w2 - 0.5)
    out = np.stack([np.interp(lw, lats, cols[:, c]) for c in range(3)], -1)
    st = _fbm(seed + 7, 5, 5)
    return np.clip(out * (1 + streak * (st[..., None] - 0.5) * 2), 0, 1).astype(np.float32)

def tex(kind):
    if kind in _T: return _T[kind]
    if kind == "mercury":
        n = _fbm(11, 7, 2); c = _fbm(12, 4, 5)
        base = 0.42 + 0.28 * n + 0.12 * (c > 0.72)
        t = np.stack([base * 1.0, base * 0.96, base * 0.92], -1)
    elif kind == "moon":
        n = _fbm(21, 7, 2); m = _fbm(22, 4, 1)
        base = 0.55 + 0.25 * n - 0.22 * np.clip((m - 0.55) * 3, 0, 1)
        t = np.stack([base, base, base * 0.98], -1)
    elif kind == "venus":
        t = _bands([(-90, (205, 170, 110)), (-40, (232, 205, 150)), (0, (240, 220, 170)), (35, (226, 196, 140)), (90, (200, 165, 105))], 31, 9, 0.12)
    elif kind == "mars":
        n = _fbm(41, 7, 2); d = _fbm(42, 5, 2)
        base = np.stack([0.72 + 0.12 * n, 0.36 + 0.1 * n, 0.20 + 0.06 * n], -1)
        dark = np.clip((d - 0.55) * 3.5, 0, 1)[..., None]
        t = base * (1 - 0.45 * dark)
        cap = np.clip((np.abs(LAT) - 76) / 6, 0, 1)[..., None]
        t = t * (1 - cap) + np.array([0.95, 0.93, 0.9]) * cap
    elif kind == "jupiter":
        try:
            import jupiter3d as J
            t = cv2.resize(J.jupiter_texture().astype(np.float32) / 255, (TW, TH), interpolation=cv2.INTER_AREA)
        except Exception:
            t = _bands([(-90, (120, 118, 122)), (-20, (236, 222, 196)), (-10, (178, 120, 82)), (0, (236, 222, 196)), (12, (150, 95, 65)), (90, (120, 118, 122))], 51, 2, 0.1)
    elif kind == "saturn":
        t = _bands([(-90, (150, 150, 140)), (-60, (196, 178, 140)), (-30, (226, 205, 160)), (-10, (236, 218, 172)), (0, (230, 206, 150)),
                    (12, (214, 186, 132)), (25, (232, 212, 165)), (45, (205, 180, 130)), (70, (176, 168, 140)), (90, (140, 150, 160))], 61, 1.6, 0.06)
    elif kind == "uranus":
        t = _bands([(-90, (150, 215, 222)), (-30, (168, 226, 232)), (0, (176, 230, 236)), (40, (160, 222, 230)), (90, (190, 236, 240))], 71, 1.0, 0.03)
    elif kind == "neptune":
        t = _bands([(-90, (40, 70, 160)), (-50, (60, 100, 200)), (-22, (52, 88, 190)), (0, (70, 115, 215)), (30, (62, 105, 205)), (90, (45, 75, 170))], 81, 2.0, 0.08)
        lon = np.linspace(-180, 180, TW)[None, :]; dd = np.sqrt(((lon - 40) / 14) ** 2 + ((LAT + 22) / 6) ** 2)
        t = t * (1 - 0.45 * np.clip(1.1 - dd, 0, 1)[..., None])
    elif kind == "earth":
        n = _fbm(91, 7, 1); cl = _fbm(92, 6, 3)
        land = np.clip((n - 0.56) * 9, 0, 1)[..., None]
        ocean = np.array([0.05, 0.16, 0.42]) * (0.8 + 0.3 * _fbm(93, 4, 2))[..., None]
        green = np.array([0.18, 0.36, 0.14]) * (1 - np.clip((np.abs(LAT) - 10) / 30, 0, 1))[..., None] + np.array([0.55, 0.45, 0.28]) * np.clip((np.abs(LAT) - 10) / 30, 0, 1)[..., None]
        t = ocean * (1 - land) + green * land
        ice = np.clip((np.abs(LAT) - 70) / 6, 0, 1)[..., None]; t = t * (1 - ice) + 0.95 * ice
        c = np.clip((cl - 0.5) * 2.6, 0, 1)[..., None] * 0.8; t = t * (1 - c) + 0.97 * c
    else:
        t = np.full((TH, TW, 3), 0.5, np.float32)
    _T[kind] = t.astype(np.float32); return _T[kind]

def sprite(kind, R, light=(-0.6, 0.45, 0.66), seed=0, rot=0.0, tilt=0.0, atmo=None, amb=0.06):
    R = max(2.0, float(R)); pad = int(R * 0.12) + 3; S = int(2 * (R + pad)); c = R + pad
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
    sx = (xs + 0.5 - c) / R; sy = -(ys + 0.5 - c) / R; r2 = sx * sx + sy * sy; sz = np.sqrt(np.clip(1 - r2, 0, 1))
    ct, st_ = math.cos(tilt), math.sin(tilt)
    bx = sx * ct + sy * st_; by = -sx * st_ + sy * ct
    lat = np.arcsin(np.clip(by, -1, 1)); lon = np.arctan2(bx, sz) + rot
    u = ((lon / (2 * math.pi) + 0.5) % 1.0 * TW).astype(np.float32); v = np.clip((0.5 - lat / math.pi) * TH, 0, TH - 1).astype(np.float32)
    T = cv2.remap(tex(kind), u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    L = np.array(light, float); L /= np.linalg.norm(L)
    ndl = sx * L[0] + sy * L[1] + sz * L[2]
    gas = kind in ("jupiter", "saturn", "uranus", "neptune", "venus")
    dif = np.clip(ndl, 0, 1) ** (0.75 if gas else 0.95)
    limb = (0.55 + 0.45 * sz) if gas else 1.0
    rgb = T * (dif * 1.25 * limb + amb)[..., None]
    if atmo is None: atmo = {"venus": (1, .9, .7), "uranus": (.6, .95, 1), "neptune": (.4, .6, 1), "earth": (.35, .6, 1)}.get(kind)
    rr = np.sqrt(r2)
    if atmo is not None:
        rim = (1 - sz) ** 2.2 * np.clip(ndl + 0.3, 0, 1)
        rgb = rgb + np.array(atmo) * rim[..., None] * 0.45
    a = np.clip((1 - rr) * R + 0.5, 0, 1)
    if atmo is not None:
        halo = np.exp(-np.clip(rr - 1, 0, None) / 0.035) * (rr >= 1) * np.clip((sx * L[0] + sy * L[1]) / np.maximum(rr, 1e-3) * 0.6 + 0.5, 0, 1)
        out = np.zeros((S, S, 4), np.float32)
        out[..., :3] = rgb * a[..., None] + np.array(atmo) * halo[..., None] * 0.6 * (1 - a[..., None])
        out[..., 3] = np.maximum(a, halo * 0.6)
        out[..., :3] = out[..., :3] / np.maximum(out[..., 3:], 1e-4)
    else:
        out = np.dstack([rgb, a])
    out = np.clip(out, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA"), (c, c)

def rings(R, tilt_y=0.16, light=(-0.6, 0.45, 0.66)):
    """Saturn ring ellipse layer centred at (cx,cy)=centre of returned image; returns (back, front, centre)."""
    Ro, Ri = 2.27 * R, 1.24 * R; Sw, Sh = int(2 * Ro + 8), int(2 * Ro * tilt_y + 8); cx, cy = Sw / 2, Sh / 2
    ys, xs = np.mgrid[0:Sh, 0:Sw].astype(np.float32)
    dx = (xs + 0.5 - cx); dy = (ys + 0.5 - cy) / tilt_y; d = np.sqrt(dx * dx + dy * dy) / R
    prof = np.interp(d, [1.22, 1.25, 1.52, 1.55, 1.95, 1.99, 2.03, 2.24, 2.28], [0, .55, .65, .25, .9, .05, .7, .6, 0])
    n = 0.85 + 0.15 * np.sin(d * 90) * np.sin(d * 37)
    col = np.stack([0.93 * n, 0.85 * n, 0.68 * n], -1)
    a = np.clip(prof, 0, 1) * 0.92
    # planet shadow on rings (behind the planet, to the right of light)
    sh = (np.abs(dy / R) < 1.0) & (dx > 0) & (np.sqrt(dx ** 2 + (dy) ** 2) > R) & (np.abs(dy) < R * 0.98)
    col = col * np.where(sh, 0.35, 1.0)[..., None]
    img = np.dstack([col, a]); img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    back = img.copy(); back[int(cy):, :, 3] = 0
    front = img.copy(); front[:int(cy), :, 3] = 0
    return Image.fromarray(back, "RGBA"), Image.fromarray(front, "RGBA"), (cx, cy)
