import math, cairocffi as cairo, random
YEL=(1,210/255,63/255); DARK=(0.08,0.07,0.15)
def bgfill(cr,w,h):
    g=cairo.LinearGradient(0,0,0,h); g.add_color_stop_rgb(0,0.06,0.07,0.20); g.add_color_stop_rgb(1,0.03,0.02,0.08)
    cr.set_source(g); cr.paint()
    r=cairo.RadialGradient(w*0.5,h*0.5,0,w*0.5,h*0.5,max(w,h)*0.55); r.add_color_stop_rgba(0,0.35,0.25,0.9,0.35); r.add_color_stop_rgba(1,0.35,0.25,0.9,0)
    cr.set_source(r); cr.paint()
    rnd=random.Random(3)
    for _ in range(int(w*h/9000)):
        cr.arc(rnd.uniform(0,w),rnd.uniform(0,h),rnd.uniform(0.6,2.2),0,7); cr.set_source_rgba(1,1,1,rnd.uniform(0.15,0.5)); cr.fill()
def qmark(cr,x,y,R,ring=True):
    if ring:
        cr.arc(x,y,R*1.12,0,7); cr.set_source_rgba(*YEL,0.25); cr.fill()
    cr.arc(x,y,R,0,7); cr.set_source_rgb(*YEL); cr.fill()
    cr.select_font_face("Montserrat",0,1); cr.set_font_size(R*1.3); e=cr.text_extents("?")
    cr.move_to(x-e[4]/2+R*0.026,y+R*0.457); cr.set_source_rgb(*DARK); cr.show_text("?")
def text(cr,x,y,s,size,col,bold=1,center=True,a=1):
    cr.select_font_face("Montserrat",0,bold); cr.set_font_size(size); e=cr.text_extents(s)
    cr.move_to(x-(e[4]/2 if center else 0),y); cr.set_source_rgba(*col,a); cr.show_text(s); return e[4]
def icon(cr,kind,x,y,s,a=0.55):
    cr.new_path(); cr.save(); cr.translate(x,y); cr.set_line_width(s*0.09); cr.set_source_rgba(*YEL,a); cr.set_line_cap(1); cr.set_line_join(1)
    if kind=="phone":
        cr.rectangle(-s*0.32,-s*0.55,s*0.64,s*1.1); cr.stroke(); cr.move_to(-s*0.08,s*0.42); cr.line_to(s*0.08,s*0.42); cr.stroke()
    elif kind=="snow":
        for i in range(3):
            ang=i*math.pi/3; cr.move_to(math.cos(ang)*s*0.5,math.sin(ang)*s*0.5); cr.line_to(-math.cos(ang)*s*0.5,-math.sin(ang)*s*0.5); cr.stroke()
    elif kind=="clock":
        cr.arc(0,0,s*0.5,0,7); cr.stroke(); cr.move_to(0,0); cr.line_to(0,-s*0.3); cr.move_to(0,0); cr.line_to(s*0.22,s*0.1); cr.stroke()
    elif kind=="moon":
        cr.arc(0,0,s*0.5,0,7); cr.arc_negative(s*0.25,-s*0.12,s*0.42,7,0); cr.set_fill_rule(1); cr.fill()
    elif kind=="bolt":
        for px,py in [(0.1,-0.55),(-0.25,0.05),(0.05,0.05),(-0.1,0.55),(0.3,-0.1),(0,-0.1)]: cr.line_to(px*s,py*s)
        cr.close_path(); cr.stroke()
    elif kind=="zzz":
        cr.select_font_face("Montserrat",0,1)
        for i,(dx,dy,fs) in enumerate([(-0.4,0.4,0.6),(0,0,0.45),(0.3,-0.35,0.32)]):
            cr.set_font_size(s*fs); cr.move_to(dx*s,dy*s); cr.show_text("Z")
    cr.restore()
def png(w,h,fn,draw):
    s=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h); cr=cairo.Context(s); draw(cr,w,h); s.write_to_png(fn)
import os
RU = os.environ.get("LANG_") == "ru"
OUT = "../branding/whatif_ru/" if RU else "../branding/whatif/"
os.makedirs(OUT, exist_ok=True)
T = dict(av=("ЧТО ЕСЛИ", 92) if RU else ("WHAT IF", 104), title="А ЧТО ЕСЛИ" if RU else "WHAT IF DAILY",
         sub="Обычные вещи. Честные ответы." if RU else "Everyday things. Real answers.",
         foot="НОВЫЙ РОЛИК КАЖДЫЙ ДЕНЬ" if RU else "NEW SHORT EVERY DAY")
# avatar 800x800
def avatar(cr,w,h):
    bgfill(cr,w,h); qmark(cr,400,320,185)
    text(cr,400,610,T["av"][0],T["av"][1],(1,1,1))
png(800,800,OUT+"avatar_800.png",avatar)
# watermark 150x150 (transparent)
s=cairo.ImageSurface(cairo.FORMAT_ARGB32,150,150); cr=cairo.Context(s); qmark(cr,75,75,68,ring=False); s.write_to_png(OUT+"watermark_150.png")
# banner 2560x1440, safe 1546x423 centred
def banner(cr,w,h):
    bgfill(cr,w,h)
    rnd=random.Random(9); kinds=["phone","snow","clock","moon","bolt","zzz"]
    for i in range(26):
        x=rnd.uniform(80,w-80); y=rnd.uniform(420,1020)
        if 470<x<2090 and 500<y<940: continue
        icon(cr,kinds[i%6],x,y,rnd.uniform(50,90),rnd.uniform(0.2,0.45))
    cr.select_font_face("Montserrat",0,1); cr.set_font_size(112); tw=cr.text_extents(T["title"])[4]
    R=130; gap=50; x0=1280-(2*R+gap+tw)/2
    qmark(cr,x0+R,700,R)
    text(cr,x0+2*R+gap,700,T["title"],112,(1,1,1),center=False)
    text(cr,x0+2*R+gap+4,775,T["sub"],48,YEL,bold=0,center=False)
    for k,xx in (("phone",880),("clock",1500),("zzz",1640)): pass
    text(cr,1280,895,T["foot"],40,(0.85,0.85,0.95),bold=1)
png(2560,1440,OUT+"banner_2560x1440.png",banner)
