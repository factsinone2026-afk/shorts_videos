"""Champion's Move branding v2: ray-marched 3D emblem (render3d/scene.c) + text."""
import numpy as np, cv2, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFilter
OUT = "../branding/chess_en/"; R = "/home/claude/render3d/"
GOLD = (255, 204, 89)
av = Image.open(R + "av.ppm").convert("RGB").resize((800, 800), Image.LANCZOS); av.save(OUT + "avatar_800.png")
wm = Image.open(R + "av.ppm").convert("RGB").resize((150, 150), Image.LANCZOS)
m = Image.new("L", (600, 600), 0); ImageDraw.Draw(m).ellipse([4, 4, 595, 595], fill=255); m = m.resize((150, 150), Image.LANCZOS)
wmr = Image.new("RGBA", (150, 150)); wmr.paste(wm, (0, 0), m); wmr.save(OUT + "watermark_150.png")
# banner: full 3D render as background, text on the right inside the safe area (507..2053 x 508..931)
W, H = 2560, 1440
bgimg = Image.open(R + "banbg.ppm").convert("RGB")
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(s)
def txt(x, y, t, size, col, bold=1):
    cr.select_font_face("Montserrat", 0, bold); cr.set_font_size(size); cr.move_to(x, y); cr.set_source_rgba(*[c / 255 for c in col], 1); cr.show_text(t)
    return cr.text_extents(t)[4]
tx = 1140
w1 = txt(tx, 700, "CHAMPION'S MOVE", 86, GOLD)
txt(tx + 3, 765, "Legendary games. Brilliant moves.", 40, (240, 240, 240), 0)
txt(tx + 3, 822, "EVERY MOVE EXPLAINED · NEW SHORTS DAILY", 28, (190, 186, 178))
print("title right edge", tx + w1)
s.flush()
over = Image.frombuffer("RGBA", (W, H), bytes(s.get_data()), "raw", "BGRA", 0, 1)
bgimg.paste(over, (0, 0), over); bgimg.save(OUT + "banner_2560x1440.png")
