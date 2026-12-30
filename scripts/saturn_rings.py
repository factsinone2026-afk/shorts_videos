"""Short «Думаешь, кольца Сатурна — толстая плита? Миф!» (RU/EN). myth_kit voice/mix.
Facts (checked 30 Dec 2026):
- NASA Science, Cassini «Rings»: "The rings are generally about 30 feet (10 meters) thick or so"; "almost completely
  composed of billions (if not trillions) of chunks of water ice, ranging in size from smaller than a grain of sand
  to the size of a mountain".
- Space.com «Saturn's rings»: "wide — 170,000 miles across (273,600 km) — but only about 30 feet (10 meters) thick";
  EarthSky «Saturn's rings: 10 weird facts» (2025): span about 273,000 km, avg ~10 m, seen edge-on every ~14 years
  and then almost disappear from view.
- Earth–Moon 384 400 km -> 273 000 km ≈ 71 % ≈ «почти три четверти пути до Луны» (computed).
- Paper 0.1 mm (Phil Plait, Slate 2014). 273 000 km / 10 m = 2.73e7 -> 0.1 mm × 2.73e7 ≈ 2.7 km («почти три км»,
  EN 1.7 mi «almost two miles») (computed; Plait's own model: 1.7 miles).
NEW layout: «BLUEPRINT» — navy engineering-drawing sheet with cyan grid, drawing frame with zone marks, a title
block at the top (mono «ЧЕРТЁЖ · КОЛЬЦА САТУРНА» + «ЛИСТ n/6», amber kicker, big white line, a SCALE bar whose
label changes per scene) and cyan dimension lines with arrowheads on the objects. Saturn = orthographic ray-traced
oblate planet (planet_sprites texture) + ring plane with C/B/Cassini/A profile, planet shadow on rings, ring shadow
on the planet. Scenes: hook Saturn; width dimension + Earth→Moon bar; camera drops edge-on + magnifier with a 10 m
slab next to a 3-storey house; drifting ice chunks; ring shrunk to a paper annulus lying on a 3 km town map; edge-on
vanish. Palette: blueprint navy / cyan / ice white / Saturn amber.
usage: python3 saturn_rings.py OUTDIR (PREVIEW=1, LANG_=en)"""
import sys, os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myth_kit as K
from myth_kit import W, H, ease
import planet_sprites as PS

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANG = os.environ.get("LANG_", "ru")
NAVY, CYAN, ICE, AMBER, WHITE = (12, 34, 74), (110, 210, 255), (225, 240, 255), (255, 186, 72), (250, 250, 252)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_MF = {}
def mono(s):
    if s not in _MF: _MF[s] = ImageFont.truetype(MONO, s)
    return _MF[s]

if LANG == "ru":
    LINES = [["Думаешь, кольца Сатурна — это толстая плита?", "Миф!"],
             "В ширину кольца — двести семьдесят три тысячи километров. Почти три четверти пути до Луны.",
             "А в толщину — всего около десяти метров. Как трёхэтажный дом.",
             "И это не плита, а миллиарды кусочков льда: от песчинки до огромной глыбы.",
             "Уменьши кольца до толщины листа бумаги, и они будут почти три километра в ширину.",
             "Поэтому, если смотреть на них ребром, кольца почти исчезают.",
             "Подпишись на новые факты.",
             "Итак, вопрос:"]
    TXT = [("КОЛЬЦА САТУРНА —", "ТОЛСТАЯ ПЛИТА?"), ("ШИРИНА КОЛЕЦ", "273 000 КМ"), ("А ТОЛЩИНА —", "≈ 10 МЕТРОВ"),
           ("ЭТО НЕ ПЛИТА,", "А КУСОЧКИ ЛЬДА"), ("ТОНКИЕ, КАК БУМАГА:", "≈ 3 КМ В ШИРИНУ"), ("ВИД РЕБРОМ:", "КОЛЬЦА ИСЧЕЗАЮТ")]
    CHIP = ["", "≈ ¾ пути от Земли до Луны", "как трёхэтажный дом", "источник: NASA, Space.com", "лист бумаги ≈ 0,1 мм",
            "а у какой ещё планеты есть кольца? ↓"]
    SHEET = "ЧЕРТЁЖ · КОЛЬЦА САТУРНА"; LIST = "ЛИСТ"; SCALE_W = "МАСШТАБ"
    SCALE = ["50 000 км", "100 000 км", "10 м", "1 м", "1 км", "50 000 км"]
    STAMP_W = "МИФ"; WIDTH = "273 000 км"; THICK = "≈ 10 м"; HOUSE = "3 этажа"; EARTH, MOON = "Земля", "Луна"
    RINGS = "кольца"; SAND, ROCK = "песчинка", "глыба"; KM3 = "≈ 3 км"; PAPER = "0,1 мм"; EDGE = "вид ребром"; Q = "толщина?"
