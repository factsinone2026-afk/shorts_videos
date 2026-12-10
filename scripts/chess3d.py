"""3D chess renderer (numba SDF ray-marching): Staunton-like pieces (solids of revolution + knight head, king cross,
rook crenels, bishop slit), glossy lacquered wood board with reflections, soft shadows, AO, square highlights,
one freely moving piece (for move animation). Board squares are 1x1, a1 at x=0..1, z=0..1 (files along +x,
ranks along +z), board top at y=0.

    render(cells, cam_pos, cam_target, w, h, fov, moving=None, hl=(), light=...) -> float RGB
      cells: int array (8, 8) [rank, file] piece code: 0 empty, 1..6 = P N B R Q K white, 7..12 black
      moving: (code, x, y, z) or None   (x, z = square centre coords, y = lift)
      hl: list of (file, rank, r, g, b) highlighted squares
"""
import numpy as np, math
from numba import njit, prange

# radius profiles (y, r) for solids of revolution; heights in square units
PROF = {
    1: [(0, .30), (.05, .30), (.08, .25), (.11, .25), (.13, .19), (.30, .12), (.33, .16), (.36, .11), (.42, .10)],           # pawn (+ ball)
    2: [(0, .32), (.05, .32), (.08, .27), (.11, .27), (.14, .22), (.22, .20)],                                                  # knight base
    3: [(0, .31), (.05, .31), (.08, .26), (.11, .26), (.14, .20), (.40, .11), (.43, .17), (.46, .11), (.56, .15), (.66, .12), (.74, .04)],  # bishop
    4: [(0, .33), (.05, .33), (.08, .28), (.11, .28), (.14, .23), (.42, .19), (.46, .25), (.60, .25)],                         # rook
    5: [(0, .34), (.05, .34), (.08, .29), (.11, .29), (.15, .22), (.52, .12), (.56, .20), (.60, .13), (.72, .20), (.80, .23), (.84, .16)],  # queen
    6: [(0, .35), (.05, .35), (.08, .30), (.11, .30), (.15, .23), (.58, .13), (.62, .21), (.66, .14), (.80, .21), (.88, .22), (.90, .14)],  # king
}
HMAX = {1: .42, 2: .22, 3: .74, 4: .60, 5: .84, 6: .90}
NPT = 12
PY = np.zeros((7, NPT), np.float64); PR = np.zeros((7, NPT), np.float64); PN = np.zeros(7, np.int64)
for k, pts in PROF.items():
    PN[k] = len(pts)
    for i, (y, r) in enumerate(pts): PY[k, i] = y; PR[k, i] = r
HM = np.zeros(7); [HM.__setitem__(k, v) for k, v in HMAX.items()]

@njit(fastmath=True)
def prof_r(k, y):
    n = PN[k]
    if y <= PY[k, 0]: return PR[k, 0]
    for i in range(1, n):
        if y <= PY[k, i]:
            f = (y - PY[k, i - 1]) / (PY[k, i] - PY[k, i - 1] + 1e-9)
            return PR[k, i - 1] * (1 - f) + PR[k, i] * f
    return PR[k, n - 1]

@njit(fastmath=True)
def sd_box(x, y, z, bx, by, bz):
    qx = abs(x) - bx; qy = abs(y) - by; qz = abs(z) - bz
    ox = max(qx, 0.0); oy = max(qy, 0.0); oz = max(qz, 0.0)
    return math.sqrt(ox * ox + oy * oy + oz * oz) + min(max(qx, max(qy, qz)), 0.0)

@njit(fastmath=True)
def ellip3(x, y, z, rx, ry, rz):
    k0 = math.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2)
    k1 = math.sqrt((x / rx ** 2) ** 2 + (y / ry ** 2) ** 2 + (z / rz ** 2) ** 2)
    return k0 * (k0 - 1.0) / max(k1, 1e-6)

