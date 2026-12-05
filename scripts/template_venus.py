import sys, os, math, random, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
ACCENT = (255, 200, 87)
WHITE = (255, 255, 255)

T = {
 "ru": dict(
   hook=["Планета, где", "«день» длиннее", "года"],
   name="ВЕНЕРА",
   spin_t=["Один оборот", "вокруг своей оси"], spin_u="земных дня",
   orbit_t=["Один оборот", "вокруг Солнца"], orbit_u="дней",
   cmp_t=["Вращается медленнее,", "чем летает вокруг Солнца"],
   cmp_a="Оборот вокруг оси", cmp_b="Год на Венере",
   bonus_t=["И крутится она", "в обратную сторону"], bonus_b=["Солнце там встаёт", "на западе"],
   cta=["Подпишись —", "новый факт", "каждый день"],
 ),
 "en": dict(
   hook=["A planet where", "a “day” is longer", "than a year"],
   name="VENUS",
   spin_t=["One spin", "on its axis"], spin_u="Earth days",
   orbit_t=["One trip", "around the Sun"], orbit_u="days",
   cmp_t=["It spins slower", "than it orbits the Sun"],
   cmp_a="One spin on its axis", cmp_b="One Venus year",
   bonus_t=["And it spins", "backwards"], bonus_b=["The Sun rises", "in the west"],
   cta=["Follow for", "a new fact", "every day"],
 ),
}

def font(p, s): return ImageFont.truetype(p, s)

def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

# ---------- static assets ----------
def make_bg():
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(14 + 10 * k), int(12 + 4 * k), int(38 - 18 * k)))
    rnd = random.Random(7)
    for _ in range(260):
        x, y = rnd.randrange(W), rnd.randrange(H)
        b = rnd.randint(90, 255); r = rnd.choice([1, 1, 1, 2, 2, 3])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 20)))
    return bg

