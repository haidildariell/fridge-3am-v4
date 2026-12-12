#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. — the great egg escape.
Stdlib-only deterministic PNG renderer (no PIL). Writes /output/entry.png.
"""
import os, struct, zlib, math

W = H = 1024
buf = bytearray(W * H * 3)

def px(x, y, c, a=255):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i], buf[i+1], buf[i+2] = c[0], c[1], c[2]
        else:
            t = a / 255.0
            buf[i]   = int(buf[i]   * (1-t) + c[0] * t)
            buf[i+1] = int(buf[i+1] * (1-t) + c[1] * t)
            buf[i+2] = int(buf[i+2] * (1-t) + c[2] * t)

def rect(x0, y0, x1, y1, c, a=255):
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W-1, int(x1)), min(H-1, int(y1))
    if a >= 255:
        row = bytes(c) * (x1 - x0 + 1)
        for y in range(y0, y1+1):
            i = (y * W + x0) * 3
            buf[i:i+len(row)] = row
    else:
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                px(x, y, c, a)

def ellipse(cx, cy, rx, ry, c, a=255):
    for y in range(int(cy-ry), int(cy+ry)+1):
        if y < 0 or y >= H: continue
        t = (y - cy) / ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1 - t*t)
        rect(cx-dx, y, cx+dx, y, c, a)

def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)

def ring(cx, cy, r, wdt, c, a=255):
    for y in range(int(cy-r-wdt), int(cy+r+wdt)+1):
        for x in range(int(cx-r-wdt), int(cx+r+wdt)+1):
            d = math.hypot(x-cx, y-cy)
            if r - wdt/2 <= d <= r + wdt/2:
                px(x, y, c, a)

def poly(pts, c, a=255):
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H-1, int(max(ys)))+1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            rect(nodes[i], y, nodes[i+1], y, c, a)

def line(x1, y1, x2, y2, wdt, c, a=255):
    steps = max(2, int(math.hypot(x2-x1, y2-y1)) + 1)
    r = wdt / 2
    for s in range(steps+1):
        t = s / steps
        circle(x1 + (x2-x1)*t, y1 + (y2-y1)*t, r, c, a)

def rrect(x0, y0, x1, y1, r, c, a=255):
    rect(x0+r, y0, x1-r, y1, c, a)
    rect(x0, y0+r, x1, y1-r, c, a)
    for cx, cy in ((x0+r, y0+r), (x1-r, y0+r), (x0+r, y1-r), (x1-r, y1-r)):
        circle(cx, cy, r, c, a)

def outline_rrect(x0, y0, x1, y1, r, wdt, c):
    line(x0+r, y0, x1-r, y0, wdt, c); line(x0+r, y1, x1-r, y1, wdt, c)
    line(x0, y0+r, x0, y1-r, wdt, c); line(x1, y0+r, x1, y1-r, wdt, c)
    for cx, cy, a0 in ((x0+r, y0+r, 180), (x1-r, y0+r, 270), (x1-r, y1-r, 0), (x0+r, y1-r, 90)):
        for deg in range(a0, a0+91, 3):
            t = math.radians(deg)
            circle(cx + r*math.cos(t), cy + r*math.sin(t), wdt/2, c)

# ---- tiny 5x7 bitmap font ----
FONT = {
 'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
 'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11100 10010 10001 10001 10001 10010 11100",
 'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
 'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
 'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
 'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
 'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 11001 10101 10011 10001 10001 10001",
 'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
 'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
 'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
 'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
 'W':"10001 10001 10001 10101 10101 10101 01010",'X':"10001 01010 00100 00100 00100 01010 10001",
 'Y':"10001 01010 00100 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
 '0':"01110 10001 10011 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
 '2':"01110 10001 00001 00110 01000 10000 11111",'3':"11111 00010 00100 00010 00001 10001 01110",
 '4':"00010 00110 01010 10010 11111 00010 00010",'5':"11111 10000 11110 00001 00001 10001 01110",
 '6':"00110 01000 10000 11110 10001 10001 01110",'7':"11111 00001 00010 00100 01000 01000 01000",
 '8':"01110 10001 10001 01110 10001 10001 01110",'9':"01110 10001 10001 01111 00001 00010 01100",
 ':':"00000 00100 00100 00000 00100 00100 00000",'!':"00100 00100 00100 00100 00100 00000 00100",
 '.':"00000 00000 00000 00000 00000 00110 00110",'-':"00000 00000 00000 01110 00000 00000 00000",
 "'":"00100 00100 01000 00000 00000 00000 00000",' ':"00000 00000 00000 00000 00000 00000 00000",
}
def text(x, y, s, scale, c):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx+gx*scale, y+gy*scale, cx+(gx+1)*scale-1, y+(gy+1)*scale-1, c)
        cx += 6*scale
    return cx - x

def chip(x, y, s, bg, fg, scale=3):
    w = len(s)*6*scale + 16
    rrect(x, y, x+w, y+7*scale+14, 10, bg)
    outline_rrect(x, y, x+w, y+7*scale+14, 10, 3, (30, 30, 50))
    text(x+9, y+8, s, scale, fg)
    return w

def face(cx, cy, s, mood="happy", look=0):
    # eyes
    for ex in (cx - 14*s, cx + 14*s):
        circle(ex, cy, 8*s, (255, 255, 255))
        circle(ex + look*3*s, cy + (2*s if mood == "sleep" else 0), 4*s, (25, 25, 40))
    if mood == "happy":
        for deg in range(15, 166, 6):
            t = math.radians(deg)
            circle(cx + 13*s*math.cos(t), cy + 8*s + 10*s*math.sin(t), 2.6*s, (25, 25, 40))
    elif mood == "o":
        circle(cx, cy + 17*s, 6*s, (120, 40, 40))
        circle(cx, cy + 17*s, 3*s, (60, 15, 20))
    elif mood == "sleep":
        line(cx-8*s, cy+17*s, cx+8*s, cy+17*s, 3*s, (25, 25, 40))
    elif mood == "panic":
        ellipse(cx, cy + 18*s, 9*s, 6*s, (120, 40, 40))
        rect(cx-8*s, cy+13*s, cx+8*s, cy+17*s, (255, 255, 255))
    # cheeks
    ellipse(cx-24*s, cy+12*s, 7*s, 4*s, (255, 140, 140), 150)
    ellipse(cx+24*s, cy+12*s, 7*s, 4*s, (255, 140, 140), 150)

INK = (28, 30, 55)

# ================= BACKGROUND: dark kitchen =================
for y in range(H):
    t = y / H
    c = (int(16+22*t), int(22+26*t), int(52+38*t))
    rect(0, y, W-1, y, c)
# wall tiles
for ty in range(0, 850, 86):
    line(0, ty, W, ty, 3, (52, 70, 120), 120)
for tx in range(0, W, 86):
    line(tx, 0, tx, 850, 3, (52, 70, 120), 90)
# stars / window top-left
rrect(18, 18, 196, 196, 14, (10, 18, 58))
outline_rrect(18, 18, 196, 196, 14, 7, (120, 90, 60))
line(107, 20, 107, 194, 6, (120, 90, 60)); line(20, 107, 194, 107, 6, (120, 90, 60))
circle(150, 62, 30, (250, 238, 170)); circle(136, 54, 26, (10, 18, 58))
for sx, sy in ((45,45),(70,80),(40,140),(160,150),(85,165),(55,105)):
    line(sx-7, sy, sx+7, sy, 3, (255, 245, 190)); line(sx, sy-7, sx, sy+7, 3, (255, 245, 190))
# wall clock showing 3:00 top-right
circle(918, 104, 78, (250, 246, 230)); ring(918, 104, 78, 9, (200, 60, 60))
for k in range(12):
    t = math.radians(k*30)
    circle(918+62*math.sin(t), 104-62*math.cos(t), 5 if k % 3 else 8, INK)
line(918, 104, 918, 48, 9, INK)          # minute hand up
line(918, 104, 962, 104, 11, (200, 60, 60))  # hour hand at 3
circle(918, 104, 9, INK)
chip(24, 210, "3:00 AM", (200, 60, 60), (255, 255, 255), 3)

# floor checkerboard
for row in range(4):
    y0 = 852 + row*43
    for col in range(13):
        x0 = col*82 - (41 if row % 2 else 0)
        c = (64, 78, 120) if (col+row) % 2 else (38, 48, 88)
        poly([(x0, y0), (x0+82, y0), (x0+96, y0+43), (x0-14, y0+43)], c)
rect(0, 846, W-1, 854, (20, 26, 56))

# ---- left kitchen wall: shelves, pans, counter, watching cat ----
for sy in (372, 540):
    rect(14, sy, 188, sy+12, (120, 90, 60))
    rect(14, sy+12, 188, sy+17, (90, 64, 42))
for jx, jc, jl in ((28, (220,90,90), "TEA"), (84, (250,190,80), "OAT"), (140, (110,190,140), "PEA")):
    rrect(jx, 292, jx+44, 372, 8, jc)
    rrect(jx+4, 278, jx+40, 296, 6, (90, 64, 42))
    rrect(jx+6, 316, jx+38, 356, 6, (255, 250, 235))
    text(jx+8, 330, jl, 2, INK)
for mx, mc in ((34, (80, 150, 240)), (92, (240, 110, 150)), (148, (90, 200, 170))):
    rrect(mx, 492, mx+38, 540, 7, mc)
    ring(mx+44, 514, 13, 6, mc)
    face(mx+19, 514, 0.45, "sleep")
# hanging pan + ladle
line(60, 560, 60, 596, 7, (150, 160, 180)); circle(60, 640, 44, (70, 78, 100)); circle(60, 640, 34, (96, 106, 132))
line(140, 560, 140, 640, 7, (150, 160, 180)); ellipse(140, 664, 20, 26, (170, 180, 200))
# counter + toaster with toast popping
rect(0, 742, 196, 762, (140, 104, 70)); rect(0, 762, 196, 852, (96, 70, 48))
for dx in (24, 104):
    outline_rrect(dx, 782, dx+64, 838, 8, 5, (70, 48, 32))
    circle(dx+32, 796, 6, (220, 190, 140))
rrect(96, 676, 184, 742, 14, (200, 70, 80))
rect(110, 688, 170, 700, (60, 40, 46))
rrect(118, 640, 162, 692, 12, (250, 205, 140)); outline_rrect(118, 640, 162, 692, 12, 5, (205, 150, 80))
face(140, 664, 0.55, "o", 1)
circle(122, 722, 9, (60, 40, 46)); rect(146, 714, 172, 724, (255, 240, 200))
# cat sitting on floor, watching the escape
ellipse(84, 934, 62, 52, (52, 56, 84))
circle(84, 862, 40, (52, 56, 84))
poly([(52, 838), (58, 798), (82, 828)], (52, 56, 84))
poly([(116, 838), (110, 798), (86, 828)], (52, 56, 84))
poly([(58, 832), (61, 812), (74, 828)], (240, 150, 170))
poly([(110, 832), (107, 812), (94, 828)], (240, 150, 170))
for ex in (68, 100):
    ellipse(ex, 860, 9, 13, (250, 220, 110)); ellipse(ex+3, 860, 3, 10, (20, 20, 30))
ellipse(84, 880, 6, 4, (240, 150, 170))
for wy in (874, 884):
    line(44, wy, 16, wy-4, 3, (200, 210, 230)); line(124, wy, 152, wy-4, 3, (200, 210, 230))
for s in range(26):
    t = s / 25
    circle(140 + 44*math.sin(t*2.4), 962 - 66*t, 11, (52, 56, 84))
ellipse(52, 982, 24, 11, (52, 56, 84)); ellipse(118, 982, 24, 11, (52, 56, 84))

# ================= FRIDGE BODY (open, glowing) =================
# light spill on floor
poly([(250, 850), (760, 850), (980, 1023), (60, 1023)], (255, 214, 110), 90)
poly([(330, 850), (680, 850), (830, 1023), (210, 1023)], (255, 228, 150), 90)
# outer shell
rrect(196, 66, 782, 862, 26, (28, 140, 150))
rrect(210, 80, 768, 848, 20, (18, 104, 116))
# interior warm gradient
for y in range(96, 834):
    t = (y-96)/738
    c = (int(255-38*t), int(238-52*t), int(176-64*t))
    rect(228, y, 750, y, c)
# bulb glow top centre
for r, a in ((210, 60), (150, 80), (95, 110), (52, 160)):
    circle(489, 128, r, (255, 246, 190), a)
line(489, 96, 489, 112, 6, (120, 90, 60))
ellipse(489, 138, 24, 30, (255, 252, 220)); ring(489, 138, 24, 4, (230, 170, 60))
for deg in (20, 60, 120, 160, 200, 340):
    t = math.radians(deg)
    line(489+34*math.cos(t), 138+34*math.sin(t), 489+48*math.cos(t), 138+48*math.sin(t), 5, (255, 205, 80))
chip(238, 104, "FRIDGE", (255, 255, 255), (18, 104, 116), 3)
chip(612, 104, "DO NOT EAT", (200, 60, 60), (255, 255, 255), 2)

# shelves
SHELVES = [338, 548, 742]
for sy in SHELVES:
    rect(228, sy, 750, sy+14, (196, 226, 232))
    rect(228, sy+14, 750, sy+20, (150, 190, 200))
    for gx in range(244, 750, 34):
        line(gx, sy+2, gx, sy+12, 3, (160, 200, 210))

# ---------- shelf 1: pickle poker game ----------
# cheese wedge table
poly([(300, 338), (520, 338), (470, 268), (350, 268)], (250, 190, 40))
poly([(300, 338), (520, 338), (505, 322), (315, 322)], (220, 150, 20))
for hx, hy, hr in ((380, 300, 13), (445, 312, 10), (410, 282, 8)):
    circle(hx, hy, hr, (225, 160, 30))
# playing cards + chips on table
for cx0, cy0, rot in ((378, 262, 0), (424, 256, 0)):
    rrect(cx0, cy0, cx0+38, cy0+30, 5, (255, 255, 255))
    circle(cx0+19, cy0+15, 8, (210, 50, 60))
for i, cc in enumerate(((210,50,60), (50,110,220), (50,180,90), (250,190,40))):
    ellipse(472, 292-i*9, 17, 7, cc); ellipse(472, 289-i*9, 17, 7, cc)
chip(352, 196, "POKER", (40, 140, 70), (255, 255, 255), 2)
# pickles around table
for px0, mood, look in ((272, "happy", 1), (548, "o", -1)):
    ellipse(px0, 272, 34, 66, (62, 168, 74))
    ellipse(px0-10, 258, 12, 44, (96, 200, 100))
    for bx, by in ((px0-16, 232), (px0+14, 248), (px0-8, 306), (px0+16, 300)):
        circle(bx, by, 5, (40, 130, 55))
    face(px0, 262, 0.85, mood, look)
    line(px0 + (30 if px0 < 400 else -30), 300, px0 + (58 if px0 < 400 else -58), 282, 11, (62, 168, 74))
# jars / bottles filling shelf 1 right
def jar(x, base, w, h, body, lid, label, mood="happy", look=0):
    rrect(x, base-h, x+w, base, 10, body)
    rrect(x+4, base-h-16, x+w-4, base-h+4, 6, lid)
    rrect(x+8, base-h+30, x+w-8, base-26, 7, (255, 250, 235))
    face(x+w//2, base-h+52, 0.62, mood, look)
    text(x+w//2 - len(label)*7, base-24, label, 2, INK)
jar(600, 338, 66, 118, (235, 90, 90), (200, 60, 60), "JAM", "o", -1)
jar(676, 338, 62, 100, (120, 200, 90), (60, 150, 70), "PEA", "happy", -1)
# soda cans left edge
for i, cc in enumerate(((220, 60, 70), (60, 120, 230))):
    x = 238 + i*0
    rrect(236, 252-i*0, 262, 338, 7, cc) if i == 0 else None
rrect(236, 252, 262, 338, 7, (220, 60, 70)); rect(236, 282, 262, 306, (255, 255, 255))
face(249, 268, 0.5, "happy", 1)

# ---------- shelf 2: milk guard asleep + cake pretending ----------
# milk carton guard with cap + flashlight
poly([(268, 548), (356, 548), (356, 404), (312, 362), (268, 404)], (250, 250, 252))
poly([(268, 404), (312, 362), (356, 404)], (70, 140, 230))
rect(268, 452, 356, 548, (215, 235, 252))
rect(268, 452, 356, 478, (70, 140, 230))
text(282, 458, "MILK", 3, (255, 255, 255))
face(312, 500, 0.95, "sleep")
# guard cap
poly([(272, 392), (352, 392), (340, 362), (284, 362)], (36, 60, 140))
rect(258, 388, 366, 400, (36, 60, 140)); circle(312, 356, 9, (250, 200, 60))
# flashlight drooping + beam
line(352, 500, 392, 528, 13, (60, 60, 80))
poly([(392, 518), (392, 540), (520, 586), (520, 492)], (255, 240, 160), 110)
circle(392, 529, 13, (255, 246, 190))
text(364, 402, "Z", 4, (70, 90, 180)); text(392, 372, "Z", 5, (70, 90, 180))
# empty egg carton: where the hero escaped from (one slot empty!)
rrect(378, 500, 466, 548, 8, (196, 164, 120))
outline_rrect(378, 500, 466, 548, 8, 4, (150, 118, 80))
for ex in (400, 430):
    ellipse(ex, 492, 17, 24, (255, 252, 244))
    face(ex, 490, 0.42, "panic", 1)
ellipse(458, 512, 13, 9, (150, 118, 80))
text(388, 522, "EGGS", 2, (90, 64, 42))
chip(384, 388, "HE'S GONE!", (255, 255, 255), (200, 60, 60), 2)
# cake with a slice missing, halo, "NOT ME!"
ellipse(560, 540, 104, 20, (210, 220, 235))
rrect(472, 448, 648, 538, 12, (255, 150, 190))
rect(472, 448, 648, 478, (255, 240, 248))
for dx in range(486, 648, 30):
    ellipse(dx, 482, 13, 16, (255, 240, 248))
# missing wedge (interior colour cut)
poly([(648, 448), (648, 538), (566, 493)], (255, 226, 160))
poly([(648, 448), (648, 478), (600, 470)], (240, 200, 150))
for cx0 in (500, 548, 596):
    circle(cx0, 440, 15, (220, 40, 70)); circle(cx0-5, 434, 5, (255, 160, 175))
    line(cx0, 428, cx0+8, 412, 4, (60, 140, 70))
face(540, 502, 0.9, "o", 1)
ellipse(540, 420, 44, 11, (255, 220, 90)); ellipse(540, 420, 30, 6, (255, 238, 170))
chip(596, 384, "NOT ME!", (255, 255, 255), (200, 60, 60), 2)
# crumbs trail from cake
for cx0, cy0 in ((664, 530), (688, 540), (706, 528)):
    circle(cx0, cy0, 6, (240, 200, 150))
jar(682, 548, 58, 92, (250, 170, 60), (220, 120, 30), "HON", "panic", -1)

# ---------- shelf 3: leftovers meeting ----------
# big pot with soup + ladle, carrot & broccoli delegates
rrect(258, 640, 420, 742, 16, (90, 100, 130))
ellipse(339, 644, 81, 20, (250, 140, 60))
ellipse(339, 640, 64, 14, (255, 170, 80))
for bx, by in ((300, 638), (352, 634), (382, 642)):
    circle(bx, by, 8, (255, 200, 110))
line(392, 636, 442, 578, 10, (150, 160, 180)); circle(448, 572, 15, (150, 160, 180))
face(339, 692, 1.0, "happy", 1)
line(258, 682, 224, 650, 12, (90, 100, 130)); line(420, 682, 452, 652, 12, (90, 100, 130))
chip(272, 584, "MEETING", (120, 80, 200), (255, 255, 255), 2)
# carrot delegate
poly([(486, 742), (522, 742), (504, 632)], (245, 130, 40))
for lx in (490, 504, 518):
    line(504, 634, lx, 592, 8, (60, 175, 80))
face(504, 676, 0.7, "happy", -1)
# broccoli delegate
rect(566, 688, 592, 742, (140, 200, 120))
for bx, by, br in ((548, 668, 30), (580, 646, 34), (612, 668, 30), (580, 676, 30)):
    circle(bx, by, br, (52, 160, 78))
for bx, by in ((560, 650), (596, 640), (612, 676)):
    circle(bx, by, 9, (90, 200, 110))
face(580, 664, 0.8, "o", -1)
# sausage + cheese block right
rrect(640, 690, 738, 726, 18, (190, 80, 70))
for sx in (664, 694, 720):
    line(sx, 692, sx, 724, 5, (160, 60, 55))
face(688, 704, 0.62, "sleep")
poly([(648, 690), (736, 690), (736, 640), (648, 656)], (250, 200, 60))
for hx, hy in ((680, 666), (712, 656)):
    circle(hx, hy, 9, (225, 165, 35))

# crisper drawer bottom with veggies peeking
rrect(238, 758, 740, 828, 12, (170, 220, 228), 200)
outline_rrect(238, 758, 740, 828, 12, 5, (120, 180, 195))
rect(430, 770, 548, 782, (120, 180, 195))
for vx, vc in ((300, (245,130,40)), (370, (220,60,70)), (610, (120,200,90)), (672, (250,190,40))):
    circle(vx, 766, 24, vc); face(vx, 764, 0.55, "o", 0)
text(448, 796, "CRISPER", 2, (70, 120, 140))

# ================= OPEN DOOR (right, angled) =================
poly([(782, 96), (952, 150), (952, 806), (782, 862)], (24, 124, 134))
poly([(796, 122), (934, 170), (934, 778), (796, 828)], (250, 240, 205))
# door shelves with bottles
for i, dy in enumerate((330, 520, 700)):
    poly([(800, dy), (932, dy-40), (932, dy-24), (800, dy+16)], (196, 226, 232))
    for j, bc in enumerate(((220,60,70), (250,170,40), (70,180,90), (80,140,240))):
        bx = 822 + j*30
        by = dy - 8 - j*9
        rrect(bx, by-92, bx+24, by, 7, bc)
        rect(bx+6, by-108, bx+18, by-92, bc)
        rect(bx+3, by-58, bx+21, by-30, (255, 250, 235))
        if j == i % 4:
            face(bx+12, by-44, 0.34, "o", -1)
# door handle + magnet letters
line(938, 400, 938, 560, 13, (210, 220, 230))
for i, (ch, cc) in enumerate(zip("YUM", ((220,60,70), (250,170,40), (70,180,90)))):
    circle(826+i*38, 222-i*10, 18, cc)
    text(826+i*38-8, 222-i*10-11, ch, 3, (255, 255, 255))
chip(802, 252, "3AM CLUB", (36, 60, 140), (255, 255, 255), 2)
# bottom door row: eggs + jars filling the last gap
for j, bc in enumerate(((255, 250, 240), (250, 200, 90), (255, 250, 240), (190, 220, 250))):
    bx = 820 + j*30
    ellipse(bx+12, 756-j*8, 14, 19, bc)
    if j % 2 == 0:
        face(bx+12, 752-j*8, 0.36, "o", -1)

# ================= HERO: EGG ESCAPE (foreground) =================
# shadow + footprints from fridge to hero
ellipse(560, 958, 190, 34, (10, 14, 40), 150)
for fx, fy, fr in ((430, 884, -20), (478, 908, 15), (420, 922, -15), (486, 946, 12)):
    ellipse(fx, fy, 17, 9, (255, 240, 200), 170)
# motion lines
for my, mx0 in ((700, 216), (752, 196), (806, 222), (862, 250)):
    line(mx0, my, mx0+78, my, 9, (255, 255, 255), 170)
# legs mid-run (behind body)
line(540, 884, 470, 936, 21, (245, 150, 60))
line(596, 888, 668, 924, 21, (245, 150, 60))
ellipse(458, 942, 30, 14, (230, 110, 40))
ellipse(684, 930, 32, 14, (230, 110, 40))
# suitcase in trailing hand
line(486, 812, 420, 856, 17, (255, 250, 240))
rrect(330, 852, 436, 946, 14, (150, 90, 55))
outline_rrect(330, 852, 436, 946, 14, 6, (100, 58, 32))
line(366, 852, 366, 946, 8, (100, 58, 32)); line(400, 852, 400, 946, 8, (100, 58, 32))
rrect(362, 830, 404, 856, 8, (100, 58, 32))
circle(352, 884, 13, (70, 180, 220)); circle(416, 918, 11, (250, 200, 60))
text(374, 892, "GO", 3, (255, 255, 255))
# egg body (big, hero)
ellipse(578, 778, 112, 136, (255, 252, 244))
# egg shading + yolk belly patch
ellipse(628, 812, 58, 96, (245, 232, 205))
ellipse(578, 848, 52, 46, (255, 190, 60))
ellipse(562, 830, 20, 14, (255, 220, 130))
# shell crack tuft on top
poly([(534, 656), (556, 622), (574, 654), (596, 620), (612, 656), (630, 634), (632, 668), (526, 668)], (255, 252, 244))
# red scarf ribbons flowing back (behind neck, wavy)
poly([(500, 752), (420, 724), (352, 742), (414, 766), (348, 792), (496, 792)], (220, 50, 65))
poly([(500, 776), (430, 792), (372, 826), (446, 822), (496, 806)], (190, 38, 54))
for fx in (392, 428, 464):
    line(fx, 738, fx-14, 782, 6, (255, 200, 90))
# face looking back in panic (above the scarf)
face(578, 712, 1.5, "panic", -1)
# brows raised
line(536, 668, 562, 658, 8, INK); line(596, 658, 622, 668, 8, INK)
# scarf band around the neck, below the mouth
rrect(492, 750, 664, 788, 17, (220, 50, 65))
rect(492, 766, 664, 775, (185, 35, 50))
for fx in range(520, 664, 36):
    line(fx, 752, fx, 786, 6, (255, 200, 90))
# sweat drops
for sx, sy in ((464, 664), (692, 652), (714, 716)):
    poly([(sx, sy-22), (sx-13, sy+12), (sx+13, sy+12)], (110, 200, 250))
    circle(sx, sy+10, 13, (110, 200, 250))
# front arm pumping
line(660, 812, 730, 772, 19, (255, 250, 240))
circle(738, 768, 17, (255, 250, 240))
# speech chip
chip(688, 824, "I'M OUT!", (255, 255, 255), (200, 60, 60), 3)
poly([(700, 824), (660, 790), (724, 800)], (255, 255, 255))

# vignette corners
for cx0, cy0 in ((0, 0), (W, 0), (0, H), (W, H)):
    for r in range(240, 0, -40):
        circle(cx0, cy0, r, (6, 8, 26), 26)

# ================= WRITE PNG =================
def write_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y*W*3:(y+1)*W*3]) for y in range(H))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

if __name__ == "__main__":
    out = "/output/entry.png"
    n = write_png(out)
    print(f"wrote {out} {W}x{H} {n} bytes")
