"""Branded outro scene (1080x1920) shared by all Shorts: dark science-icon pattern, stopwatch logo with ФАКТ/FACT,
channel name and a subscribe call. Use as the last scene (≈2–2.5 s, under the voice line 'Подпишись…').
    from outro import outro_frame;  img = outro_frame(t, "ru")   # RGBA
"""
import os, sys, math, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branding_v2 as B

W, H = 1080, 1920
TXT = {"ru": dict(name="ФАКТЫ ЗА МИНУТУ", sub="Подпишись", tag="Новый факт каждый день"),
       "en": dict(name="FACTS IN ONE", sub="Subscribe", tag="A new fact every day")}
_cache = {}

def _base(lang):
    if lang in _cache: return _cache[lang]
    th = B.THEMES[lang]; acc = th["acc"]
    im = B.bg(W, H, B.C1, B.C2, acc, (W / 2, 760), 620)
    d = ImageDraw.Draw(im, "RGBA"); r = np.random.default_rng(11)
    for gy in range(-40, H + 200, 190):
        for gx in range(-40, W + 200, 210):
            x, y = gx + (105 if (gy // 190) % 2 else 0) + r.uniform(-15, 15), gy + r.uniform(-15, 15)
            if (140 < x < 940 and 330 < y < 1000) or (20 < x < 1060 and 980 < y < 1460): continue  # keep centre clean
            B.ICONS[int(r.integers(len(B.ICONS)))](d, x, y, 44, (255, 255, 255, 30), 3)
    _cache[lang] = im
    return im

def _ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def outro_frame(t, lang):
    th = B.THEMES[lang]; acc = th["acc"]; T = TXT[lang]
    im = _base(lang).copy()
    # stopwatch pops in, arc sweeps a full minute
    k = _ease(t / 0.35)
    R = int(230 * (0.7 + 0.3 * k))
    B.stopwatch(im, W / 2, 720, R, acc + (255,), th["letter"], frac=min(1.0, 0.1 + t / 2.2))
    d = ImageDraw.Draw(im, "RGBA")
    a = _ease((t - 0.25) / 0.4)
    if a > 0:
        s = 92
        while d.textlength(T["name"], font=B.font(s)) > W - 140: s -= 4
        f = B.font(s); w = d.textlength(T["name"], font=f)
        d.text(((W - w) / 2, 1030 + (1 - a) * 30), T["name"], font=f, fill=(255, 255, 255, int(255 * a)))
        f3 = B.font(46, "SemiBold"); w3 = d.textlength(T["tag"], font=f3)
        d.text(((W - w3) / 2, 1150 + (1 - a) * 30), T["tag"], font=f3, fill=(210, 214, 225, int(255 * a)))
    b = _ease((t - 0.5) / 0.35)
    if b > 0:
        pulse = 1 + 0.04 * math.sin(max(0, t - 0.85) * 6)
        f2 = B.font(int(64 * pulse), "ExtraBold"); w2 = d.textlength(T["sub"], font=f2)
        bw, bh = w2 + 120, 120 * pulse
        x0, y0 = (W - bw) / 2, 1290
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=int(bh / 2), fill=acc + (int(255 * b),))
        d.text(((W - w2) / 2, y0 + (bh - f2.size) / 2 - 6), T["sub"], font=f2, fill=(14, 16, 24, int(255 * b)))
    return im

if __name__ == "__main__":
    for lang in ("ru", "en"):
        for t in (0.2, 1.5):
            outro_frame(t, lang).convert("RGB").save(f"/tmp/outro_{lang}_{t}.jpg", quality=85)
