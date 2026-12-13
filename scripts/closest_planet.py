"""Short «Ближайшая к Земле планета — не Венера, а (в среднем) Меркурий» (RU/EN). myth_kit voice/mix.
Facts (Physics Today, Stockman/Monroe/Cordner, 12 Mar 2019, «Venus is not Earth's closest neighbor»; Live Science):
averaged over time Mercury is 1.04 AU from Earth, Venus 1.14 AU (10 000-year PyEphem simulation, <1 % from the
point-circle method); Mercury is on average the closest planet to every other planet, even Neptune.
Venus at closest ≈ 38–42 mln km, behind the Sun ≈ 258–261 mln km; Mercury never farther than ≈ 222 mln km
(aphelia 69.8 + 152.1). Averages computed here (PCM): Mercury 155, Venus 170, Mars 253 mln km.
Graphics: procedural shaded planet sprites (numpy, lit from the Sun), perspective orbit view (cairo), leaderboard bars,
planet grid. NEW layout: LEFT-aligned kicker + big line on a frosted panel, mint (Mercury) vs gold (Venus) palette.
usage: python3 closest_planet.py OUTDIR   (PREVIEW=1 -> stills; LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import cairocffi as cairo

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
MINT, GOLD, RED, WHITE = (110, 240, 200), (255, 200, 90), (255, 70, 60), (242, 242, 246)
AU_KM, AU_MI = 149.6, 92.96

if LANG == "ru":
    LINES = [["Думаешь, ближе всех к Земле — Венера?", "В среднем — нет!"],
             "Да, иногда Венера подлетает на сорок миллионов километров.",
             "Но потом уходит за Солнце — на двести шестьдесят миллионов!",
             "А Меркурий кружит у самого Солнца и далеко не уходит.",
             "Учёные усреднили десять тысяч лет. Ближе всех — Меркурий!",
             "И он в среднем ближе всех даже к Нептуну!",
             "А ты бы ответил: Венера? Пиши в комментариях!",
             "Подпишись — завтра новый факт о космосе.",
             "Итак, вопрос:"]
    TXT = [("ЧТО БЛИЖЕ ВСЕГО К ЗЕМЛЕ?", "ВЕНЕРА?", GOLD), ("ИНОГДА — ДА:", "≈ 40 МЛН КМ", GOLD),
           ("А ПОТОМ — ЗА СОЛНЦЕМ:", "≈ 260 МЛН КМ", RED), ("МЕРКУРИЙ ВСЕГДА У СОЛНЦА:", "МАКС. ≈ 220 МЛН КМ", MINT),
           ("СРЕДНЕЕ ЗА 10 000 ЛЕТ:", "МЕРКУРИЙ — №1", MINT), ("БЛИЖАЙШИЙ СОСЕД", "ДЛЯ ВСЕХ ПЛАНЕТ", MINT),
           ("А ТЫ БЫ ОТВЕТИЛ", "«ВЕНЕРА»?", GOLD)]
    CHIP = ["", "Сближение Венеры с Землёй", "Венера по ту сторону Солнца", "Меркурий: ≈ 80…220 млн км",
            "Physics Today, 2019 · симуляция 10 000 лет", "Даже для Нептуна!", "Пиши в комментариях ↓"]
    NAMES = dict(mercury="Меркурий", venus="Венера", earth="Земля", mars="Марс", jupiter="Юпитер", saturn="Сатурн",
                 uranus="Уран", neptune="Нептун")
    UNIT, UNITK, NOWORD = "млн км", AU_KM, "МИФ"; SEP = " "
    BARS = [("mercury", 155), ("venus", 170), ("mars", 253)]
    STAMP = "НЕТ"
else:
    LINES = [["Think Venus is Earth's closest planet?", "On average, nope!"],
             "Sure, Venus can swing in to about twenty-five million miles.",
             "But then it goes behind the Sun. A hundred and sixty million miles!",
             "Mercury hugs the Sun, so it never gets that far.",
             "Scientists averaged ten thousand years. Mercury wins!",
             "It's the closest planet to every planet. Even Neptune!",
             "Would you have said Venus? Tell me below!",
             "Follow for a new space fact every day.",
             "Quick question:"]
    TXT = [("EARTH'S CLOSEST PLANET?", "VENUS?", GOLD), ("SOMETIMES, YES:", "≈ 25M MILES", GOLD),
           ("THEN, BEHIND THE SUN:", "≈ 160M MILES", RED), ("MERCURY HUGS THE SUN:", "MAX ≈ 138M MILES", MINT),
           ("10,000-YEAR AVERAGE:", "MERCURY IS #1", MINT), ("CLOSEST NEIGHBOR", "TO EVERY PLANET", MINT),
           ("WOULD YOU HAVE SAID", "VENUS?", GOLD)]
    CHIP = ["", "Venus at its closest approach", "Venus on the far side of the Sun", "Mercury: ≈ 50–138M miles",
            "Physics Today, 2019 · 10,000-year simulation", "Even for Neptune!", "Tell me in the comments ↓"]
    NAMES = dict(mercury="Mercury", venus="Venus", earth="Earth", mars="Mars", jupiter="Jupiter", saturn="Saturn",
                 uranus="Uranus", neptune="Neptune")
    UNIT, UNITK = "M mi", AU_MI; SEP = ""
    BARS = [("mercury", 96), ("venus", 106), ("mars", 157)]
    STAMP = "NOPE"

NS = 7
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); STAMP_T = 0.10 + SPLIT

# ------------------------------------------------------------------ background
def _bg():
    r = np.random.default_rng(4)
    yy = np.linspace(0, 1, H)[:, None, None]
    base = np.array((6, 10, 22))[None, None] * (1 - yy) + np.array((3, 14, 16))[None, None] * yy
    img = np.repeat(base, W, axis=1).astype(np.float32)
    acc = np.zeros((96, 54), np.float32)
    for o in range(5):
        n = r.random((3 * 2 ** o, 2 * 2 ** o)).astype(np.float32); acc += cv2.resize(n, (54, 96), interpolation=cv2.INTER_CUBIC) / 2 ** o
    acc = (acc - acc.min()) / (acc.max() - acc.min()); neb = cv2.resize(np.clip(acc - 0.45, 0, 1) * 1.8, (W, H), interpolation=cv2.INTER_CUBIC)
    img += neb[..., None] * np.array((10, 40, 45))[None, None] + (neb ** 2)[..., None] * np.array((30, 10, 40))[None, None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    for _ in range(900):
        x, y = int(r.uniform(0, W)), int(r.uniform(0, H)); b = r.uniform(60, 255) * (r.random() ** 2.2)
        cv2.circle(img, (x, y), 1 if r.random() < 0.9 else 2, (int(b), int(b), int(min(255, b * 1.1))), -1, cv2.LINE_AA)
    return Image.fromarray(img).convert("RGBA")
BG = _bg()

# ------------------------------------------------------------------ planet textures + sphere sprites
def nmap(seed, h=192, w=384, octs=6, b=(3, 6)):
    r = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32)
    for o in range(octs):
        n = r.random((b[0] * 2 ** o, b[1] * 2 ** o)).astype(np.float32)
        n3 = np.tile(n, (1, 3)); big = cv2.resize(n3, (3 * w, h), interpolation=cv2.INTER_CUBIC)[:, w:2 * w]
        acc += big / 1.8 ** o
    return (acc - acc.min()) / (acc.max() - acc.min())
N1, N2, N3 = nmap(1), nmap(2, b=(4, 8)), nmap(3, b=(6, 12))
def mix(a, b, k): return a[None] * (1 - k[..., None]) + b[None] * k[..., None]
def C(*c): return np.array(c, np.float32) / 255

def texture(kind):
    lat = np.linspace(1, -1, 192)[:, None] * np.ones((1, 384))
    if kind == "earth":
        land = np.clip((N1 - 0.52) * 9, 0, 1) * (np.abs(lat) < 0.86)
        t = mix(C(20, 60, 140), C(60, 120, 60), land); t = t * (1 - (land * (N3 > 0.6))[..., None] * 0.3) + (land * (N3 > 0.6))[..., None] * C(150, 120, 80) * 0.3
        ice = np.clip((np.abs(lat) - 0.82) * 12, 0, 1); t = t * (1 - ice[..., None]) + ice[..., None] * C(235, 240, 250)
        cl = np.clip((N2 - 0.55) * 4, 0, 0.9); t = t * (1 - cl[..., None]) + cl[..., None] * C(250, 250, 255)
    elif kind == "venus":
        sw = np.sin(lat * 7 + N1 * 5) * 0.5 + 0.5; t = mix(C(205, 165, 95), C(245, 225, 170), sw * 0.8 + N2 * 0.2)
    elif kind == "mercury":
        cr = np.clip((N3 - 0.62) * 6, 0, 1); t = mix(C(120, 115, 110), C(175, 170, 162), N1 * 0.8 + N2 * 0.2); t = t * (1 - 0.35 * cr[..., None])
    elif kind == "mars":
        t = mix(C(170, 70, 35), C(215, 120, 70), N1); ice = np.clip((np.abs(lat) - 0.9) * 15, 0, 1); t = t * (1 - ice[..., None]) + ice[..., None] * C(240, 235, 230)
    elif kind == "jupiter":
        b = np.sin(lat * 22 + N1 * 2.5) * 0.5 + 0.5; t = mix(C(150, 105, 70), C(235, 215, 185), b)
    elif kind == "saturn":
        b = np.sin(lat * 16 + N1 * 1.5) * 0.5 + 0.5; t = mix(C(190, 160, 110), C(235, 215, 165), b)
    elif kind == "uranus":
        t = mix(C(140, 205, 215), C(175, 230, 235), N2 * 0.4 + 0.3)
    else:  # neptune
        b = np.sin(lat * 9 + N1 * 3) * 0.5 + 0.5; t = mix(C(30, 70, 175), C(70, 120, 220), b)
    return np.clip(t, 0, 1).astype(np.float32)
TEX = {k: texture(k) for k in ("earth", "venus", "mercury", "mars", "jupiter", "saturn", "uranus", "neptune")}
RIM = dict(earth=(0.45, 0.7, 1.0), venus=(1.0, 0.85, 0.5), mercury=None, mars=(1, 0.6, 0.4), jupiter=None, saturn=None,
           uranus=(0.6, 0.95, 1), neptune=(0.4, 0.6, 1))

def sphere(kind, R, L, rot=0.0, amb=0.035):
    """RGBA sprite (2R+2)^2 of a lit textured sphere. L = light direction (x right, y up, z to viewer)."""
    R = max(3, int(R)); S = 2 * R + 2
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); nx = (xx - R - 0.5) / R; ny = -(yy - R - 0.5) / R
    rr = nx * nx + ny * ny; nz = np.sqrt(np.clip(1 - rr, 0, 1))
    lat = np.arcsin(np.clip(ny, -1, 1)); lon = (np.arctan2(nx, nz) + rot) % (2 * np.pi)
    tex = TEX[kind]; ty = ((1 - (lat / (np.pi / 2) + 1) / 2) * 191).astype(int); tx = (lon / (2 * np.pi) * 383).astype(int)
    col = tex[np.clip(ty, 0, 191), np.clip(tx, 0, 383)]
    L = np.array(L, np.float32); L /= np.linalg.norm(L)
    dif = nx * L[0] + ny * L[1] + nz * L[2]; lit = np.clip(dif * 1.1 + 0.08, 0, 1) ** 0.85
    out = col * (amb + (1 - amb) * lit[..., None])
    if RIM[kind] is not None:
        fr = (1 - nz) ** 3 * np.clip(dif + 0.35, 0, 1); out = out + fr[..., None] * np.array(RIM[kind]) * 0.7
    a = np.clip((1 - np.sqrt(rr)) * R, 0, 1)
    rgba = np.dstack([np.clip(out, 0, 1) * 255, a * 255]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")

def put(im, spr, cx, cy): im.alpha_composite(spr, (int(round(cx - spr.width / 2)), int(round(cy - spr.height / 2))))
def halo(im, cx, cy, r, rgb, a):
    s, cr = K.canvas(); K.glow(cr, cx, cy, r, tuple(c / 255 for c in rgb), a); im.alpha_composite(K.to_pil(s))

def saturn(im, cx, cy, R, L, rot=0.0):
    ring = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ring)
    for k, al in ((2.25, 150), (2.0, 200), (1.7, 170), (1.45, 90)):
        d.ellipse([cx - R * k, cy - R * k * 0.32, cx + R * k, cy + R * k * 0.32], outline=(225, 205, 160, al), width=max(2, int(R * 0.12)))
    back_ = ring.crop((0, 0, W, int(cy))); im.alpha_composite(back_, (0, 0))
    put(im, sphere("saturn", R, L, rot), cx, cy)
    front = ring.crop((0, int(cy), W, H)); im.alpha_composite(front, (0, int(cy)))

# ------------------------------------------------------------------ orbit view (perspective)
SCX, SCY, DCAM, ELEV, SC = 540, 880, 4.0, math.radians(50), 430
def proj(x, y):
    d = DCAM + y * math.cos(ELEV); return SCX + SC * DCAM * x / d, SCY - SC * DCAM * y * math.sin(ELEV) / d, DCAM / d
PER = dict(mercury=87.97, venus=224.7, earth=365.26); RAD = dict(mercury=0.387, venus=0.723, earth=1.0)
def pos(p, days, th0):
    a = th0[p] + 2 * math.pi * days / PER[p]; return RAD[p] * math.cos(a), RAD[p] * math.sin(a)
def orbit(cr, r, rgb, a, w=2.5):
    for i in range(181):
        th = 2 * math.pi * i / 180; x, y, _ = proj(r * math.cos(th), r * math.sin(th))
        (cr.move_to if i == 0 else cr.line_to)(x, y)
    cr.set_source_rgba(*rgb, a); cr.set_line_width(w); cr.stroke()
def light_dir(px, py):
    # world vector planet->Sun, to view coords (x right, y up, z to viewer)
    lx, ly = -px, -py; n = math.hypot(lx, ly) + 1e-6; lx, ly = lx / n, ly / n
    return (lx, ly * math.sin(ELEV), -ly * math.cos(ELEV) + 0.15)
def sun(im, cx, cy, r=46):
    halo(im, cx, cy, r * 9, (255, 170, 60), 0.35); halo(im, cx, cy, r * 3.2, (255, 210, 120), 0.75)
    d = ImageDraw.Draw(im); d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 246, 220))
def pill(im, x, y, text, col, size=42):
    d = ImageDraw.Draw(im, "RGBA"); f = K.fnt(size, "ExtraBold"); w = d.textlength(text, font=f)
    x = min(max(x, w / 2 + 40), 900 - w / 2)
    d.rounded_rectangle([x - w / 2 - 22, y - 34, x + w / 2 + 22, y + 34], 34, fill=(6, 10, 18, 215), outline=col + (255,), width=3)
    d.text((x, y), text, font=f, fill=col + (255,), anchor="mm")
def ruler(im, a, b, col, label, prog=1.0):
    s, cr = K.canvas(); bx = a[0] + (b[0] - a[0]) * prog; by = a[1] + (b[1] - a[1]) * prog
    cr.move_to(*a); cr.line_to(bx, by); cr.set_source_rgba(*(c / 255 for c in col), 0.95); cr.set_line_width(5); cr.set_dash([18, 12]); cr.stroke()
    im.alpha_composite(K.to_pil(s))
    if label and prog > 0.6:
        mx, my = (a[0] + bx) / 2, (a[1] + by) / 2; dx, dy = bx - a[0], by - a[1]; n = math.hypot(dx, dy) + 1e-6
        px, py = -dy / n, dx / n
        if px * (mx - SCX) + py * (my - SCY) < 0: px, py = -px, -py      # side away from the Sun
        pill(im, 540, 470, label, col, 50)
def fmt(au):
    v = au * UNITK; v = int(round(v / 5.0) * 5); return f"≈ {v}{SEP}{UNIT}"

def orbit_scene(im, days, show, focus, th0, label=True, prog=1.0, band=None):
    s, cr = K.canvas()
    orbit(cr, 1.0, (0.55, 0.75, 1), 0.45); orbit(cr, 0.723, (1, 0.8, 0.4), 0.5 if "venus" in show else 0.15)
    orbit(cr, 0.387, (0.45, 0.95, 0.8), 0.55 if "mercury" in show else 0.15)
    im.alpha_composite(K.to_pil(s))
    objs = []
    for p in ("mercury", "venus", "earth"):
        x, y = pos(p, days, th0); sx, sy, k = proj(x, y); objs.append((y, p, sx, sy, k, x))
    ex, ey = pos("earth", days, th0); E = proj(ex, ey)
    # draw far-to-near; Sun at y=0
    drawn_sun = False
    for y, p, sx, sy, k, x in sorted(objs, key=lambda o: -o[0]):
        if not drawn_sun and y < 0: sun(im, SCX, SCY); drawn_sun = True
        if p not in show and p != "earth": continue
        R = dict(mercury=34, venus=48, earth=54)[p] * k
        if p == focus: halo(im, sx, sy, R * 3.2, MINT if p == "mercury" else GOLD, 0.45)
        put(im, sphere(p, R, light_dir(x, y), rot=days * 0.05, amb=0.16), sx, sy)
    if not drawn_sun: sun(im, SCX, SCY)
    d = ImageDraw.Draw(im, "RGBA"); f = K.fnt(34, "Bold")
    for y, p, sx, sy, k, x in objs:
        if p in show or p == "earth":
            d.text((sx, sy + (-1 if (p == 'venus' or sy > 1180) else 1) * (60 * k + 26)), NAMES[p], font=f, fill=(235, 240, 245, 230), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, 200))
    if focus:
        fx, fy = pos(focus, days, th0); F = proj(fx, fy)
        dist = math.hypot(fx - ex, fy - ey)
        ruler(im, (E[0], E[1]), (F[0], F[1]), MINT if focus == "mercury" else GOLD, fmt(dist) if label else None, prog)
    return im

# ------------------------------------------------------------------ text: left-aligned kicker + big line on frosted panel
def headline(im, l1, l2, col, t, instant=False, y=150):
    d = ImageDraw.Draw(im, "RGBA")
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    f1 = K.fit(d, l1, 50, 800, "Bold"); f2 = K.fit(d, l2, 108, 820)
    w = max(d.textlength(l1, font=f1), d.textlength(l2, font=f2))
    bk = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(bk)
    bd.rounded_rectangle([50, y - 26, 50 + w + 90, y + 214], 28, fill=(3, 8, 14, int(175 * max(a1, a2))))
    im = Image.alpha_composite(im, bk.filter(ImageFilter.GaussianBlur(14))); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([62, y + 4, 74, y + 196], 6, fill=col + (int(255 * a2),))
    if a1 > 0: d.text((100 - (1 - a1) * 30, y + 34), l1, font=f1, fill=WHITE + (int(255 * a1),), anchor="lm")
    if a2 > 0: d.text((100 - (1 - a2) * 40, y + 128), l2, font=f2, fill=col + (int(255 * a2),), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0, int(210 * a2)))
    return im

# ------------------------------------------------------------------ scenes
TH0 = dict(earth=math.radians(-25), venus=math.radians(-25), mercury=math.radians(-25))
def art(sc, t, L):
    im = BG.copy(); k = t / max(L, 0.1)
    if sc == 0:
        Ls = (0.75, 0.45, 0.5)
        halo(im, 1150, 420, 900, (255, 180, 80), 0.22)
        put(im, sphere("earth", 250 + 8 * k, Ls, rot=1.2 + t * 0.12), 300, 1170)
        halo(im, 730, 760, 330, GOLD, 0.35); put(im, sphere("venus", 140 + 10 * k, Ls, rot=t * 0.05), 730 - 20 * k, 760)
        halo(im, 850, 1180, 150, MINT, 0.25); put(im, sphere("mercury", 48, Ls, rot=t * 0.1), 850, 1180 - 10 * k)
        d = ImageDraw.Draw(im, "RGBA"); f = K.fnt(40, "Bold")
        d.text((730, 935), NAMES["venus"], font=f, fill=GOLD + (255,), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, 220))
        d.text((850, 1262), NAMES["mercury"], font=K.fnt(34, "Bold"), fill=MINT + (230,), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, 220))
        if t >= STAMP_T: im = K.stamp(im, STAMP, t - STAMP_T, 720, 760, RED, rot=-10)
    elif sc == 1:
        days = -8 + 16 * k; im = orbit_scene(im, days, ("venus",), "venus", TH0, prog=ease(t / 0.6))
    elif sc == 2:
        days = 292 * ease(min(1, t / min(1.4, L * 0.6))); im = orbit_scene(im, days, ("venus",), "venus", TH0)
    elif sc == 3:
        th = dict(TH0); days = 116 * ease(min(1, t / (L * 0.8)))
        im = orbit_scene(im, days, ("mercury", "venus"), "mercury", th)
    elif sc == 4:
        d = ImageDraw.Draw(im, "RGBA"); vmax = BARS[-1][1]
        for i, (p, v) in enumerate(BARS):
            y = 640 + i * 250; g = ease((t - 0.15 - i * 0.12) / 0.55); win = i == 0
            if win and t > 1.0: halo(im, 150, y, 170, MINT, 0.45 * ease((t - 1.0) / 0.3)); d = ImageDraw.Draw(im, "RGBA")
            put(im, sphere(p, 72, (0.7, 0.4, 0.6), rot=t * 0.2 + i), 150, y)
            d.text((262, y - 62), NAMES[p], font=K.fnt(44, "Bold"), fill=WHITE + (255,), anchor="lm")
            bw = 600 * v / vmax * g; col = MINT if win else (GOLD if p == "venus" else (215, 110, 70))
            d.rounded_rectangle([262, y - 22, 262 + max(bw, 30), y + 52], 18, fill=col + (235,))
            if g > 0.98:
                d.text((262 + bw - 22, y + 15), f"{v}{SEP}{UNIT}", font=K.fnt(40, "ExtraBold"), fill=(10, 14, 20, 255), anchor="rm")
            if win and t > 1.0:
                a = ease((t - 1.0) / 0.25); cx, cy = 92, y - 60
                d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(255, 205, 70, int(255 * a)), outline=(255, 245, 200, int(255 * a)), width=4)
                d.text((cx, cy + 2), "1", font=K.fnt(50, "ExtraBold"), fill=(40, 30, 10, int(255 * a)), anchor="mm")
        d.text((262, 640 + 3 * 250 - 70), ("в среднем от Земли" if LANG == "ru" else "average distance from Earth"),
               font=K.fnt(36, "Medium"), fill=(200, 210, 220, 200), anchor="lm")
    elif sc == 5:
        grid = [("venus", 200, 640, 70), ("earth", 450, 640, 74), ("mars", 700, 640, 58), ("jupiter", 250, 900, 100),
                ("saturn", 620, 900, 70), ("uranus", 250, 1170, 76), ("neptune", 610, 1170, 104)]
        step = (L * 0.72) / 7
        for i, (p, x, y, R) in enumerate(grid):
            pulse = 1 + 0.08 * math.sin(t * 6) if p == "neptune" and t > step * 6 else 1
            if p == "saturn": saturn(im, x, y, R, (0.7, 0.4, 0.6), t * 0.2)
            else: put(im, sphere(p, R * pulse, (0.7, 0.4, 0.6), rot=t * 0.2 + i), x, y)
            d = ImageDraw.Draw(im, "RGBA")
            d.text((x, y + R + 34), NAMES[p], font=K.fnt(34, "Bold"), fill=(225, 230, 240, 230), anchor="mm")
            a = ease((t - 0.2 - i * step) / 0.2)
            if a > 0:
                bx, by = x + R * 0.8 + 10, y - R * 0.8
                d.ellipse([bx - 34, by - 34, bx + 34, by + 34], fill=MINT + (int(255 * a),), outline=(10, 30, 26, int(255 * a)), width=4)
                d.line([(bx - 15, by + 1), (bx - 4, by + 13), (bx + 17, by - 12)], fill=(8, 30, 25, int(255 * a)), width=8, joint="curve")
        d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([92, 1322, 128, 1358], fill=MINT + (255,)); d.line([(101, 1340), (108, 1348), (120, 1332)], fill=(8, 30, 25, 255), width=5)
        d.text((146, 1340), ("ближе всех в среднем: Меркурий" if LANG == "ru" else "closest on average: Mercury"),
               font=K.fnt(36, "Bold"), fill=MINT + (235,), anchor="lm")
    elif sc == 6:
        halo(im, 540, 960, 520, MINT, 0.35)
        put(im, sphere("mercury", 280, (0.75, 0.45, 0.5), rot=t * 0.15), 540, 960)
        halo(im, 210, 1290, 150, GOLD, 0.25); put(im, sphere("venus", 70, (0.75, 0.45, 0.5), rot=t * 0.05), 210, 1290)
        d = ImageDraw.Draw(im, "RGBA")
        d.text((540, 960), "?", font=K.fnt(int(260 * (1 + 0.04 * math.sin(t * 5))), "ExtraBold"), fill=(255, 255, 255, 235),
               anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0, 160))
    return K.vignette(im, 0.4)

def draw(sc, t, L):
    im = art(sc, t, L); l1, l2, col = TXT[sc]
    im = headline(im, l1, l2, col, t, instant=(sc == 0))
    return K.chip(im, CHIP[sc], t, y=1380)

if os.environ.get("PREVIEW"):
    TT = {0: 0.0, 1: 1.2, 2: 1.4, 3: 2.0, 4: 2.2, 5: 2.6, 6: 1.0}
    for sc in range(NS):
        tt = TT[sc]
        if sc == 0 and os.environ.get("T0"): tt = float(os.environ["T0"])
        draw(sc, min(tt, D[sc] - 0.05), D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}.jpg", quality=88)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "ClosestPlanet_EN" if LANG == "en" else "ClosestPlanet_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "pulse"), seed=257, lang=LANG))
