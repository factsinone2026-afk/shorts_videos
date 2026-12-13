"""Branding for the English chess channel "Champion's Move": a pawn looks in a mirror and sees a queen."""
import os, math, random, numpy as np, cv2, cairocffi as cairo, cairosvg, chess, chess.svg
GOLD = (1.0, 0.80, 0.35); OUT = "../branding/chess_en/"; os.makedirs(OUT, exist_ok=True)
def piece(sym, size, tint=None):
    png = cairosvg.svg2png(bytestring=chess.svg.piece(chess.Piece.from_symbol(sym)).encode(), output_width=size, output_height=size)
    a = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32)
    if tint:  # light parts -> gold, outlines -> dark gold
        lum = a[..., :3].mean(2, keepdims=True) / 255
        hi = np.array(tint[::-1]) * 255; lo = np.array([20, 60, 110], np.float32)
        a[..., :3] = lo + (hi - lo) * lum
    al = a[..., 3:4] / 255; a[..., :3] *= al
    a = np.ascontiguousarray(a.astype(np.uint8))
    s = cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, size, size, size * 4); s._k = a; return s
def bg(cr, w, h):
    g = cairo.LinearGradient(0, 0, 0, h); g.add_color_stop_rgb(0, 0.07, 0.065, 0.06); g.add_color_stop_rgb(1, 0.015, 0.015, 0.02)
    cr.set_source(g); cr.paint()
    r = cairo.RadialGradient(w / 2, h / 2, 0, w / 2, h / 2, max(w, h) * 0.5); r.add_color_stop_rgba(0, *GOLD, 0.16); r.add_color_stop_rgba(1, *GOLD, 0)
    cr.set_source(r); cr.paint()
def checker_floor(cr, cx, y, wdt, rows=3, cols=10, a=0.22):
    for i in range(rows):
        for j in range(cols):
            if (i + j) % 2: continue
            y0 = y + i * 18 * (1 + i * 0.4); y1 = y + (i + 1) * 18 * (1 + (i + 1) * 0.4)
            sc0 = 1 + i * 0.25; sc1 = 1 + (i + 1) * 0.25; cw = wdt / cols
            x0a = cx + (j - cols / 2) * cw * sc0; x0b = x0a + cw * sc0; x1a = cx + (j - cols / 2) * cw * sc1; x1b = x1a + cw * sc1
            cr.move_to(x0a, y0); cr.line_to(x0b, y0); cr.line_to(x1b, y1); cr.line_to(x1a, y1); cr.close_path()
            cr.set_source_rgba(0.47, 0.58, 0.34, a * (1 - i / rows)); cr.fill()
def emblem(cr, cx, cy, S):
    """pawn (left) + oval gold mirror (right) with a golden queen inside. S = overall height."""
    mx, my, mw, mh = cx + S * 0.16, cy - S * 0.10, S * 0.22, S * 0.31
    # mirror stand
    cr.set_source_rgb(*[c * 0.75 for c in GOLD]); cr.set_line_width(S * 0.025)
    cr.move_to(mx, my + mh); cr.line_to(mx, cy + S * 0.42); cr.stroke()
    cr.move_to(mx - S * 0.10, cy + S * 0.42); cr.line_to(mx + S * 0.10, cy + S * 0.42); cr.stroke()
    # glass
    cr.save(); cr.translate(mx, my); cr.scale(mw, mh); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()
    g = cairo.LinearGradient(mx - mw, my - mh, mx + mw, my + mh); g.add_color_stop_rgb(0, 0.22, 0.24, 0.30); g.add_color_stop_rgb(1, 0.06, 0.07, 0.10)
    cr.set_source(g); cr.fill_preserve(); cr.save(); cr.clip()
    q = piece("Q", int(S * 0.40), GOLD); cr.set_source_surface(q, mx - S * 0.20, my - S * 0.21); cr.paint_with_alpha(0.96)
    cr.set_source_rgba(1, 1, 1, 0.10); cr.move_to(mx - mw, my - mh * 0.2); cr.line_to(mx - mw * 0.2, my - mh); cr.line_to(mx + mw * 0.1, my - mh); cr.line_to(mx - mw, my + mh * 0.15); cr.close_path(); cr.fill()
    cr.restore()
    cr.save(); cr.translate(mx, my); cr.scale(mw, mh); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgb(*GOLD); cr.set_line_width(S * 0.025); cr.stroke()
    # pawn looking at the mirror
    p = piece("P", int(S * 0.44)); cr.set_source_surface(p, cx - S * 0.46, cy + S * 0.42 - S * 0.44 + S * 0.03); cr.paint()
def text(cr, x, y, s, size, col, bold=1, a=1, anchor="c"):
    cr.select_font_face("Montserrat", 0, bold); cr.set_font_size(size); e = cr.text_extents(s)
    cr.move_to(x - (e[4] / 2 if anchor == "c" else 0), y); cr.set_source_rgba(*col, a); cr.show_text(s); return e[4]
def png(w, h, fn, draw, fmt=cairo.FORMAT_RGB24):
    s = cairo.ImageSurface(fmt, w, h); cr = cairo.Context(s); draw(cr, w, h); s.write_to_png(OUT + fn)
def avatar(cr, w, h):
    bg(cr, w, h); emblem(cr, 415, 400, 640)
png(800, 800, "avatar_800.png", avatar)
png(150, 150, "watermark_150.png", lambda cr, w, h: emblem(cr, 80, 75, 165), cairo.FORMAT_ARGB32)
def banner(cr, w, h):
    bg(cr, w, h)
    rnd = random.Random(5); syms = "NBRKnbrk"
    for i in range(16):
        x = rnd.uniform(60, w - 60); y = rnd.uniform(400, 1040)
        if 470 < x < 2090 and 470 < y < 970: continue
        sp = piece(syms[i % 8], int(rnd.uniform(70, 120))); cr.set_source_surface(sp, x, y); cr.paint_with_alpha(rnd.uniform(0.10, 0.2))
    cr.select_font_face("Montserrat", 0, 1); cr.set_font_size(104); tw = cr.text_extents("CHAMPION'S MOVE")[4]
    S = 400; gap = 50; x0 = 1280 - (S * 0.84 + gap + tw) / 2
    emblem(cr, x0 + S * 0.46, 710, S)
    tx = x0 + S * 0.84 + gap
    text(cr, tx, 700, "CHAMPION'S MOVE", 104, GOLD, anchor="l")
    text(cr, tx + 4, 772, "Legendary games. Brilliant moves.", 46, (1, 1, 1), bold=0, anchor="l")
    text(cr, tx + 4, 838, "EVERY MOVE EXPLAINED · NEW SHORTS DAILY", 32, (0.75, 0.73, 0.70), anchor="l")
png(2560, 1440, "banner_2560x1440.png", banner)