else:
    LINES = [["Think Saturn's rings are a thick, solid slab?", "Myth!"],
             "A hundred and seventy thousand miles across. Three quarters of the way to the Moon.",
             "But only about thirty feet thick. Like a three-story building.",
             "And it's not a slab. It's billions of chunks of ice, from sand grains to boulders.",
             "Shrink them to the thickness of paper, and they'd be almost two miles wide.",
             "That's why, seen edge-on, the rings almost vanish.",
             "Follow for more facts.",
             "Quick question:"]
    TXT = [("SATURN'S RINGS:", "A THICK SLAB?"), ("RING WIDTH", "170,000 MILES"), ("BUT THICKNESS:", "≈ 30 FEET"),
           ("NOT A SLAB —", "CHUNKS OF ICE"), ("THIN AS PAPER:", "≈ 2 MILES WIDE"), ("SEEN EDGE-ON,", "THEY VANISH")]
    CHIP = ["", "≈ ¾ of the way from Earth to the Moon", "like a three-story building", "source: NASA, Space.com",
            "a sheet of paper ≈ 0.1 mm", "which other planets have rings? ↓"]
    SHEET = "DRAWING · SATURN'S RINGS"; LIST = "SHEET"; SCALE_W = "SCALE"
    SCALE = ["30,000 mi", "60,000 mi", "30 ft", "3 ft", "1 mile", "30,000 mi"]
    STAMP_W = "MYTH"; WIDTH = "170,000 mi"; THICK = "≈ 30 ft"; HOUSE = "3 stories"; EARTH, MOON = "Earth", "Moon"
    RINGS = "rings"; SAND, ROCK = "grain", "boulder"; KM3 = "≈ 1.7 mi"; PAPER = "0.1 mm"; EDGE = "edge-on"; Q = "thickness?"
NS = 6
CLIPS, SPLIT, LOG = K.voice(LINES, OUT, LANG)
D = K.durations(CLIPS, NS); MYTH_T = 0.10 + SPLIT

