"""The Fridge at 3 A.M.: draw one PNG with the standard library only.

One frame, one story readable at thumbnail size: the milk carton stands
guard with a flashlight, the leftovers hold a meeting around a table
under a rising chart, and the cake (one slice missing, crumbs on the
shelf, fork hiding behind it) wears sunglasses and pretends nothing
happened. A wall clock says 3:00.

The picture is rasterised by hand (filled polygons, ellipses and thick
lines into a pixel buffer) and encoded as PNG with zlib, so the program
needs nothing beyond Python's standard library.
"""
import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    row = bytes(c) * (x1 - x0)
    for y in range(max(0, y0), min(H, y1)):
        i = (y * W + max(0, x0)) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        rect(cx - dx, y, cx + dx + 1, y + 1, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if y0 == y1:
                continue
            if min(y0, y1) <= y < max(y0, y1):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(int(nodes[i]), y, int(nodes[i + 1]) + 1, y + 1, c)


def line(x0, y0, x1, y1, c, w=6):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        circle(int(x0 + (x1 - x0) * s / steps),
               int(y0 + (y1 - y0) * s / steps), w // 2, c)


def outline(points, c, w=7):
    for i in range(len(points)):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % len(points)]
        line(x0, y0, x1, y1, c, w)


def box(x0, y0, x1, y1, c, edge=None, w=7):
    rect(x0, y0, x1, y1, c)
    if edge:
        outline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], edge, w)