@njit(fastmath=True)
def smin2(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


# knight silhouette polygon (z forward, y up)
KP = np.array([(-0.17, 0.16), (0.15, 0.16), (0.17, 0.30), (0.10, 0.42), (0.20, 0.47), (0.29, 0.52), (0.30, 0.60),
               (0.24, 0.66), (0.13, 0.74), (0.07, 0.83), (0.02, 0.90), (-0.03, 0.84), (-0.09, 0.79), (-0.17, 0.66),
               (-0.21, 0.48), (-0.21, 0.30)], np.float64)
KN = len(KP)

@njit(fastmath=True)
def poly_sd(px, py):
    d = 1e9; s = 1.0; j = KN - 1
    for i in range(KN):
        ex = KP[j, 0] - KP[i, 0]; ey = KP[j, 1] - KP[i, 1]
        wx = px - KP[i, 0]; wy = py - KP[i, 1]
        t = min(max((wx * ex + wy * ey) / (ex * ex + ey * ey), 0.0), 1.0)
        bx = wx - ex * t; by = wy - ey * t
        d = min(d, bx * bx + by * by)
        c1 = py >= KP[i, 1]; c2 = py < KP[j, 1]; c3 = ex * wy > ey * wx
        if (c1 and c2 and c3) or ((not c1) and (not c2) and (not c3)):
            s = -s
        j = i
    return s * math.sqrt(d)

@njit(fastmath=True)
def sd_piece(k, x, y, z, face):
    """local coords: piece centred at origin on the board. k = 1..6. face = +1/-1 (knight direction along z)."""
    rad = math.sqrt(x * x + z * z)
    yc = min(max(y, 0.0), HM[k])
    d = (rad - prof_r(k, yc)) * 0.85
    d = max(d, -y)
    d = max(d, y - HM[k])
    if k == 1:   # pawn head
        b = math.sqrt(x * x + (y - 0.52) ** 2 + z * z) - 0.13
        d = min(d, b)
    elif k == 3:  # bishop top ball + slit
        b = math.sqrt(x * x + (y - 0.78) ** 2 + z * z) - 0.045
        d = min(d, b)
        sl = sd_box(x * 0.7071 + (y - 0.62) * 0.7071, -x * 0.7071 + (y - 0.62) * 0.7071, z, 0.012, 0.09, 0.3)
        d = max(d, -sl)
    elif k == 4:  # rook crenels
        if y > 0.52:
            ang = math.atan2(z, x)
            seg = (ang / (2 * math.pi) * 6.0) % 1.0
            if seg < 0.28:
                d = max(d, -(y - 0.53))
        cav = max(rad - 0.17, -(y - 0.50))
        d = max(d, -cav)
    elif k == 5:  # queen crown balls
        b = math.sqrt(x * x + (y - 0.89) ** 2 + z * z) - 0.06
        d = min(d, b)
        ang = math.atan2(z, x); a8 = (ang / (2 * math.pi) * 8.0) % 1.0 - 0.5
        if y > 0.76:
            cx = 0.215 * math.cos(ang - a8 * 2 * math.pi / 8.0); cz = 0.215 * math.sin(ang - a8 * 2 * math.pi / 8.0)
            bb = math.sqrt((x - cx) ** 2 + (y - 0.85) ** 2 + (z - cz) ** 2) - 0.035
            d = min(d, bb)
    elif k == 6:  # king cross
        c1 = sd_box(x, y - 1.04, z, 0.04, 0.14, 0.04)
        c2 = sd_box(x, y - 1.08, z, 0.12, 0.04, 0.04)
        d = min(d, min(c1, c2))
        top = math.sqrt(x * x + (y - 0.90) ** 2 + z * z) - 0.07
        d = min(d, top)
    elif k == 2:  # knight: extruded Staunton horse-head silhouette, rounded
        zz = z * face
        pd = poly_sd(zz, y)
        # thickness tapers: wider at neck, narrower at snout
        th = 0.085 - 0.03 * max(zz, 0.0) / 0.3
        wx = abs(x) - th
        ox = max(wx, 0.0); op = max(pd, 0.0)
        body = math.sqrt(ox * ox + op * op) + min(max(wx, pd), 0.0) - 0.03
        # eye dimples and nostril
        eye = math.sqrt((abs(x) - th - 0.03) ** 2 + (y - 0.66) ** 2 + (zz - 0.12) ** 2) - 0.022
        body = max(body, -eye)
        # mane ridge groove along the back
        d = smin2(d, body, 0.05)
    return d

@njit(fastmath=True)
def scene(cells, mv, x, y, z):
    """returns (dist, material id): 0 board, 1 white piece, 2 black piece. board top y=0, base slab below."""
    # board slab
    db = sd_box(x - 4.0, y + 0.15, z - 4.0, 4.35, 0.15, 4.35)
    best = db; mat = 0
    fi = int(math.floor(x)); ri = int(math.floor(z))
    for df in range(-1, 2):
        for dr in range(-1, 2):
            f = fi + df; r = ri + dr
            if f < 0 or f > 7 or r < 0 or r > 7: continue
            c = cells[r, f]
            if c == 0: continue
            k = c if c <= 6 else c - 6
            face = 1.0 if c <= 6 else -1.0
            d = sd_piece(k, x - (f + 0.5), y, z - (r + 0.5), face)
            if d < best:
                best = d; mat = 1 if c <= 6 else 2
    if mv[0] > 0:
        c = int(mv[0]); k = c if c <= 6 else c - 6; face = 1.0 if c <= 6 else -1.0
        d = sd_piece(k, x - mv[1], y - mv[2], z - mv[3], face)
        if d < best:
            best = d; mat = 1 if c <= 6 else 2
    return best, mat

@njit(fastmath=True)
def nrm(cells, mv, x, y, z):
    e = 0.0015
    a, _ = scene(cells, mv, x + e, y, z); b, _ = scene(cells, mv, x - e, y, z)
    c, _ = scene(cells, mv, x, y + e, z); d, _ = scene(cells, mv, x, y - e, z)
    f, _ = scene(cells, mv, x, y, z + e); g, _ = scene(cells, mv, x, y, z - e)
    nx = a - b; ny = c - d; nz = f - g; n = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    return nx / n, ny / n, nz / n

@njit(fastmath=True)
def march(cells, mv, ox, oy, oz, dx, dy, dz, tmax):
    t = 0.0
    for _ in range(220):
        d, m = scene(cells, mv, ox + dx * t, oy + dy * t, oz + dz * t)
        if d < 0.0008 + 0.0004 * t:
            return t, m
        t += max(d * 0.8, 0.002)
        if t > tmax: break
    return -1.0, -1

@njit(fastmath=True)
def soft_shadow(cells, mv, x, y, z, lx, ly, lz):
    res = 1.0; t = 0.02
    for _ in range(48):
        d, _ = scene(cells, mv, x + lx * t, y + ly * t, z + lz * t)
        if d < 0.0005: return 0.0
        res = min(res, 10.0 * d / t); t += max(d, 0.01)
        if t > 6: break
    return max(0.0, min(1.0, res))

@njit(fastmath=True)
def ao(cells, mv, x, y, z, nx, ny, nz):
    occ = 0.0; s = 1.0
    for i in range(1, 6):
        h = 0.03 * i
        d, _ = scene(cells, mv, x + nx * h, y + ny * h, z + nz * h)
        occ += (h - d) * s; s *= 0.6
    return max(0.0, min(1.0, 1.0 - 3.0 * occ))

@njit(fastmath=True)
def wood(x, z, light):
    g = math.sin((x * 0.7 + z * 0.05) * 40 + math.sin(z * 3.1) * 3 + math.sin(x * 1.7 + z) * 2) * 0.5 + 0.5
    g2 = math.sin((x + z * 0.3) * 160) * 0.5 + 0.5
    v = 0.82 + 0.12 * g + 0.04 * g2
    if light: return 0.86 * v, 0.70 * v, 0.50 * v
    return 0.38 * v, 0.20 * v, 0.11 * v

@njit(fastmath=True)
def env(dx, dy, dz):
    # dark studio with two soft boxes
    v = 0.03 + 0.02 * max(dy, 0.0)
    s1 = max(0.0, dx * -0.55 + dy * 0.75 + dz * -0.35) ** 30 * 3.0
    s2 = max(0.0, dx * 0.7 + dy * 0.5 + dz * 0.5) ** 20 * 0.8
    return v + s1 + s2 * 0.6, v + s1 + s2 * 0.75, v * 1.2 + s1 + s2

@njit(fastmath=True)
def shade(cells, mv, hl, ox, oy, oz, dx, dy, dz, lx, ly, lz, depth):
    t, m = march(cells, mv, ox, oy, oz, dx, dy, dz, 30.0)
    if t < 0:
        return env(dx, dy, dz)
    x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
    nx, ny, nz = nrm(cells, mv, x, y, z)
    ndl = max(0.0, nx * lx + ny * ly + nz * lz)
    sh = soft_shadow(cells, mv, x + nx * 0.003, y + ny * 0.003, z + nz * 0.003, lx, ly, lz)
    oc = ao(cells, mv, x, y, z, nx, ny, nz)
    vd = -(dx * nx + dy * ny + dz * nz)
    fres = 0.04 + 0.96 * (1 - max(vd, 0.0)) ** 5
    rx = dx + 2 * vd * nx; ry = dy + 2 * vd * ny; rz = dz + 2 * vd * nz
    hx = lx - dx; hy = ly - dy; hz = lz - dz; hn = math.sqrt(hx * hx + hy * hy + hz * hz)
    nh = max(0.0, (nx * hx + ny * hy + nz * hz) / hn)
    if m == 0:
        if y > -0.001 and 0 <= x <= 8 and 0 <= z <= 8:
            f = int(math.floor(x)); r = int(math.floor(z))
            light = ((f + r) % 2) == 1
            br, bg, bb = wood(x, z, light)
            for i in range(hl.shape[0]):
                if int(hl[i, 0]) == f and int(hl[i, 1]) == r:
                    br = br * 0.45 + hl[i, 2] * 0.55; bg = bg * 0.45 + hl[i, 3] * 0.55; bb = bb * 0.45 + hl[i, 4] * 0.55
            gloss = 0.35; spec_p = 120.0
        else:
            br, bg, bb = 0.10, 0.055, 0.03; gloss = 0.2; spec_p = 60.0
        amb = 0.18 * oc
        dif = ndl * sh * 1.25
        r_ = br * (amb + dif); g_ = bg * (amb + dif); b_ = bb * (amb + dif)
        spec = nh ** spec_p * sh * 0.6
        r_ += spec; g_ += spec; b_ += spec
        if depth == 0:
            er, eg, eb = shade(cells, mv, hl, x + nx * 0.003, y + ny * 0.003, z + nz * 0.003, rx, ry, rz, lx, ly, lz, 1)
        else:
            er, eg, eb = env(rx, ry, rz)
        k = gloss * fres + 0.06
        return r_ * (1 - k) + er * k, g_ * (1 - k) + eg * k, b_ * (1 - k) + eb * k
    if m == 1:
        br, bg, bb = 0.92, 0.86, 0.74   # ivory
        sss = 0.12
    else:
        br, bg, bb = 0.06, 0.05, 0.05   # ebony
        sss = 0.0
    amb = 0.16 * oc
    dif = ndl * sh * 1.15
    rim = (1 - max(vd, 0.0)) ** 3 * 0.25 * oc
    r_ = br * (amb + dif + sss * (1 - ndl)) + rim * 0.6
    g_ = bg * (amb + dif + sss * (1 - ndl)) + rim * 0.65
    b_ = bb * (amb + dif + sss * (1 - ndl)) + rim * 0.75
    spec = nh ** 90 * sh * (1.1 if m == 2 else 0.7)
    er, eg, eb = env(rx, ry, rz)
    k = fres * (0.55 if m == 2 else 0.3)
    r_ = r_ * (1 - k) + er * k + spec; g_ = g_ * (1 - k) + eg * k + spec; b_ = b_ * (1 - k) + eb * k + spec
    return r_, g_, b_

@njit(parallel=True, fastmath=True)
def _render(cells, mv, hl, w, h, px, py, pz, fx, fy, fz, rx, ry, rz, ux, uy, uz, th, lx, ly, lz, out):
    asp = w / h
    for j in prange(h):
        for i in range(w):
            sx = (2 * (i + 0.5) / w - 1) * th * asp; sy = (1 - 2 * (j + 0.5) / h) * th
            dx = fx + sx * rx + sy * ux; dy = fy + sx * ry + sy * uy; dz = fz + sx * rz + sy * uz
            n = math.sqrt(dx * dx + dy * dy + dz * dz)
            r, g, b = shade(cells, mv, hl, px, py, pz, dx / n, dy / n, dz / n, lx, ly, lz, 0)
            out[j, i, 0] = r; out[j, i, 1] = g; out[j, i, 2] = b

def render(cells, cam, target=(4, 0, 4), w=540, h=960, fov=40, moving=None, hl=(), light=(-0.45, 0.8, -0.35)):
    p = np.array(cam, float); f = np.array(target, float) - p; f /= np.linalg.norm(f)
    up = np.array([0, 1.0, 0]); r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r)
    mv = np.array(moving if moving else (0, 0, 0, 0), float)
    hla = np.array(hl if len(hl) else [(-9, -9, 0, 0, 0)], float)
    l = np.array(light, float); l /= np.linalg.norm(l)
    out = np.zeros((h, w, 3), np.float32)
    _render(np.ascontiguousarray(cells, dtype=np.int64), mv, hla, w, h, *p, *f, *r, *u, math.tan(math.radians(fov) / 2), *l, out)
    return out

CODE = {"P": 1, "N": 2, "B": 3, "R": 4, "Q": 5, "K": 6, "p": 7, "n": 8, "b": 9, "r": 10, "q": 11, "k": 12}
def cells_from_board(board):
    import chess
    c = np.zeros((8, 8), np.int64)
    for sq, pc in board.piece_map().items():
        c[chess.square_rank(sq), chess.square_file(sq)] = CODE[pc.symbol()]
    return c