# ---------------------------------------------------------------- blueprint background
def _bp():
    y = np.linspace(0, 1, H)[:, None, None]
    a = (np.array(NAVY, np.float32) * (1.05 - 0.35 * y) + 0 * y).repeat(W, 1)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, W, 40): d.line([x, 0, x, H], fill=CYAN + ((46 if x % 200 == 0 else 16),), width=1 if x % 200 else 2)
    for yy in range(0, H, 40): d.line([0, yy, W, yy], fill=CYAN + ((46 if yy % 200 == 0 else 16),), width=1 if yy % 200 else 2)
    d.rectangle([24, 24, W - 24, H - 24], outline=CYAN + (150,), width=3); d.rectangle([34, 34, W - 34, H - 34], outline=CYAN + (70,), width=1)
    for i, yy in enumerate(range(240, H - 100, 320)):
        d.line([24, yy, 34, yy], fill=CYAN + (150,), width=2); d.text((12, yy + 160), "ABCDEF"[i % 6], font=mono(18), fill=CYAN + (120,), anchor="mm")
    gr = np.random.default_rng(3).normal(0, 4, (H // 2, W // 2)).astype(np.float32)
    a = np.array(im).astype(np.float32); a[..., :3] += cv2.resize(gr, (W, H))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
BP = _bp()
STARS = [(np.random.default_rng(9).uniform(40, W - 40), np.random.default_rng(i).uniform(450, 1500), np.random.default_rng(i + 99).uniform(0.6, 2.2)) for i in range(70)]
def bg(t, stars=True):
    im = BP.copy()
    if stars:
        d = ImageDraw.Draw(im, "RGBA"); r = np.random.default_rng(11)
        for i in range(90):
            x, y, s = r.uniform(40, W - 40), r.uniform(440, 1700), r.uniform(0.8, 2.4)
            a = 0.35 + 0.35 * math.sin(t * 1.3 + i)
            d.ellipse([x - s, y - s, x + s, y + s], fill=ICE + (int(255 * a),))
    return im

# ---------------------------------------------------------------- Saturn ray tracer (orthographic)
TEX = PS.tex("saturn"); TH_, TW_ = TEX.shape[:2]
_rr = np.linspace(1.0, 2.4, 2800); _n = np.random.default_rng(4).random(2800)
_n = np.convolve(_n, np.ones(5) / 5, "same")
def _prof(r):
    a = np.zeros_like(r)
    a = np.where((r > 1.24) & (r < 1.53), 0.16 + 0.10 * np.interp(r, _rr, _n), a)          # C ring
    a = np.where((r >= 1.53) & (r < 1.95), 0.70 + 0.28 * np.interp(r, _rr, _n), a)          # B ring
    a = np.where((r >= 1.95) & (r < 2.03), 0.04, a)                                         # Cassini division
    a = np.where((r >= 2.03) & (r < 2.27), 0.50 + 0.22 * np.interp(r, _rr, _n), a)          # A ring
    a = np.where((r > 2.212) & (r < 2.222), 0.05, a)                                        # Encke gap
    return a
_RC = np.array([[1.24, (120, 112, 100)], [1.53, (196, 180, 150)], [1.8, (226, 212, 182)], [1.95, (210, 192, 160)],
                [2.03, (190, 176, 150)], [2.27, (170, 160, 140)]], dtype=object)
def _rcol(r):
    xs = np.array([c[0] for c in _RC], float); cs = np.array([c[1] for c in _RC], float) / 255
    return np.stack([np.interp(r, xs, cs[:, k]) for k in range(3)], -1)
LSUN = np.array([-0.55, 0.42, 0.72]); LSUN /= np.linalg.norm(LSUN)
OBL = 0.90
def _sphere(ox, oy, oz, dx, dy, dz):
    k = 1 / OBL; oy2, dy2 = oy * k, dy * k
    a = dx * dx + dy2 * dy2 + dz * dz; b = 2 * (ox * dx + oy2 * dy2 + oz * dz); c = ox * ox + oy2 * oy2 + oz * oz - 1
    disc = b * b - 4 * a * c
    t = (-b - np.sqrt(np.clip(disc, 0, None))) / (2 * a)
    return disc, t

def saturn(im, cx, cy, s, el, roll=0.0, spin=0.0, box=None, ss_=1):
    """composite Saturn onto PIL im. el = camera elevation above ring plane (deg)."""
    x0, y0, x1, y1 = box or (int(cx - 2.4 * s), int(cy - 2.4 * s), int(cx + 2.4 * s), int(cy + 2.4 * s))
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float64)
    u = (X - cx) / s; v = -(Y - cy) / s
    rr_ = math.radians(roll); ur = u * math.cos(rr_) + v * math.sin(rr_); vr = -u * math.sin(rr_) + v * math.cos(rr_)
    e = math.radians(max(el, 0.05)); se, ce = math.sin(e), math.cos(e)
    ox = ur; oy = 10 * se + vr * ce; oz = 10 * ce - vr * se
    dx, dy, dz = 0.0, -se, -ce
    disc, tp = _sphere(ox, oy, oz, dx, dy, dz); hitp = disc > 0
    px, py, pz = ox + tp * dx, oy + tp * dy, oz + tp * dz
    nx, ny, nz = px, py / OBL ** 2, pz; nn = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9; nx, ny, nz = nx / nn, ny / nn, nz / nn
    lam = np.clip(nx * LSUN[0] + ny * LSUN[1] + nz * LSUN[2], 0, 1)
    lat = np.arcsin(np.clip(py / OBL, -1, 1)); lon = (np.arctan2(px, pz) + spin) % (2 * math.pi)
    ty = np.clip(((0.5 - lat / math.pi) * TH_).astype(int), 0, TH_ - 1); tx = np.clip((lon / (2 * math.pi) * TW_).astype(int), 0, TW_ - 1)
    pc = TEX[ty, tx]
    # ring shadow on planet
    sr = -py / LSUN[1]; qx, qz = px + sr * LSUN[0], pz + sr * LSUN[2]; rq = np.sqrt(qx * qx + qz * qz)
    shade = np.where(sr > 0, 1 - 0.85 * _prof(rq), 1)
    mu = np.clip(nz * ce + ny * se, 0, 1)
    pcol = pc * (0.04 + 0.96 * lam * shade)[..., None] * (0.75 + 0.25 * mu ** 0.5)[..., None]
    # ring plane
    tr = oy / se; rx, rz = ox + tr * dx, oz + tr * dz; rr = np.sqrt(rx * rx + rz * rz)
    ra = _prof(rr) * min(1.0, 0.55 + 0.45 / max(se * 3, 0.35))
    d2, t2 = _sphere(rx, np.zeros_like(rx), rz, LSUN[0], LSUN[1], LSUN[2]); insh = (d2 > 0) & (t2 > 0)
    rcol = _rcol(rr) * np.where(insh, 0.10, 1.0)[..., None] * 1.05
    front = (~hitp) | (tr < tp)
    ra = np.where(front, ra, 0)
    col = np.where(hitp[..., None], pcol, 0); al = hitp.astype(np.float64)
    col = col * (1 - ra[..., None]) + rcol * ra[..., None]; al = np.clip(al + ra * (1 - al), 0, 1)
    rgba = np.dstack([np.clip(col, 0, 1) * 255, al * 255]).astype(np.float32)
    rgba = cv2.GaussianBlur(rgba, (0, 0), 0.7)
    lay = Image.fromarray(rgba.astype(np.uint8), "RGBA")
    # soft glow
    g = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.ellipse([cx - s * 1.15, cy - s * 1.1, cx + s * 1.15, cy + s * 1.1], fill=AMBER + (40,))
    im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(s * 0.25)))
    im.alpha_composite(lay, (x0, y0)); return im
