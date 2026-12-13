#!/usr/bin/env python3
"""Generic chess Short renderer (2D, Chess.com look) driven by WORKDIR/cfg.json — built from chess_legal.py (Dec 2026).
cfg: names/subs/avatars/hero, header, hook (position after ply, glow square, arrows, plate), per-ply plan (d, voice, cap,
arrows), tally of pieces given away (side), optional TEACH scene (position, green arrow, red cross, caption), end card.
Usage: python3 chess_story.py WORKDIR   (WORKDIR has moves.json with Stockfish classes + cfg.json)
PREVIEW=1 renders a few stills only."""
import os, sys, json, math, subprocess
import numpy as np, cv2, cairocffi as cairo, cairosvg, chess, chess.svg

W, H, FPS = 1080, 1920, 30
WD = sys.argv[1]
MOVES = json.load(open(os.path.join(WD, "moves.json")))
PREVIEW = os.environ.get("PREVIEW")

# ---------- layout ----------
SQ = 98; BX, BY = 84, 470; BS = SQ * 8           # board 784 px — kept inside the Shorts safe zone (right rail x>900, bottom UI y>1520)
BARX, BARW = 40, 34                                  # engine bar
LIGHT, DARK = (0xEB/255, 0xEC/255, 0xD0/255), (0x77/255, 0x95/255, 0x56/255)
HL = (0.96, 0.96, 0.41, 0.55)
GOLD = (1.0, 0.80, 0.35); TEAL = (0.11, 0.67, 0.65); RED = (0.86, 0.22, 0.20)
FONT = "Montserrat"

# ---------- timeline ----------
# per-ply duration, plus optional pause info
CFG = json.load(open(os.path.join(WD, "cfg.json")))
LANG = CFG.get("lang", "ru")
CLS_EN = {"brilliant": "Brilliant", "great": "Great", "best": "Best", "excellent": "Excellent", "good": "Good", "book": "Book",
          "inaccuracy": "Inaccuracy", "mistake": "Mistake", "blunder": "Blunder", "miss": "Miss"}
N = len(MOVES)
plan = {i: dict(d=CFG.get("default_d", 0.34)) for i in range(1, N + 1)}
for a, b, d in CFG.get("ranges", []):
    for i in range(a, b + 1): plan[i]["d"] = d
for k, v in CFG["plan"].items():
    v = dict(v)
    if "arrows" in v: v["arrows"] = [tuple(x) for x in v["arrows"]]
    plan[int(k)].update(v)
INTRO = CFG.get("intro", 3.2); TEACH = CFG["teach"]["d"] if CFG.get("teach") else 0.0; END = CFG["end"].get("d", 4.9)
t = INTRO; starts = {}
for i in range(1, N + 1): starts[i] = t; t += plan[i]["d"]
END0 = t; TOTAL = END0 + TEACH + END
LOST = {int(k): v for k, v in CFG.get("lost", {}).items()}   # pieces given away by the hero
LOST_TOP = CFG.get("lost_side", "bot") == "top"

# ---------- assets ----------
def svg_piece(sym, size):
    png = cairosvg.svg2png(bytestring=chess.svg.piece(chess.Piece.from_symbol(sym)).encode(), output_width=size, output_height=size)
    arr = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
    return arr
def to_surface(bgra):
    a = np.ascontiguousarray(bgra.astype(np.float32))
    al = a[..., 3:4] / 255.0; a[..., :3] *= al                 # premultiply
    a = np.ascontiguousarray(a.astype(np.uint8))
    s = cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, a.shape[1], a.shape[0], a.shape[1] * 4)
    s._keep = a; return s
PIECES = {s: to_surface(svg_piece(s, SQ)) for s in "PNBRQKpnbrqk"}
ICONS = {s: to_surface(svg_piece(s, 64)) for s in "PNBRQpnbrq"}
def load_portrait(name, w, h):
    im = cv2.imread(os.path.join(WD, name), cv2.IMREAD_UNCHANGED); return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)

def sqxy(sq):
    f, r = chess.square_file(sq), chess.square_rank(sq)
    return BX + f * SQ, BY + (7 - r) * SQ