def make_planet(R, spin=0.0):
    S = 2 * R * 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S // 2; r = 2 * R
    for i in range(r, 0, -2):
        k = i / r
        col = (int(250 - 40 * k), int(200 - 90 * k), int(120 - 80 * k), 255)
        off = int((1 - k) * r * 0.35)
        d.ellipse([c - i - off, c - i - off, c + i - off, c + i - off], fill=col)
    # cloud bands that slide with spin
    mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse([c - r, c - r, c + r, c + r], fill=255)
    bands = Image.new("RGBA", (S, S), (0, 0, 0, 0)); bd = ImageDraw.Draw(bands)
    for j in range(7):
        y = c - r + (j + 0.5) * (2 * r / 7)
        x0 = c - r + ((spin * 2 * r * (0.6 + 0.1 * j)) % (2 * r)) - 2 * r
        for k in range(3):
            xx = x0 + k * 2 * r
            bd.ellipse([xx, y - r * 0.05, xx + r * 1.3, y + r * 0.05], fill=(255, 235, 190, 60))
    bands.putalpha(Image.composite(bands.getchannel("A"), Image.new("L", (S, S), 0), mask))
    im = Image.alpha_composite(im, bands)
    # night side shading
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    sd.ellipse([c - r + r * 0.55, c - r + r * 0.3, c + r * 1.9, c + r * 1.9], fill=(10, 5, 30, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(r * 0.15))
    sh.putalpha(Image.composite(sh.getchannel("A"), Image.new("L", (S, S), 0), mask))
    im = Image.alpha_composite(im, sh)
    return im.resize((2 * R, 2 * R), Image.LANCZOS)

def glow(R, col):
    S = R * 4
    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([R, R, 3 * R, 3 * R], fill=col + (140,))
    return g.filter(ImageFilter.GaussianBlur(R * 0.5))

BG = make_bg()
GLOW = glow(300, (255, 170, 80))

def paste_c(base, im, cx, cy, alpha=1.0):
    if alpha < 1:
        im = im.copy(); a = im.getchannel("A").point(lambda v: int(v * alpha)); im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def text_block(base, lines, y, size, t, delay=0.0, col=WHITE, fnt=BOLD, step=None):
    f = font(fnt, size); d = ImageDraw.Draw(base)
    step = step or int(size * 1.18)
    for i, ln in enumerate(lines):
        a = ease((t - delay - i * 0.12) / 0.45)
        if a <= 0: continue
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        w = ld.textlength(ln, font=f)
        yy = y + i * step + int((1 - a) * 40)
        ld.text(((W - w) / 2 + 4, yy + 5), ln, font=f, fill=(0, 0, 0, int(160 * a)))
        ld.text(((W - w) / 2, yy), ln, font=f, fill=col + (int(255 * a),))
        base.alpha_composite(layer)

# ---------- scenes ----------
def s_hook(t, L):
    im = BG.convert("RGBA")
    R = int(260 + 40 * ease(t / 3))
    paste_c(im, GLOW, W / 2, 1230)
    paste_c(im, make_planet(R, t * 0.05), W / 2, 1230)
    text_block(im, L["hook"][:2], 330, 92, t, 0.1)
    text_block(im, L["hook"][2:], 330 + 2 * 108, 110, t, 0.45, ACCENT)
    return im

def counter(im, t, target, unit, y, dur):
    v = int(round(target * ease(t / dur)))
    f = font(BOLD, 210); d = ImageDraw.Draw(im)
    s = str(v); w = d.textlength(s, font=f)
    d.text(((W - w) / 2 + 5, y + 6), s, font=f, fill=(0, 0, 0, 170))
    d.text(((W - w) / 2, y), s, font=f, fill=ACCENT)
    f2 = font(REG, 64); w2 = d.textlength(unit, font=f2)
    d.text(((W - w2) / 2, y + 240), unit, font=f2, fill=WHITE)

def s_spin(t, L):
    im = BG.convert("RGBA")
    paste_c(im, GLOW, W / 2, 1360)
    paste_c(im, make_planet(230, t * 0.08), W / 2, 1360)
    # spin arrow
    d = ImageDraw.Draw(im)
    a0 = -200 + t * 25
    d.arc([W / 2 - 310, 1360 - 100, W / 2 + 310, 1360 + 100], a0, a0 + 120, fill=ACCENT, width=10)
    f = font(BOLD, 44); w = d.textlength(L["name"], font=f)
    d.text(((W - w) / 2, 1080), L["name"], font=f, fill=(255, 255, 255, 200))
    text_block(im, L["spin_t"], 250, 84, t)
    if t > 0.6: counter(im, t - 0.6, 243, L["spin_u"], 520, 2.6)
    return im

def s_orbit(t, L):
    im = BG.convert("RGBA"); d = ImageDraw.Draw(im)
    cx, cy, rx, ry = W / 2, 1330, 420, 170
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(255, 255, 255, 90), width=4)
    sun = glow(110, (255, 220, 120)); paste_c(im, sun, cx, cy)
    d.ellipse([cx - 80, cy - 80, cx + 80, cy + 80], fill=(255, 226, 140))
    ang = math.radians(100 + 300 * ease(t / 3.2))
    # trail
    for k in range(30):
        a2 = ang - math.radians(k * 3)
        x, y = cx + rx * math.cos(a2), cy + ry * math.sin(a2)
        r = 14 - k * 0.4
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 200, 87, int(150 - k * 5)))
    paste_c(im, make_planet(65, t * 0.05), cx + rx * math.cos(ang), cy + ry * math.sin(ang))
    text_block(im, L["orbit_t"], 250, 84, t)
    if t > 0.6: counter(im, t - 0.6, 225, L["orbit_u"], 520, 2.6)
    return im

