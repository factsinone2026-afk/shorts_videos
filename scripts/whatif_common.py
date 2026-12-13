"""Brand kit for the English «What If…» channel (Dec 2026).
Look: deep navy → violet gradient, electric-yellow accent, white type; signature TIME PILL (⏱ 24 HOURS) + timeline track
under the headline; clean cairo 2.5D icons. Outro: «WHAT IF?» logo + Follow button (no channel name until it is chosen).
"""
import math, numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw
import myth_kit as K
from myth_kit import W, H, ease, back

YEL, WHITE, PINK, CYAN, RED, GREEN = (255, 210, 63), (245, 245, 250), (255, 105, 160), (90, 210, 255), (255, 80, 70), (90, 220, 120)
def rgb(c): return tuple(v / 255 for v in c)

def bg(cr, t, seed=1, top=(0.06, 0.07, 0.20), bot=(0.03, 0.02, 0.08), glowc=(0.35, 0.25, 0.9)):
    K.vgrad(cr, top, bot); K.glow(cr, 540, 1050, 820, glowc, 0.22); K.dust(cr, t, seed, n=60, a=0.18)

def time_pill(im, label, t, idx, n, y=455):
    """yellow pill with the current time + a track with n milestone dots (idx = current, 0-based)."""
    d = ImageDraw.Draw(im, "RGBA"); a = ease(t / 0.25)
    if a <= 0 or not label: return im
    f = K.fit(d, label, 62, 700); w = d.textlength(label, font=f)
    x0 = W / 2 - w / 2 - 70; x1 = W / 2 + w / 2 + 40
    d.rounded_rectangle([x0, y - 50, x1, y + 50], 50, fill=YEL + (int(250 * a),))
    cx, cy, r = x0 + 48, y, 26                                    # little clock glyph
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(20, 18, 30, int(255 * a)), width=6)
    ang = t * 6
    d.line([(cx, cy), (cx + 14 * math.sin(ang), cy - 14 * math.cos(ang))], fill=(20, 18, 30, int(255 * a)), width=5)
    d.line([(cx, cy), (cx, cy - 18)], fill=(20, 18, 30, int(255 * a)), width=5)
    d.text((x0 + 92, y + 2), label, font=f, fill=(20, 18, 30, int(255 * a)), anchor="lm")
    if n > 1:                                                      # milestone track
        ty = y + 86; tx0, tx1 = 150, W - 150
        d.line([(tx0, ty), (tx1, ty)], fill=(255, 255, 255, int(60 * a)), width=6)
        prog = (idx + ease(t / 0.6)) / (n - 1) if idx < n - 1 else 1.0
        prog = min(1.0, idx / (n - 1) + ease(t / 0.6) / (n - 1) * 0 + (0 if idx == 0 else 0))
        px = tx0 + (tx1 - tx0) * (idx / (n - 1))
        d.line([(tx0, ty), (px, ty)], fill=YEL + (int(230 * a),), width=6)
        for i in range(n):
            x = tx0 + (tx1 - tx0) * i / (n - 1); on = i <= idx
            rr = 14 if i == idx else 10
            d.ellipse([x - rr, ty - rr, x + rr, ty + rr], fill=(YEL if on else (90, 90, 120)) + (int(255 * a),))
    return im

def headline(im, l1, l2, col, t, instant=False): return K.headline(im, l1, l2, col, t, instant=instant, y=130)

