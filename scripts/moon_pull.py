"""Short «Думаешь, Луну сильнее всех притягивает Земля? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 31 Dec 2026):
- Wikipedia «Orbit of the Moon»: "The strongest gravitational pull on the Moon is towards the Sun, more than twice that
  towards Earth"; "the Moon's trajectory is always convex"; "There are no rearward loops in the Moon's solar orbit."
- Universe Today «Does the Moon orbit the Sun?»: "the Moon experiences twice the pull of gravity from the Sun than it does
  from the Earth"; "it always follows a convex path compared to the Sun".
- Computed: M_sun/M_earth = 332 946; (384 400 / 149 600 000)^2 = 6.60e-6 -> ratio ≈ 2.2.
- Why it stays: the Sun accelerates Earth and Moon almost equally -> they fall around the Sun together; the Moon stays
  inside Earth's sphere of influence (Wikipedia).
- End question: which planet does the Sun pull hardest? Jupiter (318/5.2^2 ≈ 11.8 Earths' worth; computed).
NEW layout: «TUG-OF-WAR» — top panel with a mono header «ПЕРЕТЯГИВАНИЕ · ЛУНА n/6», a rope between an Earth badge
(left) and a Sun badge (right) whose red knot slides to the winner, then a gold kicker + big white line under it.
Scenes: hook arrows on the Moon (Earth's big, Sun's small «?»), arrows flip (1 vs 2.2), balance beam Sun vs Earth
(×333 000), top-down orbit with the Moon's path (wave amplitude scaled so the curvature ratio stays true, loopy path
crossed out), Earth+Moon falling around the Sun together, full orbit ring + question.
Palette: deep indigo / solar gold / earth azure / moon silver / rope red.
usage: python3 moon_pull.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease
import planet_sprites as PS

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
INK, GOLD, AZ, SIL, RED, WHITE = (14, 10, 34), (255, 196, 70), (90, 170, 255), (214, 218, 228), (240, 70, 70), (250, 250, 252)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_MF = {}
def mono(s):
    if s not in _MF: _MF[s] = ImageFont.truetype(MONO, s)
    return _MF[s]

if LANG == "ru":
    LINES = [["Думаешь, Луну сильнее всех притягивает Земля?", "Миф!"],
             "Солнце тянет Луну в два с лишним раза сильнее, чем Земля.",
             "Ведь Солнце в триста тридцать тысяч раз тяжелее Земли.",
             "Поэтому путь Луны вокруг Солнца — почти ровный круг. Петель она не делает.",
             "Почему же Луна не улетает? Солнце тянет и Землю, и они падают вокруг него вместе.",
             "Так что Луна кружит вокруг Солнца вместе с нами, а Земля лишь держит её рядом.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("ЛУНУ СИЛЬНЕЕ ТЯНЕТ", "ЗЕМЛЯ?"), ("СОЛНЦЕ ТЯНЕТ", "В 2,2 РАЗА СИЛЬНЕЕ"), ("СОЛНЦЕ ТЯЖЕЛЕЕ", "В 333 000 РАЗ"),
           ("ПУТЬ ЛУНЫ —", "БЕЗ ПЕТЕЛЬ"), ("ЗЕМЛЯ И ЛУНА", "ПАДАЮТ ВМЕСТЕ"), ("ЛУНА КРУЖИТ", "ВОКРУГ СОЛНЦА")]
    CHIP = ["", "источник: Wikipedia, Universe Today", "но оно в ~390 раз дальше, чем Луна", "форма упрощена — петель нет",
            "Солнце разгоняет их почти одинаково", "какую планету Солнце тянет сильнее всех? ↓"]
    HEAD = "ПЕРЕТЯГИВАНИЕ · ЛУНА"; EARTH, SUN, MOON = "Земля", "Солнце", "Луна"; STAMP_W = "МИФ"; LOOP = "так НЕ бывает"
    PATH = "путь Луны"; HEAV = "×333 000"
else:
    LINES = [["Think Earth pulls the Moon the hardest?", "Myth!"],
             "The Sun pulls the Moon more than twice as hard as Earth does.",
             "Because the Sun is three hundred and thirty thousand times heavier than Earth.",
             "That's why the Moon's path around the Sun is a smooth curve. It never loops back.",
             "Why doesn't it fly away? The Sun pulls Earth too, so they fall around it together.",
             "So the Moon circles the Sun with us, and Earth just keeps it close.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("WHO PULLS THE MOON", "HARDEST: EARTH?"), ("THE SUN PULLS", "2.2× HARDER"), ("THE SUN IS HEAVIER", "BY 333,000×"),
           ("THE MOON'S PATH:", "NO LOOPS"), ("EARTH AND MOON", "FALL TOGETHER"), ("THE MOON CIRCLES", "THE SUN")]
    CHIP = ["", "source: Wikipedia, Universe Today", "but ~390× farther away than the Moon is", "shape simplified — no loops",
            "the Sun speeds them up almost equally", "which planet does the Sun pull hardest? ↓"]
    HEAD = "TUG OF WAR · THE MOON"; EARTH, SUN, MOON = "Earth", "Sun", "Moon"; STAMP_W = "MYTH"; LOOP = "NOT like this"
    PATH = "Moon's path"; HEAV = "×333,000"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ---------------------------------------------------------------- static assets
def _bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    c0, c1 = np.array(INK, np.float32), np.array((34, 16, 56), np.float32)
    a = c0 * (1 - y[..., None]) + c1 * y[..., None] + 0 * x[..., None]
    a += np.array((60, 36, 0), np.float32) * np.exp(-((x - 1.05) ** 2 / 0.12 + (y - 0.5) ** 2 / 0.2))[..., None] * 0.5
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im, "RGBA")
    r = np.random.default_rng(21)
    for i in range(420):
        sx, sy, s = r.uniform(0, W), r.uniform(0, H), r.uniform(0.5, 2.0)
        d.ellipse([sx - s, sy - s, sx + s, sy + s], fill=(230, 230, 255, int(r.uniform(60, 220))))
    return im
BG = _bg()

def _sun(R):
    S = int(R * 3.2); c = S / 2; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rr = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / R
    n = np.random.default_rng(5).random((S // 6 + 1, S // 6 + 1)).astype(np.float32)
    n = cv2.resize(n, (S, S), interpolation=cv2.INTER_CUBIC)
    disk = np.clip((1 - rr) * R * 0.5, 0, 1)
    limb = np.sqrt(np.clip(1 - rr ** 2, 0, 1)) * 0.35 + 0.65
    col = np.stack([np.full_like(rr, 1.0), 0.80 * limb + 0.1 * n, 0.38 * limb + 0.1 * n], -1) * (0.92 + 0.12 * n[..., None])
    glow = np.exp(-np.clip(rr - 1, 0, None) / 0.18) * (rr > 1) * 0.75
    rgb = col * disk[..., None] + np.array([1.0, 0.72, 0.30]) * glow[..., None] * (1 - disk[..., None])
    a = np.maximum(disk, glow)
    out = np.dstack([np.clip(rgb / np.maximum(a[..., None], 1e-3), 0, 1), np.clip(a, 0, 1)])
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")
_SC = {}
def sun(im, cx, cy, R):
    R = int(R)
    if R not in _SC: _SC[R] = _sun(R)
    s = _SC[R]; im.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2))); return im
_SP = {}
def body(im, kind, cx, cy, R, light=(0.75, 0.3, 0.6)):
    k = (kind, int(R), light)
    if k not in _SP: _SP[k] = PS.sprite(kind, R, light=light, seed=2, rot=0.6 if kind == "earth" else 0.0)
    s, (c, _) = _SP[k]; im.alpha_composite(s, (int(cx - c), int(cy - c))); return im

def font(s, w="ExtraBold"): return K.fnt(s, w)
def arrow(d, x0, y0, x1, y1, col, a=1.0, w=18, head=40):
    if a <= 0: return
    ang = math.atan2(y1 - y0, x1 - x0); L = math.hypot(x1 - x0, y1 - y0)
    if L < 4: return
    hx, hy = x1 - head * 0.8 * math.cos(ang), y1 - head * 0.8 * math.sin(ang)
    d.line([x0, y0, hx, hy], fill=(0, 0, 0, int(140 * a)), width=w + 8)
    d.line([x0, y0, hx, hy], fill=col + (int(255 * a),), width=w)
    p = [(x1, y1), (x1 - head * math.cos(ang - 0.5), y1 - head * math.sin(ang - 0.5)), (x1 - head * math.cos(ang + 0.5), y1 - head * math.sin(ang + 0.5))]
    d.polygon(p, fill=col + (int(255 * a),), outline=(0, 0, 0, int(140 * a)))
def lab(d, x, y, text, col, size, a=1.0, anchor="mm"):
    if a <= 0: return
    f = font(size, "Bold")
    d.text((x, y), text, font=f, fill=col + (int(255 * a),), anchor=anchor, stroke_width=3, stroke_fill=(0, 0, 0, int(200 * a)))

# Moon path geometry (scene 3/4/5): Earth on a circle R0 around the Sun; Moon epicycle amplitude chosen so that
# a·k²/R0 = 0.39 (the real value: 384 400/149.6e6 · 12.37²) -> the path stays convex, like the real one.
def moon_pos(cx, cy, R0, th, k):
    a = 0.39 * R0 / k ** 2
    ex, ey = cx + R0 * math.cos(th), cy + R0 * math.sin(th)
    ph = k * th
    return ex, ey, ex + a * math.cos(th + ph), ey + a * math.sin(th + ph)

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    im = BG.copy()
    if sc == 0:
        im = sun(im, 1130, 960, 260)
        im = body(im, "earth", 175, 1060, 95, light=(-0.2, 0.3, 0.9))
        mx, my = 560, 950
        im = body(im, "moon", mx, my, 130, light=(0.8, 0.2, 0.55))
        d = ImageDraw.Draw(im, "RGBA"); a = ease(t / 0.25) if t > 0 else 1.0
        arrow(d, mx - 140, my + 20, mx - 300, my + 50, AZ, 1.0, w=26, head=56)
        arrow(d, mx + 140, my, mx + 210, my, GOLD, 1.0, w=12, head=32)
        lab(d, 175, 1200, EARTH, AZ, 44); lab(d, mx, my + 190, MOON, SIL, 44); lab(d, 830, 960, "?", GOLD, 80)
        return im
    if sc == 1:
        im = sun(im, 1130, 960, 260)
        im = body(im, "earth", 175, 1060, 95, light=(-0.2, 0.3, 0.9))
        mx, my = 560, 950
        im = body(im, "moon", mx, my, 130, light=(0.8, 0.2, 0.55))
        d = ImageDraw.Draw(im, "RGBA"); k = ease((t - 0.15) / 0.7)
        le = 160 - 60 * k; ls = 70 + 250 * k
        arrow(d, mx - 140, my + 20, mx - 140 - le, my + 20 + le * 0.19, AZ, 1.0, w=int(26 - 10 * k), head=int(56 - 16 * k))
        arrow(d, mx + 140, my, mx + 140 + ls, my, GOLD, 1.0, w=int(12 + 18 * k), head=int(32 + 30 * k))
        a = ease((t - 0.8) / 0.3)
        lab(d, 230, 870, "1", AZ, 96, a); lab(d, 800, 840, "2,2" if LANG == "ru" else "2.2", GOLD, 110, a)
        lab(d, 175, 1200, EARTH, AZ, 44); lab(d, mx, my + 190, MOON, SIL, 44)
        return im
    if sc == 2:
        d = ImageDraw.Draw(im, "RGBA")
        cx, cy = 540, 1060; tilt = -0.20 * ease((t - 0.2) / 0.8)   # Sun side (left) goes down
        hl = 330; lx, ly = cx - hl * math.cos(tilt), cy - hl * math.sin(tilt); rx, ry = cx + hl * math.cos(tilt), cy + hl * math.sin(tilt)
        d.polygon([(cx, cy), (cx - 60, cy + 300), (cx + 60, cy + 300)], fill=(70, 60, 110, 255), outline=SIL + (200,))
        d.rounded_rectangle([cx - 140, cy + 290, cx + 140, cy + 316], 10, fill=(70, 60, 110, 255))
        d.line([lx, ly, rx, ry], fill=SIL + (255,), width=14); d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=GOLD + (255,))
        for px, py in ((lx, ly), (rx, ry)):
            d.line([px, py, px - 90, py + 150], fill=SIL + (200,), width=3); d.line([px, py, px + 90, py + 150], fill=SIL + (200,), width=3)
            d.chord([px - 120, py + 110, px + 120, py + 190], 0, 180, fill=(120, 110, 160, 255), outline=SIL + (255,))
        im = sun(im, lx, ly + 20, 120)
        im = body(im, "earth", rx, ry + 136, 17, light=(-0.4, 0.4, 0.8))
        d = ImageDraw.Draw(im, "RGBA")
        lab(d, lx, ly - 150, SUN, GOLD, 46); lab(d, rx, ry + 90, EARTH, AZ, 40)
        k = ease((t - 0.1) / 0.8); n = int(333000 * k)
        txt = (f"×{n:,}".replace(",", " ") if LANG == "ru" else f"×{n:,}") if k < 1 else HEAV
        lab(d, 540, 760, txt, GOLD, 120, ease(t / 0.2))
        return im
    if sc == 3:
        cx, cy, R0, k = -380, 1010, 1100, 7.0
        im = sun(im, cx + 300, cy, 150) if False else im
        d = ImageDraw.Draw(im, "RGBA")
        # Sun glow at left edge
        im = sun(im, 20, cy, 170); d = ImageDraw.Draw(im, "RGBA")
        th0, th1 = -0.36, 0.27
        prog = ease((t - 0.1) / (L * 0.8)); thc = th0 + (th1 - th0) * prog
        # Earth orbit (dashed)
        for i in range(120):
            a0 = th0 + (th1 - th0) * i / 120; a1 = a0 + (th1 - th0) / 240
            d.line([cx + R0 * math.cos(a0), cy + R0 * math.sin(a0), cx + R0 * math.cos(a1), cy + R0 * math.sin(a1)], fill=AZ + (110,), width=3)
        # wrong loopy path, crossed out
        a = ease((t - L * 0.55) / 0.3)
        if a > 0:
            pts = []
            for i in range(240):
                th = -0.42 + 0.30 * i / 240; ex, ey = cx + (R0 - 330) * math.cos(th), cy + (R0 - 330) * math.sin(th)
                ph = th * 120; pts.append((ex + 46 * math.cos(ph), ey + 46 * math.sin(ph)))
            d.line(pts, fill=RED + (int(170 * a),), width=4)
            mx_, my_ = pts[120]; d.line([mx_ - 110, my_ - 110, mx_ + 110, my_ + 110], fill=RED + (int(255 * a),), width=12)
            d.line([mx_ - 110, my_ + 110, mx_ + 110, my_ - 110], fill=RED + (int(255 * a),), width=12)
            lab(d, mx_ + 20, my_ + 170, LOOP, RED, 40, a)
        # Moon trail (true shape)
        pts = []
        for i in range(400):
            th = th0 + (thc - th0) * i / 399; pts.append(moon_pos(cx, cy, R0, th, k)[2:])
        if len(pts) > 1: d.line(pts, fill=SIL + (255,), width=6)
        ex, ey, mx, my = moon_pos(cx, cy, R0, thc, k)
        im = body(im, "earth", ex, ey, 30, light=(-0.9, 0.0, 0.4)); im = body(im, "moon", mx, my, 13, light=(-0.9, 0.0, 0.4))
        d = ImageDraw.Draw(im, "RGBA")
        lab(d, 700, 640 + 0 * t, PATH, SIL, 44, ease((t - 0.4) / 0.3)); lab(d, 250, 1010, SUN, GOLD, 44)
        return im
    if sc == 4:
        cx, cy, R0 = -250, 1000, 900
        im = sun(im, 20, cy, 170); d = ImageDraw.Draw(im, "RGBA")
        for i in range(140):
            a0 = -0.7 + 1.4 * i / 140; a1 = a0 + 0.005
            d.line([cx + R0 * math.cos(a0), cy + R0 * math.sin(a0), cx + R0 * math.cos(a1), cy + R0 * math.sin(a1)], fill=AZ + (90,), width=3)
        th = -0.30 + 0.55 * t / L
        ex, ey = cx + R0 * math.cos(th), cy + R0 * math.sin(th)
        ph = 2.2 * t; mx, my = ex + 150 * math.cos(ph), ey + 150 * math.sin(ph)
        d.ellipse([ex - 150, ey - 150, ex + 150, ey + 150], outline=SIL + (70,), width=2)
        im = body(im, "earth", ex, ey, 70, light=(-0.9, 0.0, 0.4)); im = body(im, "moon", mx, my, 26, light=(-0.9, 0.0, 0.4))
        d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.3) / 0.3)
        for (x, y, Ln) in ((ex, ey, 190), (mx, my, 150)):
            ux, uy = (20 - x), (cy - y); n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
            arrow(d, x + ux * 60, y + uy * 60, x + ux * (60 + Ln), y + uy * (60 + Ln), GOLD, a, w=14, head=36)
        lab(d, ex + 20, ey + 120, EARTH, AZ, 40); lab(d, mx, my - 60, MOON, SIL, 36)
        return im
    if sc == 5:
        cx, cy, R0, k = 540, 980, 330, 13.0
        im = sun(im, cx, cy, 95); d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([cx - R0, cy - R0, cx + R0, cy + R0], outline=AZ + (80,), width=3)
        th1 = -1.6 + 2 * math.pi * 0.85 * ease((t - 0.05) / (L * 0.85))
        pts = [moon_pos(cx, cy, R0, -1.6 + (th1 + 1.6) * i / 599, k)[2:] for i in range(600)]
        d.line(pts, fill=SIL + (230,), width=4)
        ex, ey, mx, my = moon_pos(cx, cy, R0, th1, k)
        im = body(im, "earth", ex, ey, 22, light=((cx - ex) / R0, -(cy - ey) / R0, 0.3)); im = body(im, "moon", mx, my, 10)
        d = ImageDraw.Draw(im, "RGBA"); lab(d, cx, cy + 150, SUN, GOLD, 42)
        return im

# ---------------------------------------------------------------- layout: tug-of-war panel
KNOT = [0.34, None, 0.69, 0.69, 0.69, 0.69]
def panel(im, l1, l2, t, sc, L, instant=False):
    X0, Y0, X1, Y1 = 60, 90, 960, 300
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([X0, Y0, X1, Y1], 28, fill=(10, 6, 26, 225))
    sd.rounded_rectangle([X0 - 10, Y1 + 18, X1 + 10, Y1 + 250], 28, fill=(8, 4, 20, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(2))); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([X0, Y0, X1, Y1], 28, outline=GOLD + (200,), width=3)
    d.text((X0 + 30, Y0 + 40), HEAD, font=mono(30), fill=GOLD + (255,), anchor="lm")
    d.text((X1 - 30, Y0 + 40), f"{sc + 1}/{NS}", font=mono(30), fill=SIL + (255,), anchor="rm")
    # rope
    ry, ra, rb = Y0 + 140, X0 + 130, X1 - 130
    for x in range(ra, rb, 14):
        d.line([x, ry - 7, x + 10, ry + 7], fill=(214, 170, 110, 255), width=6)
    d.line([ra, ry - 9, rb, ry - 9], fill=(150, 110, 60, 255), width=2); d.line([ra, ry + 9, rb, ry + 9], fill=(150, 110, 60, 255), width=2)
    mid = (ra + rb) / 2; d.line([mid, ry - 36, mid, ry + 36], fill=WHITE + (160,), width=3)
    if KNOT[sc] is None: kp = 0.34 + (0.69 - 0.34) * ease((t - 0.15) / 0.7)
    else: kp = KNOT[sc]
    kx = ra + (rb - ra) * kp
    d.rounded_rectangle([kx - 16, ry - 30, kx + 16, ry + 30], 8, fill=RED + (255,), outline=(0, 0, 0, 200), width=2)
    im = body(im, "earth", X0 + 70, ry, 42, light=(0.6, 0.4, 0.7)); im = sun(im, X1 - 70, ry, 40)
    d = ImageDraw.Draw(im, "RGBA")
    # headline
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    f1 = K.fit(d, l1, 56, 860, "Bold"); f2 = K.fit(d, l2, 112, 880)
    d.text((W / 2, Y1 + 70 - (1 - a1) * 14), l1, font=f1, fill=GOLD + (int(255 * a1),), anchor="mm")
    d.text((W / 2, Y1 + 170 + (1 - a2) * 16), l2, font=f2, fill=WHITE + (int(255 * a2),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, int(180 * a2)))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    im = panel(im, *TXT[sc], t, sc, L, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 640, 1300, col=(255, 80, 70), rot=-8)
    if sc == 5: return K.chip(im, CHIP[5], max(0.0, t - L * 0.4), y=1405)
    return K.chip(im, CHIP[sc], t, y=1405) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in [int(s) for s in os.environ.get("SCENES", "0,1,2,3,4,5").split(",")]:
        for kk in [float(x) for x in os.environ.get("KS", "0,0.5,0.97").split(",")]:
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "MoonPull_EN" if LANG == "en" else "MoonPull_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "future"), seed=487, lang=LANG))