def ring_pt(cx, cy, s, el, roll, r, ang):
    """screen position of ring-plane point at radius r, angle ang (0 = right ansa, +pi/2 toward camera)."""
    e = math.radians(max(el, 0.05)); x = r * math.cos(ang); z = r * math.sin(ang)
    ur = x; vr = -z * math.sin(e)                    # v of a point (x,0,z): v = y*ce - z*se
    rr_ = math.radians(roll); u = ur * math.cos(rr_) - vr * math.sin(rr_); v = ur * math.sin(rr_) + vr * math.cos(rr_)
    return cx + u * s, cy - v * s

# ---------------------------------------------------------------- drawing helpers
def lab(d, x, y, txt, col=ICE, size=40, a=1.0, anchor="mm", font=None):
    if a < 0.02: return
    d.text((x, y), txt, font=font or K.fnt(size, "Bold"), fill=tuple(col) + (int(255 * a),), anchor=anchor, stroke_width=4, stroke_fill=(6, 18, 44, int(230 * a)))
def arrow(d, x, y, ang, col, a, L=22):
    for s in (-1, 1):
        d.line([x, y, x - L * math.cos(ang + s * 0.42), y - L * math.sin(ang + s * 0.42)], fill=col + (int(255 * a),), width=4)
def dim(d, p0, p1, txt, a=1.0, k=1.0, col=CYAN, tpos=0.5, toff=-38, tsize=40):
    """dimension line p0->p1 drawn to fraction k, arrowheads, label box."""
    if a <= 0.02: return
    (x0, y0), (x1, y1) = p0, p1; xm, ym = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    ang = math.atan2(y1 - y0, x1 - x0)
    d.line([x0, y0, xm, ym], fill=col + (int(240 * a),), width=4)
    arrow(d, x0, y0, ang + math.pi, col, a)
    if k > 0.98: arrow(d, x1, y1, ang, col, a)
    if k > 0.6 and txt:
        aa = a * ease((k - 0.6) / 0.3); tx, ty = x0 + (x1 - x0) * tpos, y0 + (y1 - y0) * tpos + toff
        f = mono(tsize); w = d.textlength(txt, font=f)
        d.rounded_rectangle([tx - w / 2 - 18, ty - 30, tx + w / 2 + 18, ty + 30], 10, fill=(8, 24, 56, int(230 * aa)), outline=col + (int(220 * aa),), width=3)
        d.text((tx, ty), txt, font=f, fill=WHITE + (int(255 * aa),), anchor="mm")
def ext(d, x0, y0, x1, y1, a, col=CYAN):
    if a > 0.02:
        n = int(math.hypot(x1 - x0, y1 - y0) / 14)
        for i in range(0, n, 2):
            d.line([x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n], fill=col + (int(170 * a),), width=2)