def phone(cr, x, y, s=1.0, screen=(0.15, 0.35, 0.9), battery=1.0, frost=0.0, drops=0.0, t=0.0, rot=0.0):
    cr.save(); cr.translate(x, y); cr.rotate(rot); cr.scale(s, s)
    w, h, r = 300, 600, 46
    def rr(x0, y0, w_, h_, r_):
        cr.new_sub_path(); cr.arc(x0 + w_ - r_, y0 + r_, r_, -math.pi / 2, 0); cr.arc(x0 + w_ - r_, y0 + h_ - r_, r_, 0, math.pi / 2)
        cr.arc(x0 + r_, y0 + h_ - r_, r_, math.pi / 2, math.pi); cr.arc(x0 + r_, y0 + r_, r_, math.pi, 3 * math.pi / 2); cr.close_path()
    rr(-w / 2, -h / 2, w, h, r); cr.set_source_rgb(0.08, 0.08, 0.1); cr.fill()
    g = cairo.LinearGradient(0, -h / 2, 0, h / 2); g.add_color_stop_rgb(0, *screen); g.add_color_stop_rgb(1, *[c * 0.4 for c in screen])
    rr(-w / 2 + 14, -h / 2 + 14, w - 28, h - 28, r - 12); cr.set_source(g); cr.fill()
    rr(-50, -h / 2 + 26, 100, 26, 13); cr.set_source_rgb(0, 0, 0); cr.fill()           # notch
    # battery icon on screen
    bw, bh = 150, 64; bx, by = -bw / 2, -40
    rr(bx, by, bw, bh, 12); cr.set_source_rgba(1, 1, 1, 0.9); cr.set_line_width(6); cr.stroke()
    cr.rectangle(bx + bw, by + 18, 12, 28); cr.fill()
    col = (0.3, 0.9, 0.4) if battery > 0.5 else (1, 0.8, 0.2) if battery > 0.2 else (1, 0.3, 0.25)
    if battery > 0.01: rr(bx + 9, by + 9, (bw - 18) * battery, bh - 18, 6); cr.set_source_rgb(*col); cr.fill()
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(44); txt = f"{int(round(battery * 100))}%"
    e = cr.text_extents(txt); cr.move_to(-e[4] / 2, by + bh + 70); cr.set_source_rgb(1, 1, 1); cr.show_text(txt)
    if frost > 0:   # icy rim
        rr(-w / 2, -h / 2, w, h, r); cr.set_source_rgba(0.85, 0.95, 1, 0.55 * frost); cr.set_line_width(22); cr.stroke()
        rng = np.random.default_rng(3)
        for _ in range(int(40 * frost)):
            px, py = rng.uniform(-w / 2, w / 2), rng.uniform(-h / 2, h / 2)
            cr.arc(px, py, rng.uniform(3, 9), 0, 2 * math.pi); cr.set_source_rgba(0.9, 0.97, 1, 0.5 * frost); cr.fill()
    if drops > 0:   # condensation droplets
        rng = np.random.default_rng(9)
        for _ in range(int(60 * drops)):
            px, py, rr_ = rng.uniform(-w / 2 + 10, w / 2 - 10), rng.uniform(-h / 2 + 10, h / 2 - 10), rng.uniform(5, 14)
            py += (t * 40 * rng.uniform(0, 1)) % 60
            cr.arc(px, py, rr_, 0, 2 * math.pi); cr.set_source_rgba(0.75, 0.88, 1, 0.55); cr.fill()
            cr.arc(px - rr_ * 0.3, py - rr_ * 0.3, rr_ * 0.3, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.8); cr.fill()
    cr.restore()

def snowflakes(cr, t, n=40, a=0.7):
    rng = np.random.default_rng(5)
    for _ in range(n):
        x, y, s, sp = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(6, 16), rng.uniform(40, 120)
        y = (y + sp * t) % H; cr.save(); cr.translate(x, y); cr.rotate(t + x)
        for k in range(3):
            cr.rotate(math.pi / 3); cr.move_to(-s, 0); cr.line_to(s, 0)
        cr.set_source_rgba(0.85, 0.95, 1, a); cr.set_line_width(2.5); cr.stroke(); cr.restore()

def bigtext(cr, x, y, txt, size, col, a=1.0):
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(size); e = cr.text_extents(txt)
    cr.move_to(x - e[4] / 2, y); cr.text_path(txt); cr.set_source_rgba(0, 0, 0, 0.55 * a); cr.set_line_width(10); cr.stroke_preserve()
    cr.set_source_rgba(*col, a); cr.fill()

def cross(cr, x, y, r, a=1.0, col=(1, 0.3, 0.25)):
    cr.move_to(x - r, y - r); cr.line_to(x + r, y + r); cr.move_to(x + r, y - r); cr.line_to(x - r, y + r)
    cr.set_source_rgba(*col, a); cr.set_line_width(r * 0.28); cr.set_line_cap(1); cr.stroke()

def outro(t, lang="en"):
    s, cr = K.canvas(); bg(cr, t, 77)
    k = back(t / 0.45)
    cr.save(); cr.translate(540, 780); cr.scale(max(0.02, k), max(0.02, k))
    cr.arc(0, 0, 230, 0, 2 * math.pi); cr.set_source_rgb(*rgb(YEL)); cr.fill()
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(300); e = cr.text_extents("?")
    cr.move_to(-e[4] / 2 + 6, 105); cr.set_source_rgb(0.08, 0.07, 0.15); cr.show_text("?"); cr.restore()
    a = ease((t - 0.3) / 0.4)
    if a > 0:
        bigtext(cr, 540, 1150, "WHAT IF…" if lang != "ru" else "ЧТО ЕСЛИ…", 120 if lang != "ru" else 104, (1, 1, 1), a)
        cr.select_font_face("Montserrat", 0, 0); cr.set_font_size(44); txt = "A new what-if every day" if lang != "ru" else "Новое «что если» каждый день"; e = cr.text_extents(txt)
        cr.move_to(540 - e[4] / 2, 1230); cr.set_source_rgba(0.85, 0.85, 0.95, a); cr.show_text(txt)
    b = back((t - 0.7) / 0.4)
    if b > 0.02:
        cr.save(); cr.translate(540, 1360); cr.scale(b, b)
        cr.new_sub_path(); cr.arc(-200, 0, 46, math.pi / 2, 3 * math.pi / 2); cr.arc(200, 0, 46, -math.pi / 2, math.pi / 2); cr.close_path()
        cr.set_source_rgb(0.85, 0.12, 0.12); cr.fill()
        cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(46); lab = "FOLLOW" if lang != "ru" else "ПОДПИШИСЬ"; e = cr.text_extents(lab)
        cr.move_to(-e[4] / 2, 16); cr.set_source_rgb(1, 1, 1); cr.show_text(lab); cr.restore()
    return K.vignette(K.to_pil(s), 0.4)