def eyes(cx, cy, gap=26, r=15, look=(4, 0), stern=False):
    for s in (-1, 1):
        circle(cx + s * gap, cy, r, WHITE)
        circle(cx + s * gap, cy, r, WHITE)
        circle(cx + s * gap + look[0], cy + look[1], r // 2, INK)
        if stern:
            line(cx + s * gap - r, cy - r - 8 + (6 if s < 0 else 0),
                 cx + s * gap + r, cy - r - 8 + (0 if s < 0 else 6), INK, 7)


def mouth(cx, cy, kind="smile"):
    if kind == "smile":
        for a in range(15, 166, 6):
            t = math.radians(a)
            circle(int(cx + 24 * math.cos(t)), int(cy + 16 * math.sin(t)), 4, INK)
    elif kind == "o":
        ellipse(cx, cy + 8, 11, 14, INK)
    elif kind == "flat":
        line(cx - 20, cy + 8, cx + 20, cy + 8, INK, 6)
    elif kind == "wobble":
        for i in range(9):
            circle(cx - 24 + i * 6, cy + 8 + (5 if i % 2 else -5), 4, INK)


INK = (38, 42, 66)
WHITE = (255, 255, 255)
CREAM = (244, 240, 228)
ICE = (214, 240, 246)
ICE2 = (178, 222, 235)
NAVY = (20, 28, 56)
YELLOW = (255, 205, 66)
PINK = (244, 130, 170)
RED = (222, 64, 64)
GREEN = (84, 176, 96)
ORANGE = (245, 146, 52)
BROWN = (146, 96, 58)
BLUE = (74, 130, 210)
PURPLE = (138, 104, 196)

# --- dark kitchen, open fridge -------------------------------------------
rect(0, 0, W, H, NAVY)
for x, y in [(70, 90), (120, 210), (920, 120), (950, 300), (60, 420), (940, 560)]:
    circle(x, y, 4, (190, 205, 240))
rect(0, 950, W, H, (12, 17, 38))
box(158, 48, 866, 972, CREAM, INK, 10)          # fridge body
box(196, 88, 828, 934, ICE, INK, 8)             # interior
ellipse(512, 118, 190, 34, (255, 246, 190))     # fridge light glow
circle(512, 104, 20, YELLOW)
circle(512, 104, 20, YELLOW)
line(512, 84, 512, 124, INK, 4)

# clock: 3:00
circle(748, 168, 46, WHITE)
circle(748, 168, 46, WHITE)
outline([(748, 122), (748, 214)], INK, 3)
for a in range(0, 360, 30):
    t = math.radians(a)
    circle(int(748 + 38 * math.cos(t)), int(168 + 38 * math.sin(t)), 4, INK)
line(748, 168, 748, 136, INK, 8)                # minute hand up
line(748, 168, 774, 168, RED, 9)                # hour hand on 3
circle(748, 168, 7, INK)

for shelf_y in (368, 636, 934):
    rect(196, shelf_y - 12, 828, shelf_y, ICE2)
    line(196, shelf_y, 828, shelf_y, INK, 6)

# --- top shelf: milk on guard, eggs asleep, cheese ------------------------
# flashlight beam first, so it falls behind the other food
poly([(408, 268), (812, 420), (812, 560)], (255, 240, 160))
# milk carton
poly([(258, 196), (306, 148), (386, 148), (386, 196)], BLUE)
box(258, 196, 386, 356, WHITE, INK, 7)
rect(258, 286, 386, 356, BLUE)
eyes(322, 240, 28, 16, look=(6, 2), stern=True)
mouth(322, 268, "flat")
line(386, 282, 436, 262, INK, 11)               # arm
poly([(430, 244), (470, 254), (464, 286), (426, 276)], RED)   # torch
outline([(430, 244), (470, 254), (464, 286), (426, 276)], INK, 5)
line(258, 292, 224, 330, INK, 11)
# egg carton, three eggs asleep
box(452, 316, 668, 356, (222, 196, 160), INK, 6)
for ex in (498, 560, 622):
    ellipse(ex, 292, 34, 44, (250, 240, 222))
    line(ex - 18, 290, ex - 4, 297, INK, 5)     # closed, sleeping eyes
    line(ex + 4, 297, ex + 18, 290, INK, 5)
    ellipse(ex, 310, 6, 8, INK)                 # tiny sleeping mouth
for i, (zx, zy, s) in enumerate([(648, 262, 10), (676, 232, 13), (706, 198, 16)]):
    line(zx - s, zy - s, zx + s, zy - s, BLUE, 6)
    line(zx + s, zy - s, zx - s, zy + s, BLUE, 6)
    line(zx - s, zy + s, zx + s, zy + s, BLUE, 6)
# cheese wedge, one eye open
poly([(700, 356), (806, 356), (806, 268)], YELLOW)
outline([(700, 356), (806, 356), (806, 268)], INK, 7)
for hx, hy, hr in [(770, 330, 13), (742, 344, 9), (792, 300, 10)]:
    circle(hx, hy, hr, (232, 172, 40))
circle(782, 322, 11, WHITE)
circle(786, 322, 6, INK)

# --- middle shelf: leftovers' meeting -------------------------------------
# chart on the back wall, line going up
box(636, 404, 800, 540, WHITE, INK, 6)
line(656, 520, 656, 424, INK, 5)
line(656, 520, 782, 520, INK, 5)
pts = [(662, 508), (692, 486), (716, 494), (744, 452), (774, 430)]
for i in range(len(pts) - 1):
    line(*pts[i], *pts[i + 1], RED, 7)
poly([(774, 414), (786, 436), (760, 438)], RED)
# carrot presenting, pointer at the chart
poly([(572, 636), (624, 636), (598, 486)], ORANGE)
outline([(572, 636), (624, 636), (598, 486)], INK, 6)
for dx in (-18, 0, 18):
    line(598, 492, 598 + dx, 452, GREEN, 9)
eyes(598, 548, 15, 12, look=(5, -3))
mouth(598, 572, "smile")
line(606, 560, 668, 500, INK, 9)                # pointer arm
line(668, 500, 700, 470, BROWN, 6)
# table with a tiny pizza-slice map
ellipse(412, 592, 150, 34, BROWN)
rect(398, 592, 426, 636, BROWN)
poly([(372, 584), (452, 584), (412, 540)], (250, 214, 140))
outline([(372, 584), (452, 584), (412, 540)], INK, 5)
for cx_, cy_ in [(400, 568), (428, 574), (412, 556)]:
    circle(cx_, cy_, 8, RED)
# soup pot, left, arguing
box(228, 500, 352, 624, RED, INK, 7)
ellipse(290, 500, 66, 18, (250, 170, 90))
eyes(290, 548, 26, 15, look=(6, 0), stern=True)
mouth(290, 576, "wobble")
line(352, 560, 398, 528, INK, 11)               # pointing at the map
# pickle jar, back, taking notes
box(398, 420, 486, 540, (190, 230, 190), INK, 6)
rect(398, 420, 486, 448, GREEN)
for px_, py_ in [(428, 500), (458, 486)]:
    ellipse(px_, py_, 13, 30, GREEN)
eyes(442, 478, 22, 13, look=(0, 5))
mouth(442, 502, "o")
# noodle bowl, right of table, shocked
poly([(478, 560), (580, 560), (552, 624), (506, 624)], PURPLE)
outline([(478, 560), (580, 560), (552, 624), (506, 624)], INK, 6)
ellipse(529, 560, 52, 14, (252, 226, 150))
eyes(529, 592, 20, 12, look=(-5, -4))
mouth(529, 606, "o")
line(500, 540, 478, 492, BROWN, 6)              # chopsticks up in alarm
line(522, 540, 516, 488, BROWN, 6)

# --- bottom shelf: the cake pretends --------------------------------------
# plate and cake with one slice gone
ellipse(452, 916, 196, 26, WHITE)
box(300, 772, 604, 908, PINK, INK, 8)
rect(300, 772, 604, 812, WHITE)                 # icing
for dx in range(316, 600, 36):                  # icing drips
    ellipse(dx, 812, 12, 16, WHITE)
poly([(604, 772), (604, 908), (538, 908)], ICE)  # missing slice wedge
outline([(604, 772), (604, 908), (538, 908)], INK, 6)
line(588, 812, 562, 908, WHITE, 8)              # exposed cake layers
line(580, 860, 556, 908, PINK, 8)
for cx_, cy_ in [(356, 756), (452, 748), (548, 756)]:
    circle(cx_, cy_, 17, RED)                   # cherries
    line(cx_, cy_ - 14, cx_ + 10, cy_ - 30, GREEN, 5)
# sunglasses: innocence, performed
box(352, 830, 424, 868, INK)
box(452, 830, 524, 868, INK)
line(424, 842, 452, 842, INK, 8)
line(352, 840, 316, 828, INK, 7)
line(524, 840, 560, 828, INK, 7)
line(366, 856, 398, 836, WHITE, 6)
line(466, 856, 498, 836, WHITE, 6)
mouth(438, 884, "flat")
# crumbs trailing to the hiding fork
for cx_, cy_, r in [(622, 922, 7), (656, 928, 6), (688, 920, 7), (716, 928, 5)]:
    circle(cx_, cy_, r, BROWN)
line(752, 918, 752, 800, (170, 180, 196), 13)   # fork handle
for dx in (-16, 0, 16):
    line(752 + dx, 800, 752 + dx, 748, (170, 180, 196), 8)
line(736, 800, 768, 800, (170, 180, 196), 8)
circle(740, 828, 11, WHITE)                     # fork's guilty eyes
circle(764, 828, 11, WHITE)
circle(736, 832, 6, INK)
circle(760, 832, 6, INK)
# ketchup bottle witness, pointing at the cake
box(236, 800, 292, 922, RED, INK, 6)
poly([(246, 800), (282, 800), (272, 762), (256, 762)], RED)
outline([(246, 800), (282, 800), (272, 762), (256, 762)], INK, 5)
eyes(264, 842, 0, 12, look=(6, 2))
mouth(264, 866, "o")
line(292, 856, 340, 884, INK, 10)               # accusing arm


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
out.mkdir(parents=True, exist_ok=True)
write_png(out / "entry.png")