def s_cmp(t, L):
    im = BG.convert("RGBA"); d = ImageDraw.Draw(im)
    text_block(im, L["cmp_t"], 330, 70, t)
    x0, maxw = 110, 860
    for i, (lab, val, col) in enumerate([(L["cmp_a"], 243, ACCENT), (L["cmp_b"], 225, (120, 190, 255))]):
        y = 820 + i * 380
        a = ease((t - 0.5 - i * 0.4) / 1.2)
        if a <= 0: continue
        d.text((x0, y), lab, font=font(REG, 54), fill=WHITE)
        bw = int(maxw * val / 243 * a)
        d.rounded_rectangle([x0, y + 90, x0 + max(bw, 30), y + 210], 24, fill=col)
        s = str(int(val * a)); f = font(BOLD, 72)
        d.text((x0 + max(bw, 30) - d.textlength(s, font=f) - 25, y + 110), s, font=f, fill=(20, 15, 40))
    if t > 2.8:
        text_block(im, ["243 > 225"], 1430, 130, t, 2.8, ACCENT)
    return im

def s_bonus(t, L):
    im = BG.convert("RGBA"); d = ImageDraw.Draw(im)
    cy = 900
    # horizon + rising sun on the left (west)
    s_y = cy + 220 - 200 * ease(t / 3)
    paste_c(im, glow(90, (255, 200, 100)), 300, s_y)
    d.ellipse([300 - 70, s_y - 70, 300 + 70, s_y + 70], fill=(255, 220, 130))
    d.rectangle([0, cy + 200, W, cy + 440], fill=(70, 35, 25))
    d.line([(0, cy + 200), (W, cy + 200)], fill=(255, 170, 90), width=6)
    lab = "W" if L is T["en"] else "З"
    lab2 = "E" if L is T["en"] else "В"
    f = font(BOLD, 70)
    d.text((110, cy + 250), "← " + lab, font=f, fill=ACCENT)
    w = d.textlength(lab2 + " →", font=f); d.text((W - 110 - w, cy + 250), lab2 + " →", font=f, fill=(255, 255, 255, 160))
    text_block(im, L["bonus_t"], 260, 88, t)
    text_block(im, L["bonus_b"], 1360, 80, t, 1.0, ACCENT)
    return im

def s_cta(t, L):
    im = BG.convert("RGBA")
    paste_c(im, GLOW, W / 2, 1400, 0.7)
    paste_c(im, make_planet(200, 1 + t * 0.05), W / 2, 1400)
    text_block(im, L["cta"][:1], 420, 96, t)
    text_block(im, L["cta"][1:], 420 + 125, 110, t, 0.3, ACCENT, step=130)
    return im

SCENES = [(s_hook, 3.0), (s_spin, 4.5), (s_orbit, 4.5), (s_cmp, 4.5), (s_bonus, 4.5), (s_cta, 3.0)]

def fade(im, t, dur):
    k = min(1.0, t / 0.25, (dur - t) / 0.25)
    if k >= 1: return im.convert("RGB")
    blk = Image.new("RGBA", im.size, (0, 0, 0, int(255 * (1 - max(0, k)))))
    return Image.alpha_composite(im, blk).convert("RGB")

def render(lang, outdir):
    L = T[lang]; files = []
    for i, (fn, dur) in enumerate(SCENES):
        out = f"{outdir}/{lang}_s{i}.mp4"; tmp = out + ".tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19",
            "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        for k in range(int(dur * FPS)):
            t = k / FPS
            p.stdin.write(fade(fn(t, L), t, dur).tobytes())
        p.stdin.close()
        if p.wait() == 0: os.replace(tmp, out)
        files.append(out); print("done", out, flush=True)
    return files

if __name__ == "__main__":
    mode, lang, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    if mode == "frames":
        L = T[lang]
        for i, (fn, dur) in enumerate(SCENES):
            fn(dur * 0.85, L).convert("RGB").save(f"{outdir}/{lang}_preview{i}.jpg", quality=85)
    else:
        render(lang, outdir)
