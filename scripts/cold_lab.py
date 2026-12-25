"""Short «Думаешь, самое холодное место во Вселенной — в космосе? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 25 Dec 2026):
- NASA JPL «The Coolest Experiment in the Universe» (20 Dec 2018, Cold Atom Lab on the ISS): atoms "can reach a fraction of a
  degree above absolute zero: -459ºF (-273ºC)"; "Nothing in nature is known to hit the temperatures achieved in laboratories
  like CAL, which means the orbiting facility is regularly the coldest known spot in the universe."
- NASA JPL «Cold Atom Lab chills atoms to new lows» (2014): ground testbed 200 nK, "almost a million times colder than that of
  the depths of space" -> on screen only «в миллионы раз холоднее космоса» (2.7 K / 200 nK ≈ 13.5 million).
- NASA JPL «Ghostly specter haunts the coldest place in the universe» (2013) + EarthSky: Boomerang Nebula 1 K (−458 °F),
  ~5 000 light-years away, "colder than the faint afterglow of the Big Bang"; cosmic background 2.7 K = −270.45 °C (−455 °F).
- Earth: −89.2 °C (−128.6 °F), Vostok station, Antarctica, 1983 (WMO record); home freezer −18 °C (0 °F).
NEW layout: «lab monitor» headline panel top-left (REC dot + mono kicker + big ice line with violet glow) + a 5-step
COLD LADDER row of snowflake nodes under it that lights up scene by scene; mono digital readout boxes in the content.
Palette: indigo-black, electric violet, ice white, laser green. Scenes: icy planet, freezer vs Antarctica, background
glow map, bipolar nebula, laser atom trap over Earth's limb, log «distance from absolute zero» bars.
usage: python3 cold_lab.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease, back
import moon_globe as MG

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
VIO, ICE, LAS, WHT, IND, WARM = (150, 110, 255), (196, 232, 255), (90, 255, 150), (244, 246, 252), (10, 8, 26), (255, 150, 90)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_MF = {}
def mono(s):
    if s not in _MF: _MF[s] = ImageFont.truetype(MONO, s)
    return _MF[s]

if LANG == "ru":
    LINES = [["Думаешь, самое холодное место во Вселенной — в космосе?", "Миф!"],
             "Морозилка — минус восемнадцать. Антарктида — до минус восьмидесяти девяти.",
             "Открытый космос — минус двести семьдесят. Это эхо Большого взрыва.",
             "Туманность Бумеранг ещё холоднее: минус двести семьдесят два.",
             "Но рекорд у людей: лаборатория на космической станции охлаждает атомы почти до абсолютного нуля.",
             "В природе такого холода нет — его сделали люди.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("САМОЕ ХОЛОДНОЕ МЕСТО —", "В КОСМОСЕ?"), ("НА ЗЕМЛЕ", "ДО −89 °C"), ("ОТКРЫТЫЙ КОСМОС", "−270 °C"),
           ("ТУМАННОСТЬ БУМЕРАНГ", "−272 °C"), ("ЛАБОРАТОРИЯ НА МКС", "≈ −273,15 °C"), ("САМОЕ ХОЛОДНОЕ МЕСТО", "СОЗДАЛИ ЛЮДИ")]
    KICK = "ТЕРМОМЕТР ВСЕЛЕННОЙ"
    CHIP = ["", "рекорд Земли: станция Восток, 1983", "фон Большого взрыва: 2,7 K", "1 K · 5 000 световых лет от нас",
            "в миллионы раз холоднее космоса (NASA JPL)", "а где самое ЖАРКОЕ место во Вселенной? ↓"]
    STAMP_W = "МИФ"; FRZ, ANT = "морозилка", "Антарктида"; ABS0 = "абсолютный ноль −273,15 °C"
    RD = ["", ("−18°C", "−89°C"), "−270°C", "−272°C", None, None]
    BARS = [("морозилка", 255.0, "255 K"), ("Антарктида", 184.0, "184 K"), ("космос", 2.7, "2,7 K"),
            ("Бумеранг", 1.0, "1 K"), ("лаборатория", 2e-7, "0,0000002 K")]
    BTITLE = "сколько градусов до абсолютного нуля"
    LADDER = ["кухня", "Земля", "космос", "туманность", "люди"]
else:
    LINES = [["Think the coldest place in the universe is in space?", "Myth!"],
             "A freezer: zero Fahrenheit. Antarctica: down to minus one hundred twenty-eight.",
             "Deep space: minus four hundred fifty-five, the echo of the Big Bang.",
             "The Boomerang Nebula is even colder: minus four hundred fifty-eight.",
             "Humans beat it: a space station lab chills atoms to almost absolute zero.",
             "Nothing in nature gets this cold. It's man-made.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("THE COLDEST PLACE IS", "IN SPACE?"), ("ON EARTH", "DOWN TO −128 °F"), ("DEEP SPACE", "−455 °F"),
           ("BOOMERANG NEBULA", "−458 °F"), ("LAB ON THE ISS", "≈ −459.67 °F"), ("THE COLDEST PLACE IS", "MAN-MADE")]
    KICK = "COSMIC THERMOMETER"
    CHIP = ["", "Earth's record: Vostok Station, 1983", "Big Bang afterglow: 2.7 K", "1 K · 5,000 light-years away",
            "millions of times colder than space (NASA JPL)", "so where is the HOTTEST place in the universe? ↓"]
    STAMP_W = "MYTH"; FRZ, ANT = "freezer", "Antarctica"; ABS0 = "absolute zero −459.67 °F"
    RD = ["", ("0°F", "−128°F"), "−455°F", "−458°F", None, None]
    BARS = [("freezer", 255.0, "255 K"), ("Antarctica", 184.0, "184 K"), ("space", 2.7, "2.7 K"),
            ("Boomerang", 1.0, "1 K"), ("lab", 2e-7, "0.0000002 K")]
    BTITLE = "degrees above absolute zero"
    LADDER = ["kitchen", "Earth", "space", "nebula", "humans"]
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT
LAD_OF = [0, 1, 2, 3, 4, 4]
CX = 500

def label(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(0, 0, 0, int(200 * a)))
def grad(top, bot):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    return np.repeat((np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy), W, axis=1)
def to_im(img, bloom=0.4, grain=2.0): return Image.fromarray(MG.post(img, bloom=bloom, grain=grain)).convert("RGBA")
_SP = {}
def space(t, seed):
    if seed not in _SP: _SP[seed] = grad((0.004, 0.002, 0.016), (0.02, 0.012, 0.05))
    return _SP[seed] + MG.stars(W, H, seed=seed, t=t, n=900) * 0.55

def readout(d, x, y, txt, col, a=1.0, size=88, wbox=None):
    """mono digital readout box centred at (x, y)."""
    if a < 0.02: return
    f = mono(size); w = wbox or d.textlength(txt, font=f) + 70
    A = int(255 * a)
    d.rounded_rectangle([x - w / 2, y - size * 0.75, x + w / 2, y + size * 0.75], 18, fill=(6, 6, 18, int(225 * a)), outline=col + (int(200 * a),), width=4)
    d.text((x, y + 2), txt, font=f, fill=col + (A,), anchor="mm")

def flake(d, x, y, r, col, w=5):
    for k in range(6):
        q = math.radians(90 + k * 60); ex, ey = x + r * math.cos(q), y - r * math.sin(q)
        d.line([x, y, ex, ey], fill=col, width=w)
        for s in (0.55,):
            bx, by = x + r * s * math.cos(q), y - r * s * math.sin(q)
            for dq in (-0.7, 0.7):
                d.line([bx, by, bx + r * 0.3 * math.cos(q + dq), by - r * 0.3 * math.sin(q + dq)], fill=col, width=max(2, w - 2))

def frost(d, t, seed, n=60, a=150, area=(60, 420, 980, 1440)):
    rng = np.random.default_rng(seed)
    xs, ys, sp, sz = rng.uniform(area[0], area[2], n), rng.uniform(area[1], area[3], n), rng.uniform(20, 70, n), rng.uniform(2, 7, n)
    for x, y, s, z in zip(xs, ys, sp, sz):
        yy = area[1] + (y - area[1] + s * t) % (area[3] - area[1]); xx = x + 14 * math.sin(t * 1.3 + y)
        d.ellipse([xx - z, yy - z, xx + z, yy + z], fill=ICE + (a,))

# ---------------------------------------------------------------- precomputed textures
def noise_tex(w, h, seed, scales=((8, 1.0), (24, 0.5), (64, 0.25))):
    rng = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32)
    for s, amp in scales:
        n = rng.normal(0, 1, (h // s + 2, w // s + 2)).astype(np.float32)
        n = np.array(Image.fromarray(n).resize((w + 2 * s, h + 2 * s), Image.BICUBIC))[s:s + h, s:s + w]
        acc += amp * n
    return (acc - acc.mean()) / (acc.std() + 1e-6)
_CMB = None
def cmb_img():
    """procedural mottled background-glow map in an ellipse (generic, not a real survey map)."""
    global _CMB
    if _CMB is None:
        w, h = 860, 430
        n1, n2 = noise_tex(w, h, 5), noise_tex(w, h, 9, ((6, 1.0), (16, 0.6)))
        v = np.clip(0.5 + 0.22 * (n1 * 0.7 + n2 * 0.5), 0, 1)[..., None]
        c0, c1, c2 = np.array([30, 60, 200]), np.array([250, 240, 200]), np.array([230, 90, 40])
        rgb = np.where(v < 0.5, c0 + (c1 - c0) * (v / 0.5), c1 + (c2 - c1) * ((v - 0.5) / 0.5))
        im = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).convert("RGBA")
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).ellipse([0, 0, w - 1, h - 1], fill=255)
        im.putalpha(m.filter(ImageFilter.GaussianBlur(2))); _CMB = im
    return _CMB
_NEB = None
def nebula_arr():
    """bipolar (hourglass) nebula as a float RGB layer."""
    global _NEB
    if _NEB is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = CX, 900
        dx, dy = (xx - cx) / 260.0, (yy - cy) / 260.0
        ang = np.arctan2(dy, dx); r = np.hypot(dx, dy)
        lobe = np.exp(-((np.abs(np.cos(ang)) - 0.95) ** 2) / 0.02) * np.exp(-((r - 0.9) ** 2) / 0.35)
        n = noise_tex(W, H, 21, ((10, 1.0), (30, 0.6), (90, 0.4)))
        dens = np.clip(lobe * (0.75 + 0.35 * n), 0, None)
        core = np.exp(-(r ** 2) / 0.004)
        rgb = dens[..., None] * np.array([0.35, 0.30, 0.75], np.float32) + (dens ** 2)[..., None] * np.array([0.5, 0.55, 0.8], np.float32) * 0.6
        rgb += core[..., None] * np.array([1.4, 1.3, 1.1], np.float32)
        _NEB = (rgb * 0.9).astype(np.float32)
    return _NEB

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    if sc == 0:
        img = space(t, 11)
        R = 300; th = 0.4 + t * 0.35
        MG.sphere(img, CX + 20, 980, R, MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), th), MG.view_basis(0.25), (-0.5, 0.45, 0.75), "moon")
        y0, y1, x0, x1 = 980 - R - 4, 980 + R + 4, CX + 20 - R - 4, CX + 20 + R + 4
        reg = img[y0:y1, x0:x1]; lum = reg.mean(axis=2, keepdims=True)
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]; m_ = (np.hypot(xx_ - (CX + 20), yy_ - 980) <= R + 1)[..., None]
        img[y0:y1, x0:x1] = np.where(m_, lum * np.array([0.75, 1.0, 1.35], np.float32) + reg * 0.15, reg)   # icy tint (disc only)
        im = to_im(img, 0.45); d = ImageDraw.Draw(im, "RGBA")
        frost(d, t, 3, 70, 140)
        label(d, CX + 20, 980, "?", ICE, 220, 0.25 + 0.15 * math.sin(t * 5), w="ExtraBold")
        return im
    if sc == 1:
        img = grad((0.05, 0.07, 0.16), (0.30, 0.42, 0.60)); im = to_im(img, 0.2); d = ImageDraw.Draw(im, "RGBA")
        k1, k2 = ease((t - 0.05) / 0.7), ease((t - 1.6) / 0.7)
        # freezer (left)
        fx, fy = 290, 905
        d.rounded_rectangle([fx - 190, fy - 300, fx + 190, fy + 320], 30, fill=(236, 240, 246, 255), outline=(170, 180, 196, 255), width=6)
        d.rounded_rectangle([fx - 160, fy - 270, fx + 160, fy + 290], 18, fill=(150, 205, 240, 255))
        for j in range(3): d.rectangle([fx - 160, fy - 120 + j * 150, fx + 160, fy - 110 + j * 150], fill=(230, 245, 255, 255))
        for j in range(5): flake(d, fx - 110 + j * 55, fy - 210 + (j % 2) * 40, 18, (255, 255, 255, 230), 3)
        door = ease(t / 0.5)
        d.polygon([(fx - 190, fy - 300), (fx - 190 - 150 * door, fy - 260), (fx - 190 - 150 * door, fy + 280), (fx - 190, fy + 320)], fill=(210, 216, 226, 255))
        readout(d, fx, fy + 400, RD[1][0], ICE, k1, 66, 300)
        label(d, fx, fy - 345, FRZ, WHT, 42, k1)
        # Antarctica (right)
        ax, ay = 760, 905
        d.polygon([(560, ay + 320), (650, ay - 40), (720, ay + 60), (800, ay - 170), (900, ay + 40), (960, ay + 320)], fill=(225, 238, 250, 255))
        d.polygon([(650, ay - 40), (690, ay + 20), (720, ay + 60), (700, ay + 320), (600, ay + 320)], fill=(170, 196, 225, 255))
        d.polygon([(800, ay - 170), (840, ay + 320), (960, ay + 320), (900, ay + 40)], fill=(185, 206, 232, 255))
        d.rectangle([555, ay + 300, 965, ay + 330], fill=(240, 248, 255, 255))
        frost(d, t, 7, 50, 220 if k2 > 0 else 120, (560, 600, 965, 1220))
        readout(d, ax, ay + 400, RD[1][1], VIO if k2 > 0.5 else ICE, max(0.25, k2), 66, 330)
        label(d, ax, ay - 345, ANT, WHT, 42, max(0.3, k2))
        return im
    if sc == 2:
        img = space(t, 17); im = to_im(img, 0.3); d = ImageDraw.Draw(im, "RGBA")
        c = cmb_img(); k = 0.4 + 0.6 * ease(t / 0.5); s = 0.9 + 0.06 * t / max(1.0, L)
        cw, ch = int(c.width * s), int(c.height * s)
        cc = c.resize((cw, ch), Image.BICUBIC)
        if k < 1: r_, g_, b_, a_ = cc.split(); cc.putalpha(a_.point(lambda p: int(p * k)))
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([CX - cw / 2 - 30, 900 - ch / 2 - 30, CX + cw / 2 + 30, 900 + ch / 2 + 30], fill=(255, 200, 140, int(70 * k)))
        im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(30)))
        im.alpha_composite(cc, (int(CX - cw / 2), int(900 - ch / 2))); d = ImageDraw.Draw(im, "RGBA")
        readout(d, CX, 1230, RD[2], ICE, ease((t - 0.3) / 0.5), 92, 440)
        return im
    if sc == 3:
        img = space(t, 23) + nebula_arr() * (0.85 + 0.15 * math.sin(t * 1.5)) * (0.4 + 0.6 * ease(t / 0.5))
        im = to_im(img, 0.6); d = ImageDraw.Draw(im, "RGBA")
        readout(d, CX, 1250, RD[3], VIO, ease((t - 0.3) / 0.5), 92, 440)
        k = ease((t - 0.8) / 0.5)
        if k > 0: label(d, CX + 250, 620, "1 K", ICE, 70, k, w="ExtraBold")
        return im
    if sc == 4:
        img = space(t, 29)
        MG.sphere(img, CX, 2350, 1250, MG.spin(MG.frame_basis((0.0, 0.0, 1.0)), 0.8 + t * 0.03), MG.view_basis(0.3), (0.2, 0.7, 0.6), "earth")
        im = to_im(img, 0.4); d = ImageDraw.Draw(im, "RGBA")
        bx, by, bw, bh = CX, 860, 360, 300                                                             # vacuum chamber
        d.rounded_rectangle([bx - bw - 20, by - bh - 20, bx + bw + 20, by + bh + 20], 40, fill=(70, 76, 92, 255), outline=(150, 160, 180, 255), width=6)
        d.rounded_rectangle([bx - bw, by - bh, bx + bw, by + bh], 30, fill=(8, 10, 24, 255))
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)): d.ellipse([bx + sx * (bw - 10) - 10, by + sy * (bh - 10) - 10, bx + sx * (bw - 10) + 10, by + sy * (bh - 10) + 10], fill=(150, 160, 180, 255))
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        pul = 0.75 + 0.25 * math.sin(t * 9)
        for ang in (0, 60, 120):
            q = math.radians(ang); dx, dy = (bw - 20) * math.cos(q), (bh - 20) * math.sin(q) if ang else 0
            ld.line([bx - dx, by - dy, bx + dx, by + dy], fill=LAS + (int(200 * pul),), width=10)
        im = Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(8))); im = Image.alpha_composite(im, lay)
        cool = ease((t - 0.3) / 1.6)
        r = 90 - 60 * cool
        g = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        col = tuple(int(WARM[i] * (1 - cool) + ICE[i] * cool) for i in range(3))
        gd.ellipse([bx - r * 1.8, by - r * 1.8, bx + r * 1.8, by + r * 1.8], fill=col + (110,))
        im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(26))); d = ImageDraw.Draw(im, "RGBA")
        rng = np.random.default_rng(4)
        for i in range(70):                                                                           # atoms slowing down
            a0, rr = rng.uniform(0, 6.28), rng.uniform(0, 1) ** 0.5 * r
            jig = (1 - cool) * 18 + 2
            x = bx + rr * math.cos(a0) + jig * math.sin(t * 23 + i); y = by + rr * math.sin(a0) + jig * math.cos(t * 19 + i * 1.7)
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=WHT + (235,))
        # readout: counts down to almost absolute zero, finishes in 0.8 s
        kk = ease((t - 0.1) / 0.8)
        if LANG == "ru":
            v = -270.0 - 3.1499999 * kk; txt = f"{v:.7f}".replace(".", ",") + "°C"
        else:
            v = -455.0 - 4.6699996 * kk; txt = f"{v:.7f}°F"
        readout(d, CX, 1270, txt, LAS, 1.0, 64, 840)
        return im
    if sc == 5:
        img = grad((0.03, 0.02, 0.09), (0.07, 0.04, 0.16)); im = to_im(img, 0.25); d = ImageDraw.Draw(im, "RGBA")
        x0, x1, y0 = 120, 900, 560
        d.text((x0, y0 - 40), BTITLE, font=K.fnt(36, "Bold"), fill=ICE + (220,), anchor="lm")
        lo, hi = math.log10(1e-7), math.log10(300.0)
        for i, (nm, kv, tx) in enumerate(BARS):
            y = y0 + 40 + i * 150; k = ease((t - 0.15 - i * 0.18) / 0.6)
            frac = (math.log10(kv) - lo) / (hi - lo); wv = max(14, (x1 - x0) * frac * k)
            last = i == len(BARS) - 1
            col = LAS if last else (WARM if i < 2 else VIO)
            d.text((x0, y), nm, font=K.fnt(40, "ExtraBold"), fill=WHT + (int(255 * max(k, 0.2)),), anchor="lm")
            d.rounded_rectangle([x0, y + 34, x0 + wv, y + 84], 16, fill=col + (235,))
            if last:
                gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse([x0 - 40, y + 10, x0 + 70, y + 110], fill=LAS + (int(150 * (0.6 + 0.4 * math.sin(t * 6)) * k),))
                im = Image.alpha_composite(im, gl.filter(ImageFilter.GaussianBlur(16))); d = ImageDraw.Draw(im, "RGBA")
            if k > 0.5:
                d.text((x0 + wv + 20 if not last else x0 + 60, y + 59), tx, font=mono(40), fill=(col if last else WHT) + (int(255 * ease((k - 0.5) / 0.5)),), anchor="lm")
        d.line([x0, y0 + 20, x0, y0 + 730], fill=ICE + (160,), width=4)
        d.text((x0, y0 + 765), "← " + ABS0, font=K.fnt(32, "Bold"), fill=ICE + (200,), anchor="lm")
        return im

# ---------------------------------------------------------------- layout: lab monitor headline + cold ladder
def monitor(im, l1, l2, t, sc, instant=False):
    x0, x1, y0, y1 = 70, 960, 100, 360
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([x0, y0, x1, y1], 28, fill=(6, 4, 20, 205))
    sd.rounded_rectangle([x0, y0, x1, y1], 28, outline=VIO + (230,), width=4)
    im = Image.alpha_composite(im, sh)
    d = ImageDraw.Draw(im, "RGBA")
    k = 1.0 if instant else ease((t - 0.02) / 0.22)
    if int(t * 2.2) % 2 == 0 or instant: d.ellipse([x0 + 34, y0 + 36, x0 + 56, y0 + 58], fill=(255, 60, 70, 255))
    d.text((x0 + 76, y0 + 47), KICK + f"  ·  {sc + 1}/{NS}", font=mono(32), fill=VIO + (255,), anchor="lm")
    f1 = K.fit(d, l1, 46, x1 - x0 - 80, "Bold"); f2 = K.fit(d, l2, 108, x1 - x0 - 80)
    d.text((x0 + 40, y0 + 112), l1, font=f1, fill=WHT + (255,), anchor="lm")
    yy = y0 + 200 + (1 - k) * 14
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
    gd.text((x0 + 40, yy), l2, font=f2, fill=VIO + (int(230 * k),), anchor="lm")
    im = Image.alpha_composite(im, gl.filter(ImageFilter.GaussianBlur(10))); d = ImageDraw.Draw(im, "RGBA")
    d.text((x0 + 40, yy), l2, font=f2, fill=ICE + (int(255 * k),), anchor="lm")
    # cold ladder
    ly = 430; xs = [130 + i * 190 for i in range(5)]
    cur = LAD_OF[sc]
    d.line([xs[0], ly, xs[-1], ly], fill=(255, 255, 255, 70), width=4)
    d.line([xs[0], ly, xs[cur], ly], fill=ICE + (220,), width=6)
    for i, x in enumerate(xs):
        on = i <= cur; me = i == cur
        r = 26 if me else 18
        d.ellipse([x - r, ly - r, x + r, ly + r], fill=(LAS if (me and cur == 4) else (ICE if on else (60, 56, 90))) + (255,))
        flake(d, x, ly, r * 0.62, (20, 16, 40, 255), 3)
        d.text((x, ly + 46), LADDER[i], font=K.fnt(26, "Bold"), fill=(WHT if on else (150, 146, 180)) + (255 if me else 170,), anchor="mm",
               stroke_width=3, stroke_fill=(0, 0, 0, 160))
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.30)
    im = monitor(im, *TXT[sc], t, sc, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, CX + 20, 1000, col=(255, 70, 90), rot=-9)
    return K.chip(im, CHIP[sc], t, y=1385) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in range(NS):
        for kk in (0.0, 0.5, 0.97):
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "ColdLab_EN" if LANG == "en" else "ColdLab_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "piano"), seed=403, lang=LANG))