def magnifier(im, cx, cy, r, inner, a, src=None):
    if a <= 0.02: return im
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(255 * a))
    im.paste(inner, (0, 0), m); d = ImageDraw.Draw(im, "RGBA")
    if src:
        sx, sy, sr = src
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], outline=CYAN + (int(230 * a),), width=4)
        for sgn in (-1, 1):
            ang = math.atan2(cy - sy, cx - sx) + sgn * math.pi / 2
            d.line([sx + sr * math.cos(ang), sy + sr * math.sin(ang), cx + r * math.cos(ang), cy + r * math.sin(ang)], fill=CYAN + (int(150 * a),), width=3)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CYAN + (int(255 * a),), width=7)
    d.ellipse([cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10], outline=ICE + (int(90 * a),), width=2)
    return im

# ice chunks (shared)
_IR = np.random.default_rng(21)
CHUNKS = []
for i in range(130):
    z = _IR.uniform(0, 1)                                            # depth 0 near .. 1 far
    size = float(np.exp(_IR.normal(2.9, 0.8))) * (1.3 - 0.8 * z)
    nv = _IR.integers(6, 10); ang = np.sort(_IR.uniform(0, 2 * math.pi, nv)); rad = _IR.uniform(0.65, 1.0, nv)
    CHUNKS.append(dict(x=_IR.uniform(-200, W + 200), y=1010 + _IR.normal(0, 1) * 170 * (1 - 0.4 * z), z=z, s=min(size, 90),
                       ang=ang, rad=rad, rot=_IR.uniform(0, 6.3), spd=60 * (1.2 - z), sp=_IR.uniform(-0.5, 0.5)))
CHUNKS.append(dict(x=700, y=1060, z=0.0, s=125, ang=np.sort(_IR.uniform(0, 2 * math.pi, 9)), rad=_IR.uniform(0.7, 1.0, 9), rot=0.3, spd=22, sp=0.12))
CHUNKS.sort(key=lambda c: -c["z"])
BIG = [i for i, c in enumerate(CHUNKS) if c["s"] == 125][0]

def chunks(im, t, a=1.0):
    d = ImageDraw.Draw(im, "RGBA")
    for i, c in enumerate(CHUNKS):
        x = (c["x"] - c["spd"] * t) % (W + 400) - 200; y = c["y"]; s = c["s"]; rot = c["rot"] + c["sp"] * t
        pts = [(x + s * r * math.cos(q + rot), y + s * r * 0.8 * math.sin(q + rot)) for q, r in zip(c["ang"], c["rad"])]
        sh = 0.55 + 0.45 * (1 - c["z"])
        base = tuple(int(v * sh) for v in (196, 214, 232))
        d.polygon(pts, fill=base + (int(255 * a),))
        hl = [(x + (px - x) * 0.55 - s * 0.18, y + (py - y) * 0.55 - s * 0.16) for px, py in pts]
        d.polygon(hl, fill=tuple(min(255, int(v * 1.12)) for v in (236, 246, 255)) + (int(150 * a * sh),))
        c["_pos"] = (x, y, s)
    return im

# town map for scene 4
def _town():
    M = 1500; im = Image.new("RGBA", (M, M), (14, 40, 84, 255)); d = ImageDraw.Draw(im, "RGBA")
    r = np.random.default_rng(8); blk = 100
    for gx in range(0, M, blk):
        for gy in range(0, M, blk):
            if r.random() < 0.08: d.rectangle([gx + 10, gy + 10, gx + blk - 10, gy + blk - 10], fill=(40, 96, 90, 255)); continue
            for k in range(r.integers(1, 4)):
                w_, h_ = r.integers(20, 70), r.integers(20, 70); x_, y_ = gx + 12 + r.integers(0, blk - 24 - w_ + 1), gy + 12 + r.integers(0, blk - 24 - h_ + 1)
                d.rectangle([x_, y_, x_ + w_, y_ + h_], fill=(30, 70, 130, 255), outline=CYAN + (90,), width=1)
    for g in range(0, M, blk): d.line([g, 0, g, M], fill=(120, 170, 220, 120), width=6); d.line([0, g, M, g], fill=(120, 170, 220, 120), width=6)
    d.line([0, M * 0.62, M, M * 0.48], fill=(170, 210, 255, 170), width=16)
    return im
TOWN = _town()
SRC4 = np.float32([[0, 0], [1500, 0], [1500, 1500], [0, 1500]]); DST4 = np.float32([[150, 560], [930, 560], [1330, 1420], [-250, 1420]])
HM4 = cv2.getPerspectiveTransform(SRC4, DST4)
def mp(x, y):
    p = HM4 @ np.array([x, y, 1.0]); return p[0] / p[2], p[1] / p[2]

