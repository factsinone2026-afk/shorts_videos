"""Short «Думаешь, солнечный свет летит к нам всего 8 минут? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 28 Dec 2026):
- ScienceAlert (M. Starr, 21 Jul 2026), citing Mitalas & Sills 1992 (ApJ, doi 10.1086/172103): light takes "just over 8
  minutes" for the 150 million km Sun->Earth; a photon in a straight line would need "about 2.3 seconds" from core to
  surface; instead a "random walk" — "absorbed and re-emitted, or scattered off in a new, random direction" in the dense
  plasma; the trip out "can take around 170,000 years".
- National Geographic «The sun, explained»: "It can take 170,000 years for a photon to complete its journey out of the sun";
  "Solar photons reach Earth about eight minutes after they're freed".
- NASA SVS «Journey of Light» (ID 11537): "takes some 40,000 years to travel through the sun's layers" -> estimates differ,
  so the voice says «десятки тысяч лет, по одной из оценок — 170 000», the chip names the range.
- Woolly mammoths lived until ~4 000 years ago (and long before 170 000 years ago) -> «когда бродили мамонты» holds for
  either estimate.
NEW layout: «photon boarding pass» — cream ticket at the top (mono header ФОТОН · ПОСАДОЧНЫЙ ТАЛОН, kicker + big line,
perforation, route ЯДРО ☉ → ⊕ ЗЕМЛЯ with a moving photon dot and a «В ПУТИ» field that changes per scene).
Palette: plum-black space, solar orange, photon cyan, ticket cream. Scenes: giant granulated Sun firing photon streaks at a
tiny Earth; Sun->Earth leg with 8:20 timer; cut-open Sun (core / radiative / convective) with a straight 2-second arrow;
magnifier with a random-walk zigzag through dense plasma; long meandering path + 170 000 counter; dusk tundra with
generic mammoth silhouettes under a low Sun.
usage: python3 sunlight_age.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease
import moon_globe as MG
import planet_sprites as PS

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
ORANGE, CYAN, CREAM, INK, PLUM, CORAL = (255, 150, 40), (90, 230, 255), (250, 243, 228), (34, 22, 40), (40, 16, 48), (255, 96, 110)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_MF = {}
def mono(s):
    if s not in _MF: _MF[s] = ImageFont.truetype(MONO, s)
    return _MF[s]

if LANG == "ru":
    LINES = [["Думаешь, солнечный свет летит к нам всего восемь минут?", "Миф!"],
             "Восемь минут — только последний отрезок: от Солнца до Земли.",
             "А путь начинается в ядре. По прямой оттуда — пара секунд.",
             "Но внутри так тесно, что свет то и дело поглощается и летит наугад.",
             "Поэтому наружу энергия выбирается десятки тысяч лет — до ста семидесяти тысяч!",
             "Она вышла в путь ещё при мамонтах. А сколько лет свету звёзд?",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("СОЛНЕЧНЫЙ СВЕТ ЛЕТИТ", "ВСЕГО 8 МИНУТ?"), ("8 МИНУТ —", "ЛИШЬ ФИНИШ"), ("СТАРТ — В ЯДРЕ", "ПО ПРЯМОЙ ≈ 2 С"),
           ("НО ВНУТРИ ТЕСНО", "ЗИГЗАГ НАУГАД"), ("ПУТЬ НАРУЖУ", "ДО 170 000 ЛЕТ"), ("ОТПРАВИЛСЯ В ПУТЬ", "ПРИ МАМОНТАХ")]
    CHIP = ["", "150 млн км со скоростью света", "до поверхности ≈ 700 000 км", "поглотился → излучился → куда угодно",
            "оценки: от 40 000 (NASA) до 170 000 лет", "сколько лет свету звёзд? ↓"]
    STAMP_W = "МИФ"; HDR = "ФОТОН · ПОСАДОЧНЫЙ ТАЛОН"; FROM, TO = "ЯДРО", "ЗЕМЛЯ"; ONWAY = "В ПУТИ"
    FIELD = ["8 МИН?", "8 МИН", "2 С?", "???", "170 000 ЛЕТ", "170 000 ЛЕТ"]
    LAY = ["ядро", "зона излучения", "конвекция"]; DIST = "150 млн км"; YRS = "ЛЕТ"; SEC = "с"
else:
    LINES = [["Think sunlight takes just eight minutes to reach us?", "Myth!"],
             "Eight minutes is only the last leg, from the Sun to Earth.",
             "It starts in the core. Straight out would take two seconds.",
             "But inside it's so crowded, light keeps getting absorbed and shot off at random.",
             "So the energy needs tens of thousands of years to escape. Up to a hundred and seventy thousand!",
             "It set off when mammoths roamed the Earth. So how old is starlight?",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("DOES SUNLIGHT TAKE", "JUST 8 MINUTES?"), ("8 MINUTES IS", "ONLY THE FINISH"), ("IT STARTS IN THE CORE", "STRAIGHT: ≈ 2 SEC"),
           ("BUT IT'S CROWDED", "RANDOM ZIGZAG"), ("THE WAY OUT", "UP TO 170,000 YRS"), ("IT SET OFF", "WITH THE MAMMOTHS")]
    CHIP = ["", "93 million miles at light speed", "core to surface ≈ 430,000 miles", "absorbed → re-emitted → anywhere",
            "estimates: 40,000 (NASA) to 170,000 years", "how old is starlight? ↓"]
    STAMP_W = "MYTH"; HDR = "PHOTON · BOARDING PASS"; FROM, TO = "CORE", "EARTH"; ONWAY = "TRAVEL TIME"
    FIELD = ["8 MIN?", "8 MIN", "2 SEC?", "???", "170,000 YRS", "170,000 YRS"]
    LAY = ["core", "radiative zone", "convection"]; DIST = "93 million mi"; YRS = "YEARS"; SEC = "s"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

def lab(d, x, y, txt, col, size=40, a=1.0, anchor="mm", w="Bold"):
    if a < 0.02: return
    d.text((x, y), txt, font=K.fnt(size, w), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(14, 6, 18, int(210 * a)))
def nfmt(n): return f"{n:,}".replace(",", " " if LANG == "ru" else ",")

# ---------------------------------------------------------------- space + Sun
YY = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
_SP = {}
def space(t, seed=7):
    if seed not in _SP:
        _SP[seed] = MG.stars(W, H, seed=seed, t=0, n=850) * 0.6 + np.array([0.03, 0.01, 0.05]) * (1 - YY) + np.array([0.06, 0.015, 0.04]) * YY ** 2
    return _SP[seed].copy()
_rng = np.random.default_rng(9)
def _noise(n, s):
    g = _rng.random((n, n)).astype(np.float32); return cv2.resize(g, (s, s), interpolation=cv2.INTER_CUBIC)
GRAN = _noise(70, 1024) * 0.55 + _noise(170, 1024) * 0.3 + _noise(20, 1024) * 0.15
GRAN = (GRAN - GRAN.min()) / (GRAN.max() - GRAN.min())
_GRID = {}
def sun(img, cx, cy, R, t, corona=1.0):
    S = int(R * 4.2); x0, y0 = int(cx - S / 2), int(cy - S / 2)
    if S not in _GRID:
        ys, xs = np.mgrid[0:S, 0:S].astype(np.float32); u, v = (xs - S / 2) / R, (ys - S / 2) / R
        r = np.sqrt(u * u + v * v); _GRID[S] = (u, v, r, np.sqrt(np.clip(1 - r * r, 0, 1)), np.arctan2(v, u))
    u, v, r, mu, ang = _GRID[S]
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
    u, v, r, mu, ang = u[sl], v[sl], r[sl], mu[sl], ang[sl]
    gx = ((u * 0.45 + 0.5 + t * 0.012) * 1023) % 1023; gy = ((v * 0.45 + 0.5 - t * 0.004) * 1023) % 1023
    g = cv2.remap(GRAN, gx.astype(np.float32), gy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    ld = 0.38 + 0.62 * mu ** 0.55
    disc = np.array([1.05, 0.55, 0.16]) * (ld * (0.84 + 0.25 * g))[..., None] + np.array([0.6, 0.12, 0.0]) * ((1 - mu) ** 3)[..., None]
    a = np.clip((1 - r) * R / 1.5, 0, 1)[..., None]
    halo = (np.exp(-np.clip(r - 1, 0, None) / 0.16) * 0.6 + np.exp(-np.clip(r - 1, 0, None) / 0.5) * 0.25) * (r >= 0.98)
    halo = halo * np.clip((2.05 - r) / 0.5, 0, 1) ** 2 * (0.78 + 0.22 * np.cos(ang * 6 + t * 0.5) ** 2)
    reg = img[Y0:Y1, X0:X1]
    reg[:] = reg * (1 - a) + disc * a + halo[..., None] * np.array([1.0, 0.55, 0.2]) * corona

def put(img, spr, cx, cy):
    s, (c, _) = spr; a = np.asarray(s).astype(np.float32) / 255; S = a.shape[0]
    x0, y0 = int(cx - c), int(cy - c); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    p = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - p[..., 3:]) + p[..., :3] * p[..., 3:]
_SPR = {}
def earth(R, light=(-0.9, 0.15, 0.4)):
    k = (int(R), light)
    if k not in _SPR: _SPR[k] = PS.sprite("earth", R, light=light)
    return _SPR[k]
def to_im(img, bloom=0.5): return Image.fromarray(MG.post(img, bloom=bloom, grain=2.0)).convert("RGBA")

def streaks(d, t, x0, y0, x1, y1, n=9, seed=1, col=CYAN, w=5):
    r = np.random.default_rng(seed)
    for i in range(n):
        off = r.uniform(-1, 1); sp = r.uniform(0.45, 0.8); ph = r.random()
        k = (t * sp + ph) % 1.0
        px, py = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k + off * 160 * (1 - k)
        tx, ty = px - (x1 - x0) * 0.08, py - (y1 - y0) * 0.08 - off * 160 * (-0.08)
        a = int(255 * min(1, k * 6) * min(1, (1 - k) * 6))
        d.line([tx, ty, px, py], fill=col + (a // 3,), width=w + 6); d.line([tx, ty, px, py], fill=(240, 252, 255, a), width=w)

# ---------------------------------------------------------------- cutaway Sun (2.5D)
CX, CY, CR = 540, 1010, 400
_CUT = None
def cutaway():
    global _CUT
    if _CUT is None:
        S = int(CR * 2.6); ys, xs = np.mgrid[0:S, 0:S].astype(np.float32); u, v = (xs - S / 2) / CR, (ys - S / 2) / CR
        r = np.sqrt(u * u + v * v)
        core = np.exp(-(r / 0.22) ** 2)[..., None] * np.array([2.2, 2.0, 1.4])
        rad = (np.clip(1 - r, 0, 1) ** 0.7)[..., None] * np.array([1.25, 0.62, 0.18]) * (0.92 + 0.08 * cv2.resize(GRAN, (S, S))[..., None])
        conv_mask = ((r > 0.72) & (r < 1.0)).astype(np.float32)
        cells = cv2.resize(_rng.random((40, 40)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC)
        conv = conv_mask[..., None] * np.array([1.1, 0.45, 0.1]) * (0.65 + 0.5 * cells[..., None])
        img = np.where((r < 0.72)[..., None], rad, 0) + conv + core * (r < 0.72)[..., None]
        edge = np.clip((1 - r) * CR / 1.5, 0, 1)[..., None]
        halo = (np.exp(-np.clip(r - 1, 0, None) / 0.12) * 0.5 * (r >= 1))[..., None] * np.array([1.0, 0.5, 0.15])
        _CUT = (img * edge + halo, S)
    return _CUT
def put_cut(img, t, scale=1.0):
    c, S = cutaway()
    if scale != 1.0:
        S2 = int(S * scale); c = cv2.resize(c.astype(np.float32), (S2, S2)); S = S2
    x0, y0 = CX - S // 2, CY - S // 2
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + S), min(H, y0 + S)
    img[Y0:Y1, X0:X1] += c[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * (0.96 + 0.04 * math.sin(t * 3))

def walk(seed, n, step, r0=0.0, rmax=1.0, drift=0.0):
    r = np.random.default_rng(seed); p = np.array([0.0, 0.0]); pts = [p.copy()]
    for _ in range(n):
        a = r.uniform(0, 2 * math.pi); q = p + step * np.array([math.cos(a), math.sin(a)]) + drift * p / (np.linalg.norm(p) + 1e-3) * step
        if np.linalg.norm(q) > rmax: q = p * 0.98
        p = q; pts.append(p.copy())
    return np.array(pts)
WALK3 = walk(4, 70, 0.11, rmax=0.82)
WALK4 = walk(11, 900, 0.035, rmax=1.0, drift=0.08)

# ---------------------------------------------------------------- tundra with mammoths
_YL = np.linspace(0, 1, H, dtype=np.float32)[:, None]
def tundra(t):
    top, mid, bot = np.array([0.16, 0.10, 0.28]), np.array([0.95, 0.45, 0.42]), np.array([1.0, 0.75, 0.45])
    k = np.clip(_YL / 0.72, 0, 1)[..., None]
    sky = np.where(k < 0.6, top * (1 - k / 0.6) + mid * (k / 0.6), mid * (1 - (k - 0.6) / 0.4) + bot * ((k - 0.6) / 0.4))
    img = np.repeat(sky, W, axis=1).astype(np.float32)
    sun(img, 640, 1060, 110, t, corona=0.9)
    im = to_im(img, 0.6); d = ImageDraw.Draw(im, "RGBA")
    xs = np.arange(-20, W + 40, 10).astype(np.float32)
    for base, amp, wl, col, sp in ((1150, 40, 220, (120, 90, 140), 4), (1250, 55, 300, (190, 170, 205), 9), (1400, 60, 380, (232, 222, 238), 16)):
        ys = base - amp * np.abs(np.sin((xs + t * sp) / wl + base))
        d.polygon([(-20, H)] + list(zip(xs.tolist(), ys.tolist())) + [(W + 40, H)], fill=col + (255,))
    for i, (x, sz) in enumerate(((170, 1.0), (560, 0.8), (840, 0.6))):
        mammoth(d, x + t * 26 * sz, 1330 - (1 - sz) * 120, sz, t * 4.5 + i * 1.7)
    for j in range(60):   # falling snow
        r = np.random.default_rng(j); x = (r.uniform(0, W) + t * 20) % W; y = (r.uniform(0, H) + t * r.uniform(40, 90)) % 1500
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255, 170))
    return im
def mammoth(d, x, y, s, ph):
    c = (46, 26, 34, 255)
    def P(px, py): return (x + px * s, y + py * s)
    for lx, sg in ((-70, 1), (-40, -1), (40, 1), (70, -1)):
        sw = 14 * sg * math.sin(ph)
        d.line([P(lx, -40), P(lx + sw, 40)], fill=c, width=int(30 * s))
    d.ellipse([*P(-110, -170), *P(110, -10)], fill=c)                          # body
    d.ellipse([*P(-115, -175), *P(-20, -90)], fill=c)                          # hump/back
    d.ellipse([*P(60, -190), *P(160, -80)], fill=c)                            # head dome
    d.line([P(150, -110), P(185, -40), P(175, 10), P(160, 30)], fill=c, width=int(22 * s), joint="curve")   # trunk
    d.arc([*P(110, -110), *P(230, 10)], 180, 300, fill=(240, 232, 214, 255), width=int(12 * s))           # tusk
    for k in range(9):                                                         # shaggy fringe
        fx = -100 + k * 22; d.line([P(fx, -20), P(fx + 4, 8)], fill=c, width=int(10 * s))

# ---------------------------------------------------------------- scene art
def art(sc, t, L):
    if sc == 0:
        img = space(t); sun(img, 260, 1240, 560, t, 1.2); put(img, earth(46), 900, 760)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        streaks(d, t * 1.4, 520, 1050, 890, 770, n=8, seed=2)
        return im
    if sc == 1:
        img = space(t, 8); sun(img, -120, 900, 360, t, 1.1); put(img, earth(52), 880, 900)
        im = to_im(img); d = ImageDraw.Draw(im, "RGBA")
        for x in range(260, 820, 34): d.line([x, 900, x + 16, 900], fill=(255, 255, 255, 90), width=4)
        k = ease((t - 0.1) / 0.9); px = 250 + 570 * k
        for j in range(12): d.ellipse([px - 40 * j / 12 * 6 - 6, 894, px - 40 * j / 12 * 6 + 6, 906], fill=CYAN + (int(200 * (1 - j / 12)),))
        d.ellipse([px - 14, 886, px + 14, 914], fill=(240, 252, 255, 255))
        lab(d, 540, 840, DIST, CREAM, 40, ease((t - 0.3) / 0.3))
        sec = int(500 * k); txt = f"{sec // 60}:{sec % 60:02d}"
        a = ease(t / 0.25); f = mono(130); w = d.textlength("8:20", font=f)
        d.rounded_rectangle([540 - w / 2 - 50, 1040, 540 + w / 2 + 50, 1220], 30, fill=(20, 8, 26, int(220 * a)), outline=CYAN + (int(200 * a),), width=5)
        d.text((540, 1130), txt, font=f, fill=(240, 252, 255, int(255 * a)), anchor="mm")
        return im
    if sc == 2:
        img = space(t, 9); put_cut(img, t, 0.9 + 0.1 * ease(t / 1.2))
        im = to_im(img, 0.45); d = ImageDraw.Draw(im, "RGBA")
        sc_ = 0.9 + 0.1 * ease(t / 1.2); R = CR * sc_
        for i, (rr, txt) in enumerate(((0.0, LAY[0]), (0.45, LAY[1]), (0.86, LAY[2]))):
            a = ease((t - 0.2 - 0.25 * i) / 0.3)
            if a <= 0: continue
            yy = CY + (110 + i * 0) if i == 0 else CY - rr * R
            px, py = (CX, CY) if i == 0 else (CX - rr * R * 0.7, CY - rr * R * 0.7)
            ly = py + (150 if i == 0 else -40)
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=CREAM + (int(255 * a),))
            lab(d, px, ly, txt, CREAM, 38, a)
        k = ease((t - 0.9) / 0.6)
        if k > 0:
            AN = 0.6; ex = CX + R * 0.98 * k * math.cos(AN); ey = CY + R * 0.98 * k * math.sin(AN)
            d.line([CX, CY, ex, ey], fill=CYAN + (110,), width=20); d.line([CX, CY, ex, ey], fill=(240, 252, 255, 255), width=8)
            if k > 0.95:
                d.polygon([(ex + 30 * math.cos(AN), ey + 30 * math.sin(AN)), (ex + 16 * math.cos(AN + 1.9), ey + 16 * math.sin(AN + 1.9)),
                           (ex + 16 * math.cos(AN - 1.9), ey + 16 * math.sin(AN - 1.9))], fill=(240, 252, 255, 255))
                lab(d, ex - 70, ey + 75, f"≈ 2 {SEC}", CYAN, 60, ease((t - 1.5) / 0.3), w="ExtraBold")
        return im
    if sc == 3:
        img = space(t, 10); put_cut(img, t, 1.0)
        im = to_im(img, 0.4)
        mr, mx, my = 360, 540, 1000
        mag = Image.new("RGBA", im.size, (0, 0, 0, 0)); md = ImageDraw.Draw(mag)
        md.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(70, 22, 14, 245))
        r = np.random.default_rng(3)
        for j in range(260):          # jittering charged particles
            a_ = r.uniform(0, 2 * math.pi); rr = mr * math.sqrt(r.random()) * 0.96
            px = mx + rr * math.cos(a_) + 5 * math.sin(t * 9 + j); py = my + rr * math.sin(a_) + 5 * math.cos(t * 8 + j * 1.3)
            cc = (255, 170, 80) if j % 2 else (255, 120, 60); md.ellipse([px - 6, py - 6, px + 6, py + 6], fill=cc + (200,))
        k = ease((t - 0.15) / (L * 0.8)); n = max(2, int(len(WALK3) * k))
        pts = [(mx + p[0] * mr, my + p[1] * mr) for p in WALK3[:n]]
        md.line(pts, fill=CYAN + (120,), width=14, joint="curve"); md.line(pts, fill=(235, 252, 255, 255), width=6, joint="curve")
        for p in pts[-6:-1]: md.ellipse([p[0] - 12, p[1] - 12, p[0] + 12, p[1] + 12], outline=(255, 255, 255, 180), width=3)
        hx, hy = pts[-1]; md.ellipse([hx - 18, hy - 18, hx + 18, hy + 18], fill=(255, 255, 255, 255))
        circ = Image.new("L", im.size, 0); ImageDraw.Draw(circ).ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=255)
        mag.putalpha(Image.fromarray(np.minimum(np.array(mag.getchannel("A")), np.array(circ))))
        im = Image.alpha_composite(im, mag); d = ImageDraw.Draw(im, "RGBA")
        d.ellipse([mx - mr, my - mr, mx + mr, my + mr], outline=CREAM + (255,), width=12)
        d.line([mx + mr * 0.72, my + mr * 0.72, mx + mr * 1.0, my + mr * 1.0], fill=CREAM + (255,), width=26)
        return im
    if sc == 4:
        img = space(t, 11); put_cut(img, t, 1.0)
        im = to_im(img, 0.4); d = ImageDraw.Draw(im, "RGBA")
        k = ease((t - 0.1) / 1.6); n = max(2, int(len(WALK4) * k))
        pts = [(CX + p[0] * CR * 0.98, CY + p[1] * CR * 0.98) for p in WALK4[:n]]
        d.line(pts, fill=(235, 252, 255, 200), width=3)
        d.ellipse([pts[-1][0] - 10, pts[-1][1] - 10, pts[-1][0] + 10, pts[-1][1] + 10], fill=(255, 255, 255, 255))
        kc = ease((t - 0.05) / 0.8); val = int(round(170000 * kc / 1000) * 1000)
        a = ease(t / 0.2); f = mono(120); s = nfmt(val); w = d.textlength(nfmt(170000), font=f)
        d.rounded_rectangle([540 - w / 2 - 50, 1180, 540 + w / 2 + 50, 1350], 30, fill=(20, 8, 26, int(225 * a)), outline=ORANGE + (int(230 * a),), width=5)
        d.text((540, 1250), s, font=f, fill=CREAM + (int(255 * a),), anchor="mm")
        d.text((540, 1322), YRS, font=mono(34), fill=ORANGE + (int(255 * a),), anchor="mm")
        return im
    if sc == 5:
        return tundra(t)

# ---------------------------------------------------------------- layout: photon boarding pass
def header(im, l1, l2, t, sc, L, instant=False):
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    X0, X1, Y0, Y1, PY = 60, 1000, 96, 486, 392
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([X0 + 6, Y0 + 14, X1 + 6, Y1 + 14], 30, fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    card = Image.new("RGBA", im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([X0, Y0, X1, Y1], 30, fill=CREAM + (250,))
    cd.rectangle([X0, Y0 + 28, X0 + 16, Y1 - 28], fill=ORANGE + (255,))
    for x in (X0, X1): cd.ellipse([x - 22, PY - 22, x + 22, PY + 22], fill=(0, 0, 0, 0))
    card = card  # punch notches
    al = np.array(card.getchannel("A")); yy, xx = np.ogrid[0:H, 0:W]
    for x in (X0, X1): al[((xx - x) ** 2 + (yy - PY) ** 2) < 22 ** 2] = 0
    card.putalpha(Image.fromarray(al)); im = Image.alpha_composite(im, card); d = ImageDraw.Draw(im, "RGBA")
    for x in range(X0 + 36, X1 - 30, 26): d.line([x, PY, x + 12, PY], fill=(150, 130, 120, 200), width=3)
    d.text((X0 + 46, Y0 + 40), HDR, font=mono(26), fill=(140, 90, 60, 255), anchor="lm")
    d.text((X1 - 40, Y0 + 40), f"{sc + 1}/{NS}", font=mono(26), fill=(140, 90, 60, 255), anchor="rm")
    f1 = K.fit(d, l1, 44, 820, "Bold"); f2 = K.fit(d, l2, 104, 840)
    d.text((X0 + 46, Y0 + 104), l1, font=f1, fill=(120, 60, 30, int(255 * a1)), anchor="lm")
    d.text((X0 + 42 - (1 - a2) * 20, Y0 + 210), l2, font=f2, fill=INK + (int(255 * a2),), anchor="lm")
    # route row
    ry = PY + 50; rx0, rx1 = X0 + 190, X1 - 400
    d.text((X0 + 46, ry), FROM, font=mono(30), fill=ORANGE + (255,), anchor="lm")
    d.text((rx1 + 22, ry), TO, font=mono(30), fill=(40, 110, 170, 255), anchor="lm")
    d.line([rx0, ry, rx1, ry], fill=(180, 160, 150, 255), width=4)
    prog = [0.97, 0.75 + 0.22 * ease(t / 1.0), 0.02 + 0.08 * ease((t - 0.9) / 0.6), 0.1 + 0.05 * math.sin(t * 7), 0.1 + 0.5 * ease(t / 1.6), 0.6 + 0.37 * ease(t / L)][sc]
    px = rx0 + (rx1 - rx0) * prog
    d.ellipse([px - 12, ry - 12, px + 12, ry + 12], fill=(40, 200, 240, 255), outline=INK + (255,), width=3)
    f = mono(30); fw = d.textlength(FIELD[sc], font=f); lw = d.textlength(ONWAY, font=mono(20))
    bx = X1 - 40 - max(fw, lw)
    d.text((bx, ry - 20), ONWAY, font=mono(20), fill=(140, 90, 60, 255), anchor="lm")
    d.text((bx, ry + 12), FIELD[sc], font=f, fill=(200, 60, 40, 255) if sc >= 4 else INK + (255,), anchor="lm")
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.3)
    im = header(im, *TXT[sc], t, sc, L, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 1180, col=(235, 50, 60), rot=-9)
    if sc == 5:
        return K.chip(im, CHIP[5], max(0.0, t - L * 0.45), y=1390)
    return K.chip(im, CHIP[sc], t, y=1390) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in [int(s) for s in os.environ.get("SCENES", "0,1,2,3,4,5").split(",")]:
        for kk in [float(x) for x in os.environ.get("KS", "0,0.5,0.97").split(",")]:
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "SunlightAge_EN" if LANG == "en" else "SunlightAge_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "synthwave"), seed=443, lang=LANG))