def center(name):
    x, y = sqxy(chess.parse_square(name)); return x + SQ / 2, y + SQ / 2

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def back(x):
    x = min(max(x, 0.0), 1.0); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def text(cr, s, x, y, size, rgb=(1, 1, 1), anchor="c", weight=cairo.FONT_WEIGHT_BOLD, alpha=1.0):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); cr.set_font_size(size)
    e = cr.text_extents(s); w = e[4]
    xx = x - w / 2 if anchor == "c" else (x - w if anchor == "r" else x)
    cr.move_to(xx, y); cr.set_source_rgba(*rgb, alpha); cr.show_text(s); return w
def text_w(cr, s, size):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size); return cr.text_extents(s)[4]
def rrect(cr, x, y, w, h, r):
    cr.new_sub_path(); cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); cr.close_path()

def glow_text_layer(lines):
    """lines: list of (string, x, y, size, rgb). Returns BGRA numpy with soft glow (drawn once)."""
    arr = np.zeros((H, W, 4), np.uint8)
    s = cairo.ImageSurface.create_for_data(memoryview(arr.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); cr = cairo.Context(s)
    for (st, x, y, size, rgb) in lines: text(cr, st, x, y, size, rgb)
    s.flush()
    small = cv2.resize(arr, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(small, (0, 0), 6); g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    out = cv2.add(cv2.addWeighted(g, 1.6, g, 0, 0), arr); return out

def over(dst, src):  # premultiplied BGRA over BGR(A)
    a = src[..., 3:4].astype(np.uint16)
    dst[..., :3] = ((dst[..., :3].astype(np.uint16) * (255 - a)) // 255 + src[..., :3]).clip(0, 255).astype(np.uint8)

# ---------- static backgrounds ----------
def vignette_bg(c1=(16, 14, 12), c2=(4, 4, 5)):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / H) ** 2) * 1.9
    d = np.clip(d, 0, 1)[..., None]
    bg = (np.array(c1) * (1 - d) + np.array(c2) * d).astype(np.uint8)
    return np.dstack([bg, np.full((H, W), 255, np.uint8)])

def circle_portrait(img, d):
    im = cv2.resize(img, (d, int(d * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA)
    off = int(im.shape[0] * 0.10); im = im[off:off + d]
    m = np.zeros((d, d), np.float32); cv2.circle(m, (d // 2, d // 2), d // 2 - 3, 1, -1, cv2.LINE_AA)
    out = im.copy(); out[..., 3] = (m * 255).astype(np.uint8); out[..., :3] = (out[..., :3] * m[..., None]).astype(np.uint8)
    return out

def avatar(syms, d, ring_bgr, bg_rgb):
    """round avatar with chess-piece icons (no photos): premultiplied BGRA d x d."""
    arr = np.zeros((d, d, 4), np.uint8)
    s = cairo.ImageSurface.create_for_data(memoryview(arr.reshape(-1)), cairo.FORMAT_ARGB32, d, d, d * 4); cr = cairo.Context(s)
    g = cairo.RadialGradient(d * 0.4, d * 0.35, 2, d / 2, d / 2, d / 2)
    g.add_color_stop_rgb(0, *[min(1, c * 1.5) for c in bg_rgb]); g.add_color_stop_rgb(1, *bg_rgb)
    cr.arc(d / 2, d / 2, d / 2 - 2, 0, 2 * math.pi); cr.set_source(g); cr.fill()
    n = len(syms); sz = int(d * (0.78 if n == 1 else 0.58))
    for j, sym in enumerate(syms):
        ic = to_surface(svg_piece(sym, sz)); ox = d / 2 - sz / 2 + (j - (n - 1) / 2) * d * 0.27
        cr.set_source_surface(ic, ox, d / 2 - sz / 2 + (0 if n == 1 else d * 0.02)); cr.paint()
    s.flush(); return arr
NM = CFG["names"]
AV_W = avatar(NM.get("av_bot", "K"), 132, None, tuple(NM.get("av_bot_bg", (0.45, 0.36, 0.18))))
AV_B = avatar(NM.get("av_top", "k"), 132, None, tuple(NM.get("av_top_bg", (0.30, 0.31, 0.34))))
HERO_TOP = NM.get("hero", "bot") == "top"

TOP_Y, BOT_Y = 395, 1356   # rows: caption band 120-262 | tally 268-332 | top name | board 470-1254 | bottom name  # baseline of names
def game_static():
    bg = vignette_bg()
    # names with glow
    # anchor names left-aligned: re-render left aligned
    arr = np.zeros((H, W, 4), np.uint8)
    s = cairo.ImageSurface.create_for_data(memoryview(arr.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); cr = cairo.Context(s)
    ct, cb = (GOLD, (0.93, 0.93, 0.96)) if HERO_TOP else ((0.93, 0.93, 0.96), GOLD)
    text(cr, NM["top"], 222, TOP_Y, 62 if len(NM["top"]) < 13 else 50, ct, anchor="l")
    text(cr, NM["top_sub"], 224, TOP_Y + 46, 30, (0.75, 0.66, 0.45) if HERO_TOP else (0.6, 0.6, 0.64), anchor="l")
    text(cr, NM["bot"], 222, BOT_Y, 66 if len(NM["bot"]) < 13 else 52, cb, anchor="l")
    text(cr, NM["bot_sub"], 224, BOT_Y + 46, 30, (0.6, 0.6, 0.64) if HERO_TOP else (0.75, 0.66, 0.45), anchor="l")
    # board
    for f in range(8):
        for r in range(8):
            cr.rectangle(BX + f * SQ, BY + r * SQ, SQ, SQ); cr.set_source_rgb(*(LIGHT if (f + r) % 2 == 0 else DARK)); cr.fill()
    # coordinates (inside squares like chess.com)
    for i in range(8):
        col = DARK if i % 2 == 0 else LIGHT
        text(cr, str(8 - i), BX + 6, BY + i * SQ + 26, 22, DARK if i % 2 else LIGHT, anchor="l")
        text(cr, "abcdefgh"[i], BX + i * SQ + SQ - 8, BY + BS - 8, 22, LIGHT if i % 2 == 0 else DARK, anchor="r")
    # board frame shadow line
    cr.rectangle(BX - 2, BY - 2, BS + 4, BS + 4); cr.set_source_rgba(0, 0, 0, 0.6); cr.set_line_width(3); cr.stroke()
    s.flush()
    small = cv2.resize(arr, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(small, (0, 0), 5); g = cv2.resize(g, (W, H)); g[BY - 10:BY + BS + 10, BX - 10:BX + BS + 10] = 0
    over(bg, cv2.addWeighted(g, 0.9, g, 0, 0)); over(bg, arr)
    # portraits as circles with gold ring
    for c, y in ((AV_B, TOP_Y - 86), (AV_W, BOT_Y - 86)):
        x = 72
        cv2.circle(bg, (x + 66, y + 66), 70, (60, 170, 225), 4, cv2.LINE_AA)
        roi = bg[y:y + 132, x:x + 132]; over(roi, c)
    return bg

def intro_static():
    bg = vignette_bg((22, 18, 14), (4, 4, 5))
    return bg

# ---------- dynamic drawing ----------
def board_after(ply):
    b = chess.Board()
    for m in MOVES[:ply]: b.push_uci(m["uci"])
    return b
BOARDS = [board_after(i) for i in range(N + 1)]

def eval_frac(ev):
    if abs(ev) >= 9000: return 1.0 if ev > 0 else 0.0
    return 0.5 + 0.5 * math.tanh(ev / 450.0)
def eval_label(ev, white_to_move_done):
    if abs(ev) >= 9000:
        n = 10000 - abs(ev); return "M" + str(n) if n > 0 else "1-0"
    return f"{ev / 100:+.1f}".replace("+0.0", "0.0")

def arrow(cr, a, b, rgba=(1.0, 0.45, 0.1, 0.88), w=22, prog=1.0):
    (x1, y1), (x2, y2) = center(a), center(b)
    dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    L2 = L * prog; ex, ey = x1 + ux * L2, y1 + uy * L2
    head = 46
    cr.set_source_rgba(*rgba); cr.set_line_width(w); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x1 + ux * 20, y1 + uy * 20); cr.line_to(ex - ux * head * 0.8, ey - uy * head * 0.8); cr.stroke()
    px, py = -uy, ux
    cr.move_to(ex, ey); cr.line_to(ex - ux * head + px * head * 0.62, ey - uy * head + py * head * 0.62)
    cr.line_to(ex - ux * head - px * head * 0.62, ey - uy * head - py * head * 0.62); cr.close_path(); cr.fill()

CLS = {"brilliant": ((0.11, 0.67, 0.65), "!!", "Блестящий"), "great": ((0.36, 0.55, 0.86), "!", "Замечательный"),
       "best": ((0.50, 0.73, 0.25), "star", "Лучший"), "excellent": ((0.50, 0.73, 0.25), "thumb", "Отличный"),
       "good": ((0.55, 0.68, 0.50), "check", "Хороший"), "book": ((0.66, 0.53, 0.40), "book", "Теория"),
       "inaccuracy": ((0.95, 0.74, 0.22), "?!", "Неточность"), "mistake": ((0.90, 0.53, 0.22), "?", "Ошибка"),
       "blunder": ((0.79, 0.20, 0.19), "??", "Зевок")}
def glyph(cr, g, cx, cy, r):
    cr.set_source_rgb(1, 1, 1)
    if g == "star":
        cr.move_to(cx, cy - r * 0.62)
        for k in range(1, 10):
            a = -math.pi / 2 + k * math.pi / 5; rr = r * (0.62 if k % 2 == 0 else 0.26)
            cr.line_to(cx + rr * math.cos(a), cy + rr * math.sin(a))
        cr.close_path(); cr.fill()
    elif g == "check":
        cr.set_line_width(r * 0.2); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.move_to(cx - r * 0.4, cy + r * 0.02); cr.line_to(cx - r * 0.1, cy + r * 0.32); cr.line_to(cx + r * 0.42, cy - r * 0.3); cr.stroke()
    elif g == "thumb":
        rrect(cr, cx - r * 0.5, cy - r * 0.05, r * 0.22, r * 0.55, r * 0.06); cr.fill()
        cr.move_to(cx - r * 0.22, cy - r * 0.05); cr.line_to(cx - r * 0.02, cy - r * 0.55); cr.curve_to(cx + r * 0.12, cy - r * 0.62, cx + r * 0.2, cy - r * 0.45, cx + r * 0.12, cy - r * 0.15)
        cr.line_to(cx + r * 0.42, cy - r * 0.15); cr.curve_to(cx + r * 0.58, cy - r * 0.12, cx + r * 0.55, cy + r * 0.05, cx + r * 0.42, cy + r * 0.08)
        cr.line_to(cx + r * 0.38, cy + r * 0.45); cr.line_to(cx - r * 0.22, cy + r * 0.5); cr.close_path(); cr.fill()
    elif g == "book":
        cr.set_line_width(r * 0.12)
        for sgn in (-1, 1):
            cr.move_to(cx, cy - r * 0.3); cr.curve_to(cx + sgn * r * 0.2, cy - r * 0.42, cx + sgn * r * 0.4, cy - r * 0.42, cx + sgn * r * 0.5, cy - r * 0.34)
            cr.line_to(cx + sgn * r * 0.5, cy + r * 0.38); cr.curve_to(cx + sgn * r * 0.4, cy + r * 0.3, cx + sgn * r * 0.2, cy + r * 0.3, cx, cy + r * 0.42); cr.close_path(); cr.fill()
    else:
        text(cr, g, cx, cy + r * 0.34, r * (0.95 if len(g) == 1 else 0.82), (1, 1, 1))

def badge(cr, sqname, cls, s, big=1.0):
    x, y = sqxy(chess.parse_square(sqname)); col, g, _ = CLS[cls]
    r = 30 * s * big; cx, cy = x + SQ - 8, y + 8
    if r < 1: return
    cr.arc(cx + 2, cy + 3, r + 3, 0, 2 * math.pi); cr.set_source_rgba(0, 0, 0, 0.35); cr.fill()
    cr.arc(cx, cy, r + 3, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill()
    cr.arc(cx, cy, r, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
    glyph(cr, g, cx, cy, r)

def caption(cr, lines, s, y=200, cx=None, maxw=1000):
    if s <= 0: return
    a, b = lines; sz1, sz2 = 44, 64
    w = max(text_w(cr, a, sz1), text_w(cr, b, sz2)) + 70
    cx = W / 2 if cx is None else cx; sc = (0.85 + 0.15 * back(s)) * min(1.0, maxw / w)
    cr.save(); cr.translate(cx, y); cr.scale(sc, sc)
    rrect(cr, -w / 2, -80, w, 142, 34); cr.set_source_rgba(0.08, 0.08, 0.1, 0.92 * min(1, s * 2)); cr.fill_preserve()
    cr.set_source_rgba(*GOLD, 0.9 * min(1, s * 2)); cr.set_line_width(3); cr.stroke()
    text(cr, a, 0, -30, sz1, (0.85, 0.85, 0.88), alpha=min(1, s * 2))
    text(cr, b, 0, 42, sz2, GOLD, alpha=min(1, s * 2))
    cr.restore()

def find_king(b, color): return b.king(color)

GAME_BG = game_static()

def ply_at(tt):
    cur = 0
    for i in range(1, N + 1):
        if tt >= starts[i]: cur = i
    return cur

def draw_game(tt):
    img = GAME_BG.copy()
    s = cairo.ImageSurface.create_for_data(memoryview(img.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); cr = cairo.Context(s)
    p = ply_at(tt); tin = tt - starts[p] if p else tt - INTRO
    anim = min(0.18, plan[p]["d"] * 0.6) if p else 0.18
    k = ease(tin / anim) if p else 1.0
    b0, b1 = BOARDS[max(p - 1, 0)], BOARDS[p]
    # last move highlight
    if p:
        mv = chess.Move.from_uci(MOVES[p - 1]["uci"])
        for sq in (mv.from_square, mv.to_square):
            x, y = sqxy(sq); cr.rectangle(x, y, SQ, SQ); cr.set_source_rgba(*HL); cr.fill()
    # check / mate glow on king
    if p and b1.is_check():
        ks = b1.king(b1.turn); x, y = sqxy(ks)
        g = cairo.RadialGradient(x + SQ / 2, y + SQ / 2, 5, x + SQ / 2, y + SQ / 2, SQ * 0.75)
        g.add_color_stop_rgba(0, 1, 0.1, 0.1, 0.95); g.add_color_stop_rgba(1, 1, 0.1, 0.1, 0)
        cr.rectangle(x, y, SQ, SQ); cr.set_source(g); cr.fill()
    # pieces
    moving = None
    if p and k < 1:
        mv = chess.Move.from_uci(MOVES[p - 1]["uci"]); moving = mv
    base = b0 if (moving is not None) else b1
    rook_mv = None
    if moving is not None and b0.is_castling(moving):
        kside = b0.is_kingside_castling(moving); rk = chess.square_rank(moving.from_square)
        rook_mv = (chess.square(7 if kside else 0, rk), chess.square(5 if kside else 3, rk))
    for sq, pc in base.piece_map().items():
        if moving is not None and sq == moving.from_square: continue
        if rook_mv is not None and sq == rook_mv[0]: continue
        x, y = sqxy(sq); cr.set_source_surface(PIECES[pc.symbol()], x, y); cr.paint()
    if moving is not None:
        pc = b0.piece_at(moving.from_square); x0, y0 = sqxy(moving.from_square); x1, y1 = sqxy(moving.to_square)
        cr.set_source_surface(PIECES[pc.symbol()], x0 + (x1 - x0) * k, y0 + (y1 - y0) * k); cr.paint()
        if rook_mv is not None:
            pr = b0.piece_at(rook_mv[0]); x0, y0 = sqxy(rook_mv[0]); x1, y1 = sqxy(rook_mv[1])
            cr.set_source_surface(PIECES[pr.symbol()], x0 + (x1 - x0) * k, y0 + (y1 - y0) * k); cr.paint()
    # arrows / badge / caption for pauses
    pl = plan.get(p, {})
    if p and "arrows" in pl:
        for j, (a, bq) in enumerate(pl["arrows"]):
            pr = ease((tin - 0.35 - j * 0.45) / 0.35)
            if pr > 0: arrow(cr, a, bq, prog=pr)
    if p:
        to = chess.square_name(chess.Move.from_uci(MOVES[p - 1]["uci"]).to_square)
        big = 1.25 if "cap" in pl else 1.0
        badge(cr, to, MOVES[p - 1]["cls"], back((tin - anim * 0.7) / 0.14), big)
    if p and "cap" in pl:
        fade = 1.0 if tin < pl["d"] - 0.2 else max(0, (pl["d"] - tin) / 0.2)
        caption(cr, pl["cap"], min(ease((tin - 0.1) / 0.25), fade))
    # engine bar
    evs = [0] + [m["ev"] for m in MOVES]
    target = eval_frac(evs[p]); prev = eval_frac(evs[max(p - 1, 0)])
    fr = prev + (target - prev) * ease(tin / 0.35)
    cr.rectangle(BARX, BY, BARW, BS); cr.set_source_rgb(0.25, 0.24, 0.23); cr.fill()
    wh = BS * fr; cr.rectangle(BARX, BY + BS - wh, BARW, wh); cr.set_source_rgb(0.97, 0.97, 0.96); cr.fill()
    lab = eval_label(evs[p], True); white_adv = evs[p] >= 0
    text(cr, lab, BARX + BARW / 2, BY + BS - 12 if white_adv else BY + 26, 17 if len(lab) > 3 else 20,
         (0.15, 0.15, 0.15) if white_adv else (0.95, 0.95, 0.95))
    # move ticker (top-right, near top name)
    yy = None
    if p:
        san = MOVES[p - 1]["san"]; num = (p + 1) // 2
        ru = san.replace("K", "Кр").replace("Q", "Ф").replace("R", "Л").replace("B", "С").replace("N", "К") if LANG == "ru" else san
        lbl = f"{num}. {ru}" if p % 2 else f"{num}... {ru}"
        col, _, name = CLS[MOVES[p - 1]["cls"]]
        if LANG != "ru": name = CLS_EN.get(MOVES[p - 1]["cls"], name)
        yy = TOP_Y + 46 if p % 2 == 0 else BOT_Y + 46
        if p % 2 == 0 and "cap" in pl: yy = None
    if p and yy is not None:
        sub = NM["top_sub"] if p % 2 == 0 else NM["bot_sub"]; sub_end = 224 + text_w(cr, sub, 30) + 26
        fs = 34
        while fs > 22 and text_w(cr, name, fs) + 10 + text_w(cr, lbl + "  ·", fs) > BX + BS - sub_end: fs -= 2
        wl = text(cr, name, BX + BS, yy, fs, col, anchor="r")
        text(cr, lbl + "  ·", BX + BS - wl - 10, yy, fs, (1, 1, 1) if p % 2 == 0 else GOLD, anchor="r")
    # given-away tally under Anderssen
    lost = [v for kk, v in LOST.items() if kk <= p]
    if lost:
        x = BX + BS; y = (TOP_Y - 95) if LOST_TOP else (BOT_Y + 104)
        for j, sym in enumerate(reversed(lost)):
            kk = sorted(kk for kk in LOST if kk <= p)[len(lost) - 1 - j]
            sc = back((tt - starts[kk] - 0.1) / 0.35)
            if sc < 0.02: continue
            cx = x - 34 - j * 62
            cr.save(); cr.translate(cx, y); cr.scale(sc, sc)
            if sym.islower(): cr.arc(0, 0, 30, 0, 2 * math.pi); cr.set_source_rgba(0.86, 0.86, 0.9, 0.9); cr.fill()
            cr.set_source_surface(ICONS[sym], -32, -32); cr.paint(); cr.restore()
        text(cr, "ОТДАЛ:" if LANG == "ru" else "GAVE UP:", x - 34 - len(lost) * 62 - 8, y + 12, 28, (0.9, 0.45, 0.4), anchor="r")
    s.flush(); return img

def plate(cr, l1, l2, y, sc=1.0, a=1.0, s1=64, s2=76, col2=GOLD):
    w = max(text_w(cr, l1, s1), text_w(cr, l2, s2)) + 90
    lim = 800 if y > 860 else 1000; sc = sc * min(1.0, lim / w)
    cr.save(); cr.translate(470 if y > 860 else W / 2, y); cr.scale(sc, sc)
    rrect(cr, -w / 2, -110, w, 240, 36); cr.set_source_rgba(0.05, 0.05, 0.06, 0.9 * a); cr.fill_preserve()
    cr.set_source_rgba(*col2, 0.95 * a); cr.set_line_width(4); cr.stroke()
    text(cr, l1, 0, -18, s1, (1, 1, 1), alpha=a); text(cr, l2, 0, 82, s2, col2, alpha=a)
    cr.restore()

def header(cr, a=1.0):
    text(cr, CFG["header"][0], W / 2, 150, 60 if len(CFG["header"][0]) < 20 else 48, GOLD, alpha=a)
    text(cr, CFG["header"][1], W / 2, 198, 34, (0.75, 0.73, 0.70), alpha=a)

ARC = {"orange": (1.0, 0.45, 0.1, 0.92), "red": (0.85, 0.15, 0.12, 0.8), "green": (0.35, 0.78, 0.30, 0.92), "blue": (0.3, 0.6, 1.0, 0.9)}
HK = CFG["hook"]
def draw_intro(tt):
    """hook: a key position (puzzle) or the final one (flash-forward) + plate; then a rewind flash to move 1."""
    img = draw_game(starts[HK["ply"] + 1] - 0.001 if HK["ply"] < N else END0 - 0.001)
    s = cairo.ImageSurface.create_for_data(memoryview(img.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); cr = cairo.Context(s)
    if HK.get("glow"):
        sq = chess.parse_square(HK["glow"]); x, y = sqxy(sq); pc = BOARDS[HK["ply"]].piece_at(sq)
        pulse = 0.7 + 0.3 * math.sin(tt * 8); c = HK.get("glow_rgb", (1, 0.75, 0.2))
        gr = cairo.RadialGradient(x + SQ / 2, y + SQ / 2, 5, x + SQ / 2, y + SQ / 2, SQ * 0.95)
        gr.add_color_stop_rgba(0, *c, 0.85 * pulse); gr.add_color_stop_rgba(1, *c, 0)
        cr.rectangle(x - SQ, y - SQ, SQ * 3, SQ * 3); cr.set_source(gr); cr.fill()
        if pc: cr.set_source_surface(PIECES[pc.symbol()], x, y); cr.paint()
    for a_, b_, c_ in HK.get("arrows", []): arrow(cr, a_, b_, rgba=ARC[c_], prog=1.0, w=22 if c_ != "red" else 15)
    header(cr)
    plate(cr, HK["plate"][0], HK["plate"][1], BY + BS * HK.get("plate_y", 0.22), 1.0 + 0.03 * math.sin(tt * 3))
    s.flush()
    if tt > INTRO - 0.45:
        f = ease((tt - (INTRO - 0.45)) / 0.45); g2 = draw_game(INTRO).copy()
        s2 = cairo.ImageSurface.create_for_data(memoryview(g2.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); header(cairo.Context(s2)); s2.flush()
        img = cv2.addWeighted(img, 1 - f, g2, f, 0)
        if f < 0.6:
            wf = int(255 * 0.35 * math.sin(f / 0.6 * math.pi)); img = cv2.add(img, np.full_like(img, wf))
    return img

TEACH_BG = None
def draw_teach(tt):
    global TEACH_BG
    T = CFG["teach"]; k = ease(tt / 0.35)
    if TEACH_BG is None: TEACH_BG = draw_game(starts[T["ply"] + 1] - 0.001)
    img = TEACH_BG.copy()
    s = cairo.ImageSurface.create_for_data(memoryview(img.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); cr = cairo.Context(s)
    text(cr, T.get("title", "КАК НЕ ПОПАСТЬСЯ"), W / 2, 160, 60, (0.45, 0.85, 0.45), alpha=k)
    if T.get("cross"):
        xx = ease((tt - 0.3) / 0.3)
        if xx > 0:
            (x1, y1), (x2, y2) = center(T["cross"][0]), center(T["cross"][1])
            cr.set_source_rgba(0.9, 0.15, 0.12, 0.8 * xx); cr.set_line_width(10); cr.set_dash([18, 12]); cr.move_to(x1, y1); cr.line_to(x2, y2); cr.stroke(); cr.set_dash([])
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2; r = 40
            cr.set_line_width(14); cr.move_to(mx - r, my - r); cr.line_to(mx + r, my + r); cr.move_to(mx + r, my - r); cr.line_to(mx - r, my + r); cr.stroke()
    pr = ease((tt - 0.7) / 0.4)
    if pr > 0: arrow(cr, T["arrow"][0], T["arrow"][1], rgba=ARC["green"], prog=pr)
    p2 = back((tt - 1.1) / 0.4)
    if p2 > 0.02: caption(cr, T["cap"], min(1.0, p2), y=BY + BS * T.get("cap_y", 0.84), cx=470, maxw=780)
    s.flush()
    if tt < 0.35:
        base = draw_game(END0 - 0.001); img = cv2.addWeighted(base, 1 - k, img, k, 0)
    return img

def draw_end(tt):
    E = CFG["end"]; base = draw_game(END0 - 0.001)
    k = ease(tt / 0.4)
    dark = (base.astype(np.float32) * (1 - 0.84 * k)).astype(np.uint8)
    s = cairo.ImageSurface.create_for_data(memoryview(dark.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); cr = cairo.Context(s)
    text(cr, E["title"], W / 2, 560, 74 if len(E["title"]) < 17 else 58, GOLD, alpha=k)
    text(cr, E["line1"], W / 2, 690, min(50, int(1750 / max(1, len(E["line1"])))), (1, 1, 1), alpha=k)
    icons = E.get("icons", "")
    for j, sym in enumerate(icons):
        sc = back((tt - 0.3 - j * 0.15) / 0.35)
        if sc > 0.02:
            cr.save(); cr.translate(W / 2 + (j - (len(icons) - 1) / 2) * 150, 820); cr.scale(1.9 * sc, 1.9 * sc)
            if sym.islower(): cr.arc(0, 0, 31, 0, 2 * math.pi); cr.set_source_rgba(0.86, 0.86, 0.9, 0.92); cr.fill()
            cr.set_source_surface(ICONS[sym], -32, -32); cr.paint(); cr.restore()
    y2 = 1000 if icons else 800
    CX = 470 if y2 > 900 else W / 2
    def fit(txt, sz, maxw): return min(sz, sz * maxw / max(1, text_w(cr, txt, sz)))
    text(cr, E["line2"], CX, y2, fit(E["line2"], min(48, int(1750 / max(1, len(E["line2"])))), 800), (1, 1, 1), alpha=ease((tt - 0.7) / 0.4))
    if E.get("line3"): text(cr, E["line3"], CX, y2 + 70, fit(E["line3"], min(40, int(1650 / len(E["line3"]))), 800), (0.8, 0.8, 0.85), alpha=ease((tt - 0.9) / 0.4))
    q = back((tt - 1.1) / 0.4)
    if q > 0.02:
        qs = min(1.0, 720 / max(text_w(cr, E["q1"], 46), text_w(cr, E["q2"], 56)))
        cr.save(); cr.translate(470, 1190); cr.scale(q, q)
        rrect(cr, -400, -70, 800, 150, 34); cr.set_source_rgba(0.08, 0.08, 0.1, 0.95); cr.fill_preserve()
        cr.set_source_rgba(*GOLD, 0.9); cr.set_line_width(3); cr.stroke()
        text(cr, E["q1"], 0, -12, 46 * qs, (0.85, 0.85, 0.88)); text(cr, E["q2"], 0, 52, 56 * qs, GOLD)
        cr.restore()
    sb = back((tt - 2.6) / 0.4)
    if sb > 0.02:
        cr.save(); cr.translate(470, 1350); cr.scale(sb, sb)
        rrect(cr, -250, -42, 500, 84, 42); cr.set_source_rgb(0.80, 0.12, 0.10); cr.fill()
        text(cr, "ПОДПИШИСЬ" if LANG == "ru" else "SUBSCRIBE", 0, 14, 40, (1, 1, 1)); cr.restore()
    s.flush(); return dark

def frame(tt):
    if tt < INTRO: return draw_intro(tt)
    if tt < END0: return draw_game(tt)
    if TEACH and tt < END0 + TEACH: return draw_teach(tt - END0)
    return draw_end(tt - END0 - TEACH)

if __name__ == "__main__":
    out = os.path.join(WD, "out"); os.makedirs(out, exist_ok=True)
    json.dump(dict(INTRO=INTRO, END0=END0, TEACH=TEACH, TOTAL=TOTAL, starts=starts, plan={k: v for k, v in plan.items()}),
              open(os.path.join(out, "timeline.json"), "w"), ensure_ascii=False, default=str)
    if PREVIEW:
        ts = [float(x) for x in PREVIEW.split(",")] if "," in PREVIEW else [0.0, INTRO - 0.2] + [starts[int(k)] + 1.0 for k in CFG.get("preview_plies", [])] + ([END0 + 2.5] if TEACH else []) + [END0 + TEACH + 3.5]
        ims = [cv2.resize(frame(x)[..., :3], (360, 640), interpolation=cv2.INTER_AREA) for x in ts]
        cv2.imwrite(os.path.join(out, "preview.jpg"), np.hstack(ims)); print("preview", ts); sys.exit()
    n = int(round(TOTAL * FPS))
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", os.path.join(out, "video.mp4")], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
        if i % 150 == 0: print("frames", i, "/", n, flush=True)
    p.stdin.close(); p.wait(); print("done", TOTAL)