def house(d, x, y, h, a, col=CYAN):
    """3-storey house outline, bottom-left (x,y), height h."""
    w = h * 0.72; c = col + (int(255 * a),); fl = h * 0.82 / 3
    d.rectangle([x, y - h * 0.82, x + w, y], outline=c, width=4)
    d.polygon([(x - 8, y - h * 0.82), (x + w / 2, y - h), (x + w + 8, y - h * 0.82)], outline=c)
    d.line([x - 8, y - h * 0.82, x + w / 2, y - h, x + w + 8, y - h * 0.82], fill=c, width=4)
    for k in range(3):
        yy = y - fl * (k + 0.5)
        for j in range(3):
            xx = x + w * (0.2 + 0.3 * j); d.rectangle([xx - 7, yy - 9, xx + 7, yy + 9], fill=AMBER + (int(200 * a),))

# ---------------------------------------------------------------- scenes
def art(sc, t, L):
    if sc == 0:
        im = bg(t); el = 24 - 4 * ease(t / L)
        cx, cy, s = 520, 930, 190
        im = saturn(im, cx, cy, s, el, -14, 0.25 * t)
        d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.5) / 0.3)
        x, y = ring_pt(cx, cy, s, el, -14, 2.2, math.pi + 0.3)
        d.line([x, y, x + 30, y + 170], fill=CYAN + (int(220 * a),), width=3); arrow(d, x, y, math.atan2(-170, -30), CYAN, a)
        lab(d, x + 40, y + 205, Q, AMBER, 44, a)
        return im
    if sc == 1:
        im = bg(t); el = 26; cx, cy, s = 520, 830, 168
        im = saturn(im, cx, cy, s, el, 0, 0.25 * t + 1)
        d = ImageDraw.Draw(im, "RGBA")
        yL = cy + 2.27 * s * math.sin(math.radians(el)) + 60
        ext(d, cx - 2.27 * s, cy, cx - 2.27 * s, yL + 20, ease(t / 0.3)); ext(d, cx + 2.27 * s, cy, cx + 2.27 * s, yL + 20, ease(t / 0.3))
        dim(d, (cx - 2.27 * s, yL), (cx + 2.27 * s, yL), WIDTH, 1, ease((t - 0.1) / 0.6), toff=0)
        # Earth -> Moon bar
        a = ease((t - L * 0.42) / 0.4); by = 1225; ex, mx = 110, 900
        if a > 0:
            d.line([ex, by, mx, by], fill=ICE + (int(120 * a),), width=3)
            d.ellipse([ex - 22, by - 22, ex + 22, by + 22], fill=(70, 150, 255, int(255 * a)), outline=WHITE + (int(255 * a),), width=2)
            d.ellipse([mx - 13, by - 13, mx + 13, by + 13], fill=(210, 210, 215, int(255 * a)))
            lab(d, ex + 8, by + 52, EARTH, ICE, 34, a, "lm"); lab(d, mx, by + 52, MOON, ICE, 34, a)
            k = ease((t - L * 0.42 - 0.2) / 0.6); xe = ex + (mx - ex) * 0.71 * k
            d.rounded_rectangle([ex, by - 12, max(ex + 4, xe), by + 12], 8, fill=AMBER + (int(235 * a),))
            if k > 0.95: lab(d, (ex + xe) / 2, by - 46, RINGS + " ≈ 71 %", AMBER, 36, ease((k - 0.95) / 0.05))
        return im
    if sc == 2:
        im = bg(t); el = 26 - 25.6 * ease(t / (L * 0.42)); cx, cy, s = 500, 735, 180
        im = saturn(im, cx, cy, s, el, 0, 0.25 * t + 2)
        a = ease((t - L * 0.42) / 0.35)
        sx, sy = ring_pt(cx, cy, s, el, 0, 2.15, 0.0)
        inner = bg(t, stars=False); di = ImageDraw.Draw(inner, "RGBA")
        mx, my, R = 560, 1110, 230
        # slab: icy band
        top, bot = my - 70, my + 70
        r = np.random.default_rng(5)
        di.rectangle([mx - R, top, mx + R, bot], fill=(178, 166, 140, 255))
        for i in range(160):
            x = r.uniform(mx - R, mx + R) - 30 * t; y = r.uniform(top + 4, bot - 4); q = r.uniform(3, 12)
            di.ellipse([x - q, y - q * 0.7, x + q, y + q * 0.7], fill=(int(r.uniform(200, 245)),) * 2 + (int(r.uniform(215, 255)), 255))
        house(di, mx - 190, bot, bot - top, 1.0 * ease((t - L * 0.55) / 0.3), WHITE)
        dim(di, (mx + 40, bot), (mx + 40, top), THICK, 1, ease((t - L * 0.5) / 0.4), toff=0, tpos=0.5, tsize=36)
        im = magnifier(im, mx, my, R, inner, a, (sx, sy, 34))
        if a > 0.9: d = ImageDraw.Draw(im, "RGBA"); lab(d, mx - 190 + 52, bot + 40, HOUSE, WHITE, 32, ease((t - L * 0.6) / 0.3))
        return im
    if sc == 3:
        im = bg(t)
        sat = saturn(Image.new("RGBA", (W, H), (0, 0, 0, 0)), 860, 700, 360, 9, -8, 0.2 * t)
        sat = sat.filter(ImageFilter.GaussianBlur(10)); r_, g_, b_, a_ = sat.split(); sat.putalpha(a_.point(lambda p: int(p * 0.75)))
        im = Image.alpha_composite(im, sat)
        im = chunks(im, t + 0.0, 1.0)
        d = ImageDraw.Draw(im, "RGBA"); a = ease((t - 0.9) / 0.3)
        # labels: tiny chunk + big chunk
        x, y, s_ = CHUNKS[BIG]["_pos"]
        lab(d, x, y - s_ - 40, ROCK, AMBER, 46, a)
        x, y = 300 - 10 * t, 760
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=ICE + (255,))
        d.ellipse([x - 28, y - 28, x + 28, y + 28], outline=CYAN + (int(230 * a),), width=3)
        lab(d, x, y - 62, SAND, CYAN, 38, a)
        return im
    if sc == 4:
        im = bg(t, stars=False)
        tw = TOWN.copy(); dt = ImageDraw.Draw(tw, "RGBA")
        k = ease((t - 0.2) / 0.7); c, Ro, Ri = 750, 450, 450 * 1.24 / 2.27
        Ro_k = Ro * (0.2 + 0.8 * k)
        ring = Image.new("RGBA", tw.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ring)
        dr.ellipse([c - Ro_k, c - Ro_k, c + Ro_k, c + Ro_k], fill=(246, 244, 236, 215)); dr.ellipse([c - Ri * Ro_k / Ro, c - Ri * Ro_k / Ro, c + Ri * Ro_k / Ro, c + Ri * Ro_k / Ro], fill=(0, 0, 0, 0))
        dr.ellipse([c - Ro_k * 0.86, c - Ro_k * 0.86, c + Ro_k * 0.86, c + Ro_k * 0.86], outline=(200, 196, 186, 160), width=12)
        tw = Image.alpha_composite(tw, ring)
        wa = cv2.warpPerspective(np.array(tw), HM4, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        im = Image.alpha_composite(im, Image.fromarray(wa, "RGBA")); d = ImageDraw.Draw(im, "RGBA")
        p0, p1 = mp(c - Ro, c + 520), mp(c + Ro, c + 520)
        ext(d, *mp(c - Ro, c), *p0, ease((t - 0.8) / 0.3)); ext(d, *mp(c + Ro, c), *p1, ease((t - 0.8) / 0.3))
        dim(d, p0, p1, KM3, 1, ease((t - 0.8) / 0.6), toff=0, tsize=46)
        # paper edge inset
        a = ease((t - L * 0.45) / 0.35); ix, iy, R = 250, 760, 150
        if a > 0:
            inner = BP.copy(); di = ImageDraw.Draw(inner, "RGBA")
            di.polygon([(ix - R, iy + 30), (ix + R, iy - 10), (ix + R, iy - 2), (ix - R, iy + 38)], fill=(246, 244, 236, 255))
            dim(di, (ix + 40, iy + 70), (ix + 40, iy + 12), "", 1, 1)
            src = mp(c - Ro * 0.9, c)
            im = magnifier(im, ix, iy, R, inner, a, None); d = ImageDraw.Draw(im, "RGBA")
            lab(d, ix + 10, iy + 100, PAPER, WHITE, 40, a)
        return im
    if sc == 5:
        im = bg(t); el = 18 - 17.7 * ease((t - 0.2) / (L * 0.6)); cx, cy, s = 520, 900, 200
        im = saturn(im, cx, cy, s, el, -6, 0.25 * t + 3)
        d = ImageDraw.Draw(im, "RGBA"); a = ease((t - L * 0.6) / 0.3)
        x, y = ring_pt(cx, cy, s, el, -6, 2.1, math.pi)
        d.line([x + 10, y + 20, x + 40, y + 230], fill=CYAN + (int(220 * a),), width=3); arrow(d, x + 10, y + 20, math.atan2(-210, -30), CYAN, a)
        lab(d, x + 60, y + 265, EDGE, AMBER, 44, a)
        return im

# ---------------------------------------------------------------- layout: blueprint title block
def block(im, l1, l2, t, sc, instant=False):
    a1 = 1.0 if instant else ease(t / 0.2); a2 = 1.0 if instant else ease((t - 0.08) / 0.25)
    X0, Y0, X1, Y1 = 60, 96, 960, 470
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.rectangle([X0, Y0, X1, Y1], fill=(6, 20, 50, 215))
    im = Image.alpha_composite(im, sh); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([X0, Y0, X1, Y1], outline=CYAN + (255,), width=4)
    d.line([X0, Y0 + 62, X1, Y0 + 62], fill=CYAN + (200,), width=2); d.line([X1 - 190, Y0, X1 - 190, Y0 + 62], fill=CYAN + (200,), width=2)
    d.line([X0, Y1 - 62, X1, Y1 - 62], fill=CYAN + (200,), width=2); d.line([X0 + 230, Y1 - 62, X0 + 230, Y1], fill=CYAN + (200,), width=2)
    d.text((X0 + 22, Y0 + 31), SHEET, font=mono(28), fill=CYAN + (255,), anchor="lm")
    d.text((X1 - 95, Y0 + 31), f"{LIST} {sc + 1}/{NS}", font=mono(28), fill=CYAN + (255,), anchor="mm")
    f1 = K.fit(d, l1, 52, 840, "Bold"); f2 = K.fit(d, l2, 108, 850)
    d.text((X0 + 26, Y0 + 112 - (1 - a1) * 14), l1, font=f1, fill=AMBER + (int(255 * a1),), anchor="lm")
    d.text((X0 + 22 - (1 - a2) * 24, Y0 + 214), l2, font=f2, fill=WHITE + (int(255 * a2),), anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0, int(160 * a2)))
    # scale bar cell
    d.text((X0 + 115, Y1 - 31), SCALE_W, font=mono(26), fill=CYAN + (255,), anchor="mm")
    k = 1.0 if instant else ease(t / 0.4); bx0, bx1, byy = X0 + 262, X0 + 262 + 300 * k, Y1 - 31
    for i in range(4):
        xa, xb = bx0 + (bx1 - bx0) * i / 4, bx0 + (bx1 - bx0) * (i + 1) / 4
        d.rectangle([xa, byy - 9, xb, byy + 9], fill=(WHITE if i % 2 == 0 else NAVY) + (255,), outline=WHITE + (255,), width=2)
    d.text((X0 + 600, byy), SCALE[sc], font=mono(30), fill=WHITE + (int(255 * k),), anchor="lm")
    return im

