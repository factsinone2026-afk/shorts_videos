"""Short «Думаешь, Земля делает оборот за 24 часа? Миф» (RU/EN). myth_kit voice/mix, NEW «top band» layout.
Facts (checked 17 Dec 2026):
- EarthSky «What is sidereal time?»: "A sidereal day – 23 hours 56 minutes and 4.1 seconds – is the amount of time needed
  to complete one rotation"; in that time Earth "moves along its orbit by over 2.5 million kilometers"; "To end up facing
  the sun again, the Earth has to rotate for another four minutes"; stars rise four minutes earlier every night.
- Durham University «Solar vs sidereal day»: PSID = 23h 56m 04s; "In 24 hours the Earth rotates ~361° and the Earth
  revolves ~1° around the Sun"; 1/PSID = 1/PSOLAR + 1/PYEAR -> one more rotation per year than solar days (365 -> 366).
Graphics: real-coastline 3D Earth (Natural Earth 110m land mask, /home/claude/earth_land.npz), polar view with a
marker that sweeps one full turn to a star, top-down orbit with the Sun glowing from the left edge, star-vs-Sun angle
diagram (angle exaggerated, said on screen), three night panels with clocks, 366-tick dial.
Palette: ultraviolet night + lime + hot pink + ice. Layout: full-width TOP BAND (mono kicker + big line + time bar).
usage: python3 sidereal_day.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
LIME, PINK, ICE, AMBER, WHT = (190, 255, 70), (255, 80, 170), (150, 210, 255), (255, 196, 80), (245, 248, 255)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def mono(s): return ImageFont.truetype(MONO, s)

if LANG == "ru":
    LINES = [["Думаешь, Земля делает оборот за двадцать четыре часа?", "Это миф!"],
             "Относительно звёзд — двадцать три часа пятьдесят шесть минут.",
             "За это время она пролетает по орбите больше двух с половиной миллионов километров.",
             "Чтобы снова встать к Солнцу, нужно довернуться почти на градус — ещё четыре минуты.",
             "Поэтому звёзды восходят каждую ночь на четыре минуты раньше.",
             "Поэтому в году триста шестьдесят пять суток, но триста шестьдесят шесть оборотов!",
             "Подпишись — завтра новый миф о небе.",
             "Итак, вопрос:"]
    TXT = [("ОДИН ОБОРОТ ЗЕМЛИ —", "24 ЧАСА?", LIME), ("ОТНОСИТЕЛЬНО ЗВЁЗД", "23 Ч 56 МИН", LIME),
           ("ЗА ЭТО ВРЕМЯ ПО ОРБИТЕ", "2,5 МЛН КМ", ICE), ("ЧТОБЫ ДОГНАТЬ СОЛНЦЕ", "+1° = +4 МИН", PINK),
           ("ЗВЁЗДЫ ВОСХОДЯТ", "НА 4 МИН РАНЬШЕ", LIME), ("365 СУТОК В ГОДУ, НО ОБОРОТОВ", "366!", LIME)]
    CHIP = ["", "звёздные сутки · EarthSky", "≈ 30 км в секунду", "угол увеличен для наглядности",
            "каждую ночь", "а ты знал? пиши в комментах ↓"]
    STAMP_W = "МИФ"; STAR, SUN, NIGHT, KM = "звезда", "Солнце", "ночь", "2,5 млн км"
    CLK_PLUS = ("23:56", "+4 мин", "24:00")
else:
    LINES = [["Think Earth spins once in twenty-four hours?", "That's a myth!"],
             "Against the stars, one spin takes twenty-three hours fifty-six minutes.",
             "Meanwhile, it flies over one and a half million miles around the Sun.",
             "To face the Sun again, it turns almost a degree more: four minutes.",
             "That's why stars rise four minutes earlier every night.",
             "So a year has three hundred sixty-five days, but three hundred sixty-six spins!",
             "Follow for more sky myths.",
             "Quick question:"]
    TXT = [("ONE SPIN OF EARTH =", "24 HOURS?", LIME), ("MEASURED BY THE STARS", "23 H 56 MIN", LIME),
           ("MEANWHILE, ALONG ITS ORBIT", "1.6 MILLION MI", ICE), ("TO CATCH UP WITH THE SUN", "+1° = +4 MIN", PINK),
           ("STARS RISE", "4 MIN EARLIER", LIME), ("365 DAYS A YEAR, BUT SPINS:", "366!", LIME)]
    CHIP = ["", "sidereal day · EarthSky", "≈ 18 miles per second", "angle exaggerated to show it",
            "every single night", "did you know? tell me below ↓"]
    STAMP_W = "MYTH"; STAR, SUN, NIGHT, KM = "star", "Sun", "night", "1.6M mi"
    CLK_PLUS = ("23:56", "+4 min", "24:00")
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ---------------------------------------------------------------- real-coastline Earth texture
LAND = np.load("/home/claude/earth_land.npz")["land"]
def earth_tex():
    f1, f2, f3 = MG.fbm(31, oct=9, g_=0.58), MG.fbm(32, oct=9, g_=0.6), MG.fbm(33, oct=9, g_=0.62)
    lat = np.abs(MG.LAT) * np.ones((1, MG.TW)); land = cv2.GaussianBlur(LAND, (0, 0), 0.8)
    ocean = np.array([0.015, 0.08, 0.26]) * (0.8 + 0.4 * f2[..., None])
    dry = np.clip(np.clip(1 - np.abs(np.degrees(lat) - 24) / 14, 0, 1) * 0.9 + (f3 - 0.5) * 0.6, 0, 1)[..., None]
    lc = np.array([0.08, 0.22, 0.07]) * (1 - f3[..., None] * 0.5) * (1 - dry) + np.array([0.62, 0.38, 0.18]) * (0.85 + 0.3 * f1[..., None]) * dry
    ice = np.clip((lat - 1.22) * 5, 0, 1)[..., None] * 0.85
    col = ocean * (1 - land[..., None]) + lc * land[..., None]; col = col * (1 - ice) + 0.55 * ice
    cl = np.clip((f2 * 0.6 + f3 * 0.6 - 0.70) * 3.0, 0, 1) * 0.5
    return np.clip(col * (1 - cl[..., None]) + 0.95 * cl[..., None], 0, 1).astype(np.float32)
MG.EARTH = earth_tex()

def earth_img(img, cx, cy, R, body, view, light): MG.sphere(img, cx, cy, R, body, view, light, "earth")
EQ_VIEW = MG.view_basis(0.32, 0.0)
POLE_VIEW = MG.view_basis(math.pi / 2 - 1e-4, 0.0)        # looking down on the North Pole; screen up = world -z
BODY0 = MG.frame_basis((0, 0, 1))
def screen_pt(body, view, lat, lon, cx, cy, R):
    loc = np.array([math.cos(lat) * math.sin(lon), math.sin(lat), math.cos(lat) * math.cos(lon)])
    w = loc @ body; return cx + R * (w @ view[0]), cy - R * (w @ view[1]), w @ view[2]

def space_bg(t, seed=3, drift=(0, 0)):
    img = MG.stars(W, H, seed=seed, t=t, n=900, drift=drift) * 0.9
    yy = np.linspace(0, 1, H)[:, None, None]
    img += np.array([0.05, 0.02, 0.10]) * (1 - yy) + np.array([0.02, 0.0, 0.05])
    return img
def to_im(img):
    return Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8)).convert("RGBA")

def pill_clock(im, cx, cy, txt, col, size=104, a=1.0, sub=None):
    if a <= 0: return im
    d = ImageDraw.Draw(im, "RGBA"); f = mono(size); w = d.textlength(txt, font=f)
    d.rounded_rectangle([cx - w / 2 - 40, cy - size * 0.72, cx + w / 2 + 40, cy + size * 0.72], 26,
                        fill=(8, 6, 18, int(220 * a)), outline=col + (int(255 * a),), width=6)
    d.text((cx, cy + 2), txt, font=f, fill=col + (int(255 * a),), anchor="mm")
    if sub: d.text((cx, cy + size * 0.72 + 34), sub, font=K.fnt(36, "Bold"), fill=WHT + (int(220 * a),), anchor="mm")
    return im

def glow_dot(im, x, y, r, col, a=1.0):
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.ellipse([x - r * 3, y - r * 3, x + r * 3, y + r * 3], fill=col + (int(110 * a),))
    im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(r * 1.2)))
    d = ImageDraw.Draw(im); d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(255 * a))); return im

def arrow(d, x0, y0, x1, y1, col, w=7, head=26, a=1.0):
    d.line([x0, y0, x1, y1], fill=col + (int(255 * a),), width=w)
    ang = math.atan2(y1 - y0, x1 - x0)
    p = [(x1, y1), (x1 - head * math.cos(ang - 0.4), y1 - head * math.sin(ang - 0.4)), (x1 - head * math.cos(ang + 0.4), y1 - head * math.sin(ang + 0.4))]
    d.polygon(p, fill=col + (int(255 * a),))

def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm"):
    d.text((x, y), txt, font=K.fnt(size, "Bold"), fill=col + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))

# ---------------------------------------------------------------- scenes
SUNX, SUNY, ORB = -70, 900, 610          # Sun off-screen left, orbit radius in px
def orbit_xy(deg): a = math.radians(deg); return SUNX + ORB * math.cos(a), SUNY - ORB * math.sin(a)

def sun_bg(t):
    img = space_bg(t, seed=8) * 0.7
    img += MG.sun_glow(W, H, SUNX, SUNY, 230) * 0.55
    im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
    d.ellipse([SUNX - 190, SUNY - 190, SUNX + 190, SUNY + 190], fill=(255, 214, 120, 255))
    d.ellipse([SUNX - 150, SUNY - 150, SUNX + 150, SUNY + 150], fill=(255, 240, 190, 255))
    # orbit arc
    pts = [orbit_xy(a) for a in np.linspace(-40, 40, 120)]
    d.line(pts, fill=(150, 170, 255, 90), width=4)
    return im

def art(sc, t, L):
    if sc == 0:
        img = space_bg(t, drift=(4, 0))
        body = MG.spin(MG.frame_basis((0.2, 0, 1)), 0.9 + t * 0.55)
        earth_img(img, 540, 880, 340, body, EQ_VIEW, (-0.6, 0.35, 0.75))
        im = to_im(img)
        return pill_clock(im, 540, 1240, "24:00:00?", WHT, 96)
    if sc == 1:
        img = space_bg(t, seed=5)
        k = ease(t / 1.4); ang = -2 * math.pi * k
        body = MG.spin(MG.frame_basis((1, 0, 0)), ang)
        cx, cy, R = 400, 880, 240
        earth_img(img, cx, cy, R, body, POLE_VIEW, (-0.75, 0.5, -0.35))
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        # marker: a point on the surface (lat 35, lon 0) -> line from centre through it
        x, y, _ = screen_pt(body, POLE_VIEW, math.radians(35), 0.0, cx, cy, R)
        ux, uy = (x - cx), (y - cy); n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
        d.line([cx, cy, cx + ux * (R + 70), cy + uy * (R + 70)], fill=PINK + (255,), width=8)
        d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=PINK)
        sx, sy = cx + (R + 200) * ux0, cy + (R + 200) * uy0
        im = glow_dot(im, sx, sy, 14, (200, 220, 255)); d = ImageDraw.Draw(im, "RGBA")
        label(d, sx, sy - 60, STAR, ICE, 40)
        if k >= 0.999:
            d.line([cx + ux * (R + 70), cy + uy * (R + 70), sx - ux0 * 30, sy - uy0 * 30], fill=PINK + (150,), width=4)
        return pill_clock(im, 540, 1240, "23:56:04", LIME, 104, a=ease((t - 0.3) / 0.25))
    if sc == 2:
        im = sun_bg(t); d = ImageDraw.Draw(im, "RGBA")
        k = ease((t - 0.15) / 1.6); a0, a1 = -26, 26; ak = a0 + (a1 - a0) * k
        pts = [orbit_xy(a) for a in np.linspace(a0, ak, 60)]
        if len(pts) > 1: d.line(pts, fill=ICE + (255,), width=10)
        img = np.array(im.convert("RGB")).astype(np.float32) / 255
        ex, ey = orbit_xy(ak)
        earth_img(img, ex, ey, 95, MG.spin(MG.frame_basis((1, 0, 0)), -t * 2.2), POLE_VIEW, (-1, 0.5, 0))
        im = to_im(img ** 1.1); d = ImageDraw.Draw(im, "RGBA")
        sx, sy = orbit_xy(a0); d.ellipse([sx - 10, sy - 10, sx + 10, sy + 10], fill=ICE)
        b = ease((t - 1.6) / 0.3)
        mx, my = orbit_xy(0); label(d, mx + 130, my, KM, ICE, 62, b, "lm")
        label(d, 20, 1150, SUN, AMBER, 46, 1.0, "lm")
        return im
    if sc == 3:
        im = sun_bg(t); d = ImageDraw.Draw(im, "RGBA")
        A, B = orbit_xy(0), orbit_xy(26)
        img = np.array(im.convert("RGB")).astype(np.float32) / 255
        earth_img(img, A[0], A[1], 70, MG.frame_basis((1, 0, 0)), POLE_VIEW, (-1, 0.5, 0))
        k = ease((t - 0.9) / 0.9)
        angB = math.radians(26) * k
        earth_img(img, B[0], B[1], 95, MG.spin(MG.frame_basis((1, 0, 0)), angB), POLE_VIEW, (-1, 0.5, 0))
        im = to_im(img ** 1.1)
        dim = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(dim).ellipse([A[0] - 75, A[1] - 75, A[0] + 75, A[1] + 75], fill=(0, 0, 0, 110))
        im = Image.alpha_composite(im, dim); d = ImageDraw.Draw(im, "RGBA")
        # star direction (parallel arrows to the left) and Sun direction from B
        a = ease(t / 0.35)
        arrow(d, A[0] - 80, A[1], 150, A[1], PINK, a=a * 0.6)
        arrow(d, B[0] - 100, B[1], 60, B[1], PINK, a=a)
        label(d, 60, B[1] - 50, STAR, PINK, 40, a, "lm")
        # Sun line from B
        s = ease((t - 0.5) / 0.4)
        vx, vy = SUNX - B[0], SUNY - B[1]; n = math.hypot(vx, vy); vx, vy = vx / n, vy / n
        if s > 0: arrow(d, B[0] + vx * 100, B[1] + vy * 100, B[0] + vx * (100 + 300 * s), B[1] + vy * (100 + 300 * s), AMBER, a=s)
        # marker on Earth B swings from star direction to Sun direction
        m_ang = math.pi + angB * (-1)   # screen angle: pi = left; rotate towards the Sun (down-left)
        th = math.atan2(vy, vx); cur = math.pi + (th - math.pi if th > 0 else th + math.pi) * k
        d.line([B[0], B[1], B[0] + math.cos(cur) * 150, B[1] + math.sin(cur) * 150], fill=LIME + (255,), width=8)
        # wedge
        if s > 0.5:
            d.arc([B[0] - 230, B[1] - 230, B[0] + 230, B[1] + 230], math.degrees(th) % 360, 180, fill=WHT + (230,), width=5)
            label(d, B[0] - 290, B[1] + 70, "≈1°", WHT, 58, ease((t - 0.8) / 0.3))
        c = ease((t - 1.3) / 0.3)
        return pill_clock(im, 540, 1240, f"{CLK_PLUS[0]} {CLK_PLUS[1]} = {CLK_PLUS[2]}", PINK, 66, a=c)
    if sc == 4:
        im = Image.new("RGBA", (W, H), (6, 4, 16, 255))
        clocks = ["21:00", "20:56", "20:52"]
        for i in range(3):
            a = ease((t + 0.35 - 0.35 * i) / 0.35)
            if a <= 0: continue
            x0 = 70 + i * 320; y0 = 470 + int((1 - a) * 80); pw, ph = 290, 700
            pan = space_bg(t + i, seed=20 + i)[:ph, :pw].copy()
            yy = np.linspace(0, 1, ph)[:, None, None]; pan += np.array([0.06, 0.02, 0.14]) * yy
            pi_ = to_im(pan); pd = ImageDraw.Draw(pi_, "RGBA")
            # horizon hills
            hx = np.linspace(0, pw, 40); hy = 560 + 18 * np.sin(hx / 37 + 1.3) + 10 * np.sin(hx / 13)
            pd.polygon(list(zip(hx, hy)) + [(pw, ph), (0, ph)], fill=(3, 2, 8, 255))
            pi_ = glow_dot(pi_, 150, 470, 11, (200, 220, 255)); pd = ImageDraw.Draw(pi_, "RGBA")
            pd.text((pw / 2, 60), f"{NIGHT} {i + 1}" if LANG == "en" else f"{i + 1}-я {NIGHT}", font=K.fnt(36, "Bold"), fill=WHT, anchor="mm")
            pd.rounded_rectangle([20, 600, pw - 20, 680], 18, fill=(8, 6, 18, 235), outline=LIME if i else WHT, width=4)
            pd.text((pw / 2, 641), clocks[i], font=mono(58), fill=LIME if i else WHT, anchor="mm")
            mask = Image.new("L", (pw, ph), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw - 1, ph - 1], 24, fill=int(255 * a))
            im.paste(pi_, (x0, y0), mask)
            ImageDraw.Draw(im, "RGBA").rounded_rectangle([x0, y0, x0 + pw, y0 + ph], 24, outline=(255, 255, 255, int(70 * a)), width=3)
        b = ease((t - 1.3) / 0.3)
        if b > 0:
            d = ImageDraw.Draw(im, "RGBA")
            for i in (1, 2): label(d, 70 + i * 320 - 15, 1230, "−4", LIME, 54, b)
        return im
    if sc == 5:
        img = space_bg(t, seed=11) * 0.8; im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        cx, cy, R = 540, 880, 360; k = ease(t / 0.8); n = int(366 * k)
        for i in range(366):
            an = -math.pi / 2 + i / 366 * 2 * math.pi
            on = i < n; last = i == 365 and on
            r0, r1 = R - (34 if last else 22), R + (18 if last else 0)
            col = (LIME + (255,)) if last else ((ICE + (230,)) if on else (255, 255, 255, 40))
            d.line([cx + r0 * math.cos(an), cy + r0 * math.sin(an), cx + r1 * math.cos(an), cy + r1 * math.sin(an)], fill=col, width=7 if last else 3)
        a = ease((t - 0.2) / 0.3)
        d.text((cx, cy - 70), "365", font=mono(150), fill=(200, 200, 215, int(255 * a)), anchor="mm")
        s = ease((t - 0.8) / 0.25)
        if s > 0: d.line([cx - 150, cy - 60, cx - 150 + 300 * s, cy - 80], fill=PINK + (255,), width=14)
        p = ease((t - 1.1) / 0.3)
        if p > 0:
            f = mono(int(200 * (0.8 + 0.2 * back(p))))
            d.text((cx, cy + 110), "366", font=f, fill=LIME + (int(255 * p),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 200))
        return im

# star direction for scene 1 = marker direction at the end of the turn (same as at the start)
_b0 = MG.frame_basis((1, 0, 0)); _x, _y, _ = screen_pt(_b0, POLE_VIEW, math.radians(35), 0.0, 400, 880, 240)
ux0, uy0 = (_x - 400), (_y - 880); _n = math.hypot(ux0, uy0); ux0, uy0 = ux0 / _n, uy0 / _n

# ---------------------------------------------------------------- top band headline (new layout)
def band(im, l1, l2, col, t, sc, instant=False):
    a = 1.0 if instant else ease(t / 0.2)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rectangle([0, 110, W, 400], fill=(6, 4, 16, int(200 * a)))
    im = Image.alpha_composite(im, lay); d = ImageDraw.Draw(im, "RGBA")
    d.line([0, 400, W, 400], fill=col + (int(180 * a),), width=3)
    # progress: 6 segments = scenes ("time bar")
    for i in range(NS):
        x0 = 90 + i * 150
        d.rounded_rectangle([x0, 372, x0 + 130, 384], 6, fill=(col + (int(255 * a),)) if i <= sc else (255, 255, 255, int(50 * a)))
    f1 = mono(44); d.text((W / 2, 170), l1, font=f1 if d.textlength(l1, font=f1) < W - 160 else mono(38), fill=col + (int(255 * a),), anchor="mm")
    a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    sz = 116 if instant else int(116 * (0.9 + 0.1 * back(min(1, max(0, (t - 0.08) / 0.3)))))
    f2 = K.fit(d, l2, sz, W - 170)
    d.text((W / 2, 280), l2, font=f2, fill=WHT + (int(255 * a2),), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a2)))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.3)
    l1, l2, col = TXT[sc]
    im = band(im, l1, l2, col, t, sc, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 860, col=PINK, rot=-8)
    return K.chip(im, CHIP[sc], t, y=1368) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1)); sys.exit()

print(K.render(OUT, "SiderealDay_EN" if LANG == "en" else "SiderealDay_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "future"), seed=297, lang=LANG))
