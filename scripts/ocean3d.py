"""3D ocean renderer (numba, CPU): wave surface from above (Fresnel sky reflection, sun glitter, subsurface green,
optional phytoplankton-bloom swirls) and underwater views (Snell's window, total internal reflection,
volumetric light shafts from caustics, translucent 3D plankton cells). Shares sky() and post() with mars3d.

    surface(t, cam=(x, y, z, yaw, pitch_deg), sun_elev, sun_az, mode, bloom=0.0) -> (img, cam_info)
    underwater(t, cam, sun_elev, sun_az, cells=np.zeros((0, 4))) -> (img, cam_info)
"""
import numpy as np, math
from numba import njit, prange
import mars3d as M

# ---- bloom swirl texture (domain-warped fbm, tiles every BW world units)
BN = 512; BW = 900.0
def _bloom_tex():
    import cv2
    rng = np.random.default_rng(5)
    def fbm(seed):
        r = np.random.default_rng(seed); out = np.zeros((BN, BN), np.float32); a = 1.0
        for o in range(6):
            s = 3 * 2 ** o; g = r.random((s, s)).astype(np.float32); g = np.tile(g, (3, 3))
            up = cv2.resize(g, (3 * BN, 3 * BN), interpolation=cv2.INTER_CUBIC)[BN:2 * BN, BN:2 * BN]
            out += a * up; a *= 0.5
        return (out - out.min()) / (out.max() - out.min())
    a, b, c = fbm(1), fbm(2), fbm(3)
    yy, xx = np.mgrid[0:BN, 0:BN].astype(np.float32)
    mx = (xx + (a - 0.5) * 160) % BN; my = (yy + (b - 0.5) * 160) % BN
    w = cv2.remap(c, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    v = np.clip((w - 0.45) * 3.2, 0, 1)
    v = v * (0.6 + 0.4 * np.sin(w * 40) ** 2)   # filament streaks
    return v.astype(np.float32)
BLOOM = _bloom_tex()


@njit(cache=True, fastmath=True)
def osky(dx, dy, dz, sx, sy, sz, mode, disk):
    mu = dx * sx + dy * sy + dz * sz; mu0 = max(mu, 0.0)
    y = max(dy, 0.0)
    # day
    t = min(1.0, y * 1.8) ** 0.7
    dr = 0.62 * (1 - t) + 0.12 * t; dg = 0.78 * (1 - t) + 0.32 * t; db = 0.98 * (1 - t) + 0.80 * t
    dr += 0.5 * mu0 ** 12; dg += 0.45 * mu0 ** 12; db += 0.35 * mu0 ** 12
    # golden hour
    hz = math.exp(-y * 6.0); hz2 = math.exp(-y * 2.0)
    gr = 0.05 + 0.85 * hz + 0.20 * hz2; gg = 0.06 + 0.30 * hz + 0.08 * hz2; gb = 0.20 + 0.05 * hz - 0.06 * hz2
    lobe = 2.0 * mu0 ** 70 + 0.35 * mu0 ** 6
    gr += 1.0 * lobe; gg += 0.42 * lobe; gb += 0.08 * lobe
    r = dr * (1 - mode) + gr * mode; g = dg * (1 - mode) + gg * mode; b = db * (1 - mode) + gb * mode
    if disk:
        if mu > 0.99975:
            r += 6.0; g += 5.0; b += 3.5
        elif mu > 0.998:
            k = (mu - 0.998) / 0.00175; r += 2.5 * k * k; g += 1.8 * k * k; b += 1.0 * k * k
    return r, g, b

@njit(cache=True, fastmath=True)
def wave(x, z, t):
    h = wave_c(x, z, t)
    # many short choppy components with scattered directions (break the regular grid look)
    for k in range(4, 22):
        ang = 0.2 + 1.25 * math.sin(k * 2.399 + 0.7)
        L = 38.0 * 0.80 ** k; A = 0.7 * 0.74 ** k
        kk = 6.2832 / L; w = math.sqrt(9.81 * kk)
        p = (math.cos(ang) * x + math.sin(ang) * z) * kk - w * t + k * 1.7
        h += A * (2.0 * math.exp(math.sin(p) - 1.0) - 0.7)
    return h

@njit(cache=True, fastmath=True)
def wave_c(x, z, t):
    h = 0.0
    for k in range(4):
        ang = 0.2 + 0.85 * math.sin(k * 2.4 + 0.5)
        L = 38.0 * 0.66 ** k; A = 0.7 * 0.64 ** k
        kk = 6.2832 / L; w = math.sqrt(9.81 * kk)
        p = (math.cos(ang) * x + math.sin(ang) * z) * kk - w * t
        h += A * (2.0 * math.exp(math.sin(p) - 1.0) - 0.7)
    return h

@njit(cache=True, fastmath=True)
def wnorm(x, z, t, e):
    nx = wave(x - e, z, t) - wave(x + e, z, t); nz = wave(x, z - e, t) - wave(x, z + e, t); ny = 2 * e
    n = math.sqrt(nx * nx + ny * ny + nz * nz)
    return nx / n, ny / n, nz / n

@njit(cache=True, fastmath=True)
def bloom_at(B, x, z):
    u = int((x / BW) * BN) % BN; v = int((z / BW) * BN) % BN
    return B[v, u]

@njit(parallel=True, cache=True, fastmath=True)
def _surface(B, w, h, cx, cy, cz, yaw, pitch, fov, sx, sy, sz, mode, tw, bloom, out):
    th = math.tan(fov * 0.5); asp = w / h
    cyw = math.cos(yaw); syw = math.sin(yaw); cp = math.cos(pitch); sp = math.sin(pitch)
    for j in prange(h):
        for i in range(w):
            px = (2 * (i + 0.5) / w - 1) * th * asp; py = (1 - 2 * (j + 0.5) / h) * th
            dx0 = px; dy0 = py * cp + sp; dz0 = -py * sp + cp
            dx = dx0 * cyw + dz0 * syw; dz = -dx0 * syw + dz0 * cyw; dy = dy0
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            skr, skg, skb = osky(dx, dy, dz, sx, sy, sz, mode, True)
            if dy > 0.0 and cy > 1.6:
                out[j, i, 0] = skr; out[j, i, 1] = skg; out[j, i, 2] = skb; continue
            t = 0.05; hit = False; x = cx; y = cy; z = cz
            for _ in range(300):
                x = cx + dx * t; y = cy + dy * t; z = cz + dz * t
                d = y - wave_c(x, z, tw)
                if d < 0.004 + t * 0.0004:
                    hit = True; break
                t += max(d * 0.7, 0.01 + t * 0.004)
                if t > 4000: break
            if not hit:
                if dy >= 0:
                    out[j, i, 0] = skr; out[j, i, 1] = skg; out[j, i, 2] = skb; continue
                t = -cy / dy; x = cx + dx * t; z = cz + dz * t
            e = 0.03 + t * 0.006
            nx, ny, nz = wnorm(x, z, tw, e)
            # detail ripples (fade with distance)
            fd = math.exp(-t * 0.05)
            nx += 0.0 * fd * math.sin(x * 3.1 + z * 1.7 + tw * 2.3); nz += 0.0 * fd * math.sin(z * 2.9 - x * 1.3 + tw * 2.1)
            nn = math.sqrt(nx * nx + ny * ny + nz * nz); nx /= nn; ny /= nn; nz /= nn
            vd = -(dx * nx + dy * ny + dz * nz)
            if vd < 0: vd = 0.0
            fres = 0.02 + 0.98 * (1 - vd) ** 5
            rx = dx + 2 * vd * nx; ry = dy + 2 * vd * ny; rz = dz + 2 * vd * nz
            if ry < 0.01: ry = 0.01
            rr, rg, rb = osky(rx, ry, rz, sx, sy, sz, mode, False)
            sd = rx * sx + ry * sy + rz * sz
            spec = 0.0
            if sd > 0:
                spec = 9.0 * sd ** 1400 + 0.9 * sd ** 120 + 0.08 * sd ** 12
            hh = wave(x, z, tw)
            sss = min(1.0, max(0.0, hh * 0.6 + 0.35))
            sunl = max(sy, 0.05)
            day = 1.0 - mode * 0.75
            wr = 0.002 + 0.015 * sss; wg = 0.02 + 0.12 * sss * (0.4 + 0.6 * day); wb = 0.04 + 0.12 * sss * (0.4 + 0.6 * day)
            if bloom > 0:
                bl = bloom_at(B, x, z) * bloom
                wr += 0.02 * bl; wg += 0.34 * bl; wb += 0.22 * bl
            wr *= (0.4 + sunl); wg *= (0.4 + sunl); wb *= (0.4 + sunl)
            # sun color tints the glitter at sunset
            spr = 1.0; spg = 0.85 - 0.25 * mode; spb = 0.7 - 0.45 * mode
            r = wr * (1 - fres) + rr * fres + spec * spr
            g = wg * (1 - fres) + rg * fres + spec * spg
            b = wb * (1 - fres) + rb * fres + spec * spb
            f = 1 - math.exp(-t * 0.0016)
            fr, fg, fb = osky(dx, 0.02, dz, sx, sy, sz, mode, False)
            out[j, i, 0] = r * (1 - f) + fr * f; out[j, i, 1] = g * (1 - f) + fg * f; out[j, i, 2] = b * (1 - f) + fb * f

@njit(cache=True, fastmath=True)
def caustic(x, z, t):
    v = 0.0
    a = math.sin(x * 0.33 + t * 0.6 + 1.7 * math.sin(z * 0.21 + t * 0.35))
    b = math.sin(z * 0.29 - t * 0.5 + 1.7 * math.sin(x * 0.19 - t * 0.3))
    c = math.sin((x + z) * 0.23 + t * 0.4 + 1.5 * math.sin((x - z) * 0.17))
    v = (1 - abs(a)) ** 6 + (1 - abs(b)) ** 6 + 0.7 * (1 - abs(c)) ** 6
    return v

@njit(cache=True, fastmath=True)
def water_bg(dx, dy, dz, cy, sx, sz):
    k = min(1.0, max(0.0, dy * 0.5 + 0.5)) ** 2.2
    dep = math.exp(cy * 0.035)
    fwd = max(0.0, dx * sx + dz * sz) * 0.3
    r = (0.002 + 0.02 * k) * dep; g = (0.02 + 0.16 * k + 0.02 * fwd) * dep; b = (0.035 + 0.2 * k + 0.02 * fwd) * dep
    return r, g, b

@njit(parallel=True, cache=True, fastmath=True)
def _under(w, h, cx, cy, cz, yaw, pitch, fov, sx, sy, sz, tw, cells, out):
    th = math.tan(fov * 0.5); asp = w / h
    cyw = math.cos(yaw); syw = math.sin(yaw); cp = math.cos(pitch); sp = math.sin(pitch)
    # sun direction inside water (refracted)
    rs = math.sqrt(sx * sx + sz * sz); sin_t = rs / 1.33; cos_t = math.sqrt(1 - sin_t * sin_t)
    wsx = sx / (rs + 1e-6) * sin_t; wsz = sz / (rs + 1e-6) * sin_t; wsy = cos_t
    nc = cells.shape[0]
    for j in prange(h):
        for i in range(w):
            px = (2 * (i + 0.5) / w - 1) * th * asp; py = (1 - 2 * (j + 0.5) / h) * th
            dx0 = px; dy0 = py * cp + sp; dz0 = -py * sp + cp
            dx = dx0 * cyw + dz0 * syw; dz = -dx0 * syw + dz0 * cyw; dy = dy0
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            # background: surface (Snell window / TIR) or deep water
            tmax = 1e9
            if dy > 0.01:
                ts = -cy / dy; hx = cx + dx * ts; hz = cz + dz * ts
                nx, ny, nz = wnorm(hx, hz, tw, 0.6)
                c = dx * nx + dy * ny + dz * nz
                s2 = (1 - c * c) * 1.7689
                br, bg, bb = water_bg(dx, dy, dz, cy, wsx, wsz)
                if s2 < 1.0:
                    ct = math.sqrt(1 - s2)
                    tx = 1.33 * dx + (ct - 1.33 * c) * nx; ty = 1.33 * dy + (ct - 1.33 * c) * ny; tz = 1.33 * dx * 0 + 1.33 * dz + (ct - 1.33 * c) * nz
                    tl = math.sqrt(tx * tx + ty * ty + tz * tz); tx /= tl; ty /= tl; tz /= tl
                    kr, kg, kb = osky(tx, max(ty, 0.0), tz, sx, sy, sz, 0.0, True)
                    edge = min(1.0, (1.0 - s2) * 6.0)
                    br = br * (1 - edge) + kr * edge * 0.9; bg = bg * (1 - edge) + kg * edge * 0.95; bb = bb * (1 - edge) + kb * edge
                att = math.exp(-ts * 0.045)
                wr, wg, wb = water_bg(dx, dy, dz, cy, wsx, wsz)
                r = br * att + wr * (1 - att); g = bg * att + wg * (1 - att); b = bb * att + wb * (1 - att)
                tmax = ts
            else:
                r, g, b = water_bg(dx, dy, dz, cy, wsx, wsz)
            # plankton cells (translucent spheres)
            best = 1e9; bi = -1
            for q in range(nc):
                ox = cx - cells[q, 0]; oy = cy - cells[q, 1]; oz = cz - cells[q, 2]; rad = cells[q, 3]
                bq = ox * dx + oy * dy + oz * dz; cq = ox * ox + oy * oy + oz * oz - rad * rad
                disc = bq * bq - cq
                if disc > 0:
                    tq = -bq - math.sqrt(disc)
                    if 0.05 < tq < best and tq < tmax:
                        best = tq; bi = q
            if bi >= 0:
                hx = cx + dx * best; hy = cy + dy * best; hz = cz + dz * best; rad = cells[bi, 3]
                nx = (hx - cells[bi, 0]) / rad; ny = (hy - cells[bi, 1]) / rad; nz = (hz - cells[bi, 2]) / rad
                vd = abs(dx * nx + dy * ny + dz * nz); rim = 1 - vd
                gr = 0.5 + 0.5 * math.sin(nx * 4.0 + cells[bi, 0]) * math.sin(ny * 3.5 + nz * 3.0 + cells[bi, 2])  # thylakoid granules
                lit = max(0.0, nx * wsx + ny * wsy + nz * wsz)
                cr = 0.05 + 0.35 * rim ** 2.5 + 0.04 * gr; cg = 0.25 + 1.6 * rim ** 2.5 + 0.35 * gr * vd + 0.5 * lit
                cb = 0.18 + 1.2 * rim ** 2.5 + 0.1 * gr + 0.35 * lit
                spec = (max(0.0, (dx - 2 * (dx * nx + dy * ny + dz * nz) * nx) * wsx + (dy - 2 * (dx * nx + dy * ny + dz * nz) * ny) * wsy + (dz - 2 * (dx * nx + dy * ny + dz * nz) * nz) * wsz)) ** 40 * 2.5
                a = 0.5 + 0.5 * rim
                fade = math.exp(-best * 0.05)
                r = r * (1 - a * fade) + (cr + spec) * a * fade
                g = g * (1 - a * fade) + (cg + spec) * a * fade
                b = b * (1 - a * fade) + (cb + spec) * a * fade
                tmax = best
            # volumetric light shafts
            L = min(tmax, 70.0); ns = 36; ds = L / ns; acc = 0.0
            for k in range(ns):
                st = (k + 0.5) * ds; qx = cx + dx * st; qy = cy + dy * st; qz = cz + dz * st
                if qy > 0: break
                # trace to surface along the in-water sun direction
                u = -qy / wsy; sxp = qx + wsx * u; szp = qz + wsz * u
                acc += caustic(sxp, szp, tw) * math.exp(qy * 0.06) * math.exp(-st * 0.035) * ds
            sh = acc * 0.030
            r += sh * 0.45; g += sh * 0.95; b += sh * 1.0
            out[j, i, 0] = r; out[j, i, 1] = g; out[j, i, 2] = b

def _cam(cam, sun_elev, sun_az):
    cx, cy, cz, yaw, pitch = cam
    el = math.radians(sun_elev); az = yaw + math.radians(sun_az)
    s = (math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az))
    return cx, cy, cz, yaw, math.radians(pitch), s

def surface(t, cam, sun_elev, sun_az, mode, bloom=0.0, w=720, h=1280, fov_deg=62):
    cx, cy, cz, yaw, pitch, (sx, sy, sz) = _cam(cam, sun_elev, sun_az)
    out = np.zeros((h, w, 3), np.float32)
    _surface(BLOOM, w, h, cx, cy, cz, yaw, pitch, math.radians(fov_deg), sx, sy, sz, float(mode), float(t), float(bloom), out)
    return out, (sx, sy, sz, cx, cy, cz, yaw, pitch, math.radians(fov_deg))

def underwater(t, cam, sun_elev, sun_az, cells=None, w=720, h=1280, fov_deg=66):
    cx, cy, cz, yaw, pitch, (sx, sy, sz) = _cam(cam, sun_elev, sun_az)
    if cells is None: cells = np.zeros((0, 4))
    out = np.zeros((h, w, 3), np.float32)
    _under(w, h, cx, cy, cz, yaw, pitch, math.radians(fov_deg), sx, sy, sz, float(t), np.asarray(cells, np.float64), out)
    return out, (sx, sy, sz, cx, cy, cz, yaw, pitch, math.radians(fov_deg))