def draw(sc, t, L):
    im = K.vignette(art(sc, t, L), 0.35)
    im = block(im, *TXT[sc], t, sc, instant=(sc == 0))
    if sc == 0 and t >= MYTH_T: im = K.stamp(im, STAMP_W, t - MYTH_T, 540, 1300, col=(255, 90, 70), rot=-8)
    if sc == 5: return K.chip(im, CHIP[5], max(0.0, t - L * 0.4), y=1405)
    return K.chip(im, CHIP[sc], t, y=1405) if CHIP[sc] else im

if os.environ.get("PREVIEW"):
    for sc in [int(s) for s in os.environ.get("SCENES", "0,1,2,3,4,5").split(",")]:
        for kk in [float(x) for x in os.environ.get("KS", "0,0.5,0.97").split(",")]:
            tt = D[sc] * kk
            draw(sc, tt, D[sc]).convert("RGB").save(f"{OUT}/prev_{LANG}_{sc}_{int(kk*100)}.jpg", quality=85)
    print("durations", [round(x, 2) for x in D], round(sum(D), 1), LOG); sys.exit()

print(K.render(OUT, "SaturnRings_EN" if LANG == "en" else "SaturnRings_RU", NS, D, CLIPS, draw,
               style=os.environ.get("MUSIC", "trap"), seed=471, lang=LANG))
