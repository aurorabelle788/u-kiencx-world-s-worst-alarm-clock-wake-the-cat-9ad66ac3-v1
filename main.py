#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A stdlib-only procedural cartoon. A frantic little alarm clock throws
everything it has at the problem -- megaphone, cymbal, ringing bells,
kicking legs, flying sweat -- while a huge orange cat snoozes blissfully
on top of it, one heavy paw squashing its bell flat, sleep mask pushed
up, a snot bubble of deep sleep at its nose, dreaming of fish while
hugging a fish plush. No text anywhere in the picture.

Rendered at 2x and box-downscaled for clean anti-aliased edges.
Writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# ---------------------------------------------------------------- palette
INK    = (43, 45, 74)      # soft navy outline
WALL_T = (35, 41, 84)
WALL_B = (62, 74, 128)
STAR   = (255, 233, 168)
MOON   = (255, 240, 190)
WOOD   = (122, 79, 55)
WOOD_D = (94, 58, 40)
SHEET  = (250, 243, 224)
BLANK  = (45, 140, 150)
BLANK_D= (34, 112, 124)
PILLOW = (255, 238, 205)
PILLOW_S = (238, 210, 160)
CAT    = (246, 154, 58)
CAT_L  = (255, 183, 94)
CAT_D  = (214, 116, 34)
CREAM  = (255, 233, 196)
PINK   = (255, 143, 160)
PINK_D = (240, 105, 130)
RED    = (228, 57, 70)
RED_D  = (184, 38, 52)
GOLD   = (255, 201, 60)
GOLD_D = (232, 164, 32)
FACE   = (255, 248, 230)
PURPLE = (124, 93, 199)
PURPLE_D = (98, 70, 165)
TEAL   = (64, 196, 190)
BLUE   = (140, 205, 255)
BUBBLE = (196, 231, 255)
BROWN  = (110, 66, 38)
WHITE  = (255, 255, 255)


# ---------------------------------------------------------------- canvas
def _span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def poly(pts, col):
    """Scanline polygon fill. pts in 1024-space."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(SH - 1, int(max(ys)) + 1)
    n = len(p)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = p[i]; x2, yy2 = p[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(math.ceil(xs[i])), int(xs[i + 1]), col)


def ellipse(cx, cy, rx, ry, col, rot=0.0, a0=0.0, a1=360.0):
    steps = max(24, int(max(rx, ry) * 1.2))
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    if a1 - a0 < 360:
        pts.append((cx, cy))
    poly(pts, col)


def disc(cx, cy, r, col):
    """Fast scanline disc (the workhorse; keeps runtime well under budget)."""
    cx, cy, r = cx * SS, cy * SS, r * SS
    y0, y1 = int(cy - r), int(cy + r)
    for y in range(y0, y1 + 1):
        dy = y - cy
        dx = math.sqrt(max(0.0, r * r - dy * dy))
        _span(y, int(math.ceil(cx - dx)), int(cx + dx), col)


def line(x1, y1, x2, y2, w, col):
    """Thick round-capped line: quad body + disc caps."""
    d = math.hypot(x2 - x1, y2 - y1) or 1.0
    nx, ny = -(y2 - y1) / d * w / 2, (x2 - x1) / d * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    disc(x1, y1, w / 2, col)
    disc(x2, y2, w / 2, col)


def path(pts, w, col):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)


def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def arc(cx, cy, rx, ry, a0, a1, w, col, rot=0.0):
    steps = max(8, int(abs(a1 - a0) / 4))
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    path(pts, w, col)


def outlined_ellipse(cx, cy, rx, ry, col, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
    ellipse(cx, cy, rx, ry, col, rot)


def star(cx, cy, r, col, rot=-90):
    pts = []
    for i in range(10):
        a = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, col)


def teardrop(cx, cy, r, col, ang=0):
    """Sweat drop pointing along ang degrees (0 = up)."""
    a = math.radians(ang)
    tip = (cx + 1.9 * r * math.sin(a), cy - 1.9 * r * math.cos(a))
    disc(cx, cy, r, col)
    poly([tip, (cx - r * math.cos(a), cy - r * math.sin(a)),
          (cx + r * math.cos(a), cy + r * math.sin(a))], col)
    disc(cx - r * 0.3, cy - r * 0.3, r * 0.32, WHITE)


# ---------------------------------------------------------------- scene
def background():
    for y in range(H):
        t = y / H
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t)
                    for i in range(3))
        _span(y * SS, 0, SW - 1, col)
        _span(y * SS + 1, 0, SW - 1, col)
    # wall stars
    for (x, y, r) in [(420, 90, 10), (520, 160, 8), (350, 210, 7),
                      (610, 70, 9), (90, 420, 8), (960, 330, 9),
                      (470, 300, 6), (60, 140, 7)]:
        star(x, y, r, STAR)
    # arched window with moon, top-left
    poly([(78, 330), (78, 170)], WOOD)
    ellipse(168, 170, 92, 92, WOOD, a0=180, a1=360)
    poly([(76, 168), (260, 168), (260, 332), (76, 332)], WOOD)
    ellipse(168, 170, 78, 78, (24, 32, 70), a0=180, a1=360)
    poly([(90, 168), (246, 168), (246, 318), (90, 318)], (24, 32, 70))
    disc(205, 140, 34, MOON)
    disc(188, 128, 30, (24, 32, 70))          # crescent bite
    for (x, y, r) in [(125, 120, 7), (150, 220, 6), (215, 255, 7),
                      (120, 285, 5)]:
        star(x, y, r, STAR)
    line(168, 92, 168, 318, 10, WOOD)
    line(90, 240, 246, 240, 10, WOOD)
    poly([(64, 318), (272, 318), (272, 340), (64, 340)], WOOD_D)


def bed():
    # mattress + blanket
    poly([(0, 788), (1024, 788), (1024, 1024), (0, 1024)], SHEET)
    poly([(0, 842), (1024, 818), (1024, 1024), (0, 1024)], BLANK)
    poly([(0, 842), (1024, 818), (1024, 856), (0, 882)], BLANK_D)
    for (x, y) in [(120, 960), (330, 990), (560, 955), (790, 985),
                   (950, 945), (450, 925), (700, 920)]:
        star(x, y, 13, (120, 205, 205))
    # squash shadow where the cat's weight lands
    ellipse(700, 845, 330, 42, BLANK_D)


def pillow():
    outlined_ellipse(700, 660, 360, 130, PILLOW, rot=-6, ow=8)
    ellipse(700, 692, 320, 92, PILLOW_S, rot=-6)
    ellipse(692, 645, 338, 112, PILLOW, rot=-6)


def dream_bubble():
    # trail from the cat's head up to a dream cloud with a fish in it
    for (x, y, r) in [(838, 268, 13), (862, 222, 19), (878, 172, 26)]:
        outlined_ellipse(x, y, r, r * 0.85, WHITE, ow=5)
    for (x, y, rx, ry) in [(800, 118, 78, 52), (880, 96, 84, 60),
                           (945, 128, 66, 46), (872, 140, 110, 44)]:
        ellipse(x, y, rx, ry, WHITE)
    arc(872, 108, 128, 66, 195, 345, 6, INK)   # top outline only-ish
    # the fish of its dreams
    ellipse(868, 118, 58, 30, TEAL, rot=-8)
    poly([(918, 112), (962, 84), (958, 140)], TEAL)          # tail
    poly([(918, 112), (962, 84), (958, 140)], TEAL)
    path([(918, 112), (962, 84), (958, 140), (918, 112)], 5, INK)
    arc(868, 118, 58, 30, 0, 360, 5, INK, rot=-8)
    disc(838, 110, 7, INK)
    arc(826, 124, 12, 9, 300, 60, 5, INK)                    # happy mouth
    arc(872, 118, 26, 28, 250, 110, 5, (34, 150, 148))       # gill
    star(790, 82, 11, GOLD)


def cat_body():
    # tail curling round the front, striped, tip flicking up
    tail = bez((470, 800), (330, 880), (430, 965), (585, 930))
    path(tail, 74, INK)
    path(tail, 60, CAT)
    for i in (8, 16, 24, 32):
        x, y = tail[i]
        line(x - 6, y - 26, x + 10, y + 26, 15, CAT_D)
    disc(585, 930, 31, CAT_L)
    arc(585, 930, 31, 31, 200, 420, 6, INK)
    # big round body
    outlined_ellipse(700, 695, 335, 215, CAT, rot=-5, ow=9)
    ellipse(665, 640, 260, 140, CAT_L, rot=-5)               # top light
    ellipse(700, 695, 335, 215, CAT, rot=-5)
    ellipse(655, 625, 215, 105, CAT_L, rot=-8)
    # cream belly
    ellipse(680, 745, 205, 128, CREAM, rot=-4)
    # back stripes
    for (x, y, a) in [(520, 560, -30), (610, 525, -18), (905, 575, 28),
                      (950, 650, 45)]:
        arc(x, y, 46, 30, 200, 330, 17, CAT_D, rot=a)
    # hind foot with toe beans, bottom right
    outlined_ellipse(905, 855, 92, 58, CAT, rot=-18, ow=8)
    for (x, y, r) in [(862, 838, 15), (898, 826, 16), (934, 830, 15)]:
        ellipse(x, y, r, r * 1.25, PINK, rot=-18)
    ellipse(900, 872, 34, 24, PINK, rot=-18)
    # front paw hugging a fish plush
    ellipse(845, 705, 78, 42, TEAL, rot=24)                  # plush fish
    poly([(788, 668), (742, 630), (748, 700)], TEAL)
    path([(788, 668), (742, 630), (748, 700), (788, 668)], 6, INK)
    arc(845, 705, 78, 42, 0, 360, 6, INK, rot=24)
    disc(888, 692, 8, INK)
    arc(898, 706, 13, 10, 290, 80, 5, INK)
    path(bez((930, 640), (975, 700), (950, 770), (885, 775)), 86, INK)
    path(bez((930, 640), (975, 700), (950, 770), (885, 775)), 72, CAT)
    outlined_ellipse(878, 778, 52, 40, CAT, rot=18, ow=7)
    for dx in (-24, 0, 24):
        line(878 + dx, 752, 878 + dx, 778, 6, CAT_D)


def cat_head():
    # ears
    for pts, inner in [([(548, 352), (552, 168), (668, 262)],
                        [(578, 322), (582, 222), (634, 272)]),
                       ([(742, 252), (852, 158), (862, 348)],
                        [(766, 262), (830, 212), (834, 320)])]:
        poly(pts, INK)
        cx = sum(p[0] for p in pts) / 3; cy = sum(p[1] for p in pts) / 3
        poly([(cx + (x - cx) * 0.92, cy + (y - cy) * 0.92)
              for x, y in pts], CAT)
        poly(inner, PINK)
    # head (the earplug is drawn later, in megaphone(), on top)
    disc(700, 425, 192, INK)
    disc(700, 425, 185, CAT)
    ellipse(645, 350, 130, 95, CAT_L, rot=-18)               # forehead light
    ellipse(700, 520, 128, 92, CREAM)                        # muzzle / chin
    # forehead stripes
    for dx, tilt in [(-58, -14), (0, 0), (58, 14)]:
        line(700 + dx, 268, 700 + dx + tilt, 322, 17, CAT_D)
    # sleep mask pushed up on the forehead
    arc(700, 425, 188, 188, 205, 335, 26, PURPLE_D)
    outlined_ellipse(700, 262, 96, 46, PURPLE, rot=-4, ow=7)
    star(662, 258, 17, GOLD)
    arc(730, 250, 20, 20, 100, 300, 9, GOLD)                 # crescent
    # blissfully closed eyes: happy downward arcs
    arc(612, 438, 44, 34, 15, 165, 13, INK)
    arc(788, 438, 44, 34, 15, 165, 13, INK)
    # brows, utterly unbothered
    arc(612, 408, 40, 26, 200, 330, 8, CAT_D)
    arc(788, 408, 40, 26, 210, 340, 8, CAT_D)
    # nose + tiny contented mouth
    poly([(678, 492), (722, 492), (700, 518)], PINK_D)
    arc(700, 492, 24, 16, 0, 180, 6, INK)
    arc(682, 528, 20, 15, 10, 150, 8, INK)
    arc(718, 528, 20, 15, 30, 170, 8, INK)
    # snot bubble of deep sleep
    disc(618, 522, 40, BUBBLE)
    arc(618, 522, 40, 40, 0, 360, 6, (110, 175, 225))
    disc(600, 502, 12, WHITE)
    disc(638, 544, 6, WHITE)
    # cheeks
    ellipse(572, 505, 34, 20, PINK)
    ellipse(828, 505, 34, 20, PINK)
    # whiskers
    for (x1, y1, x2, y2) in [(585, 500, 478, 478), (588, 528, 486, 536),
                              (815, 500, 922, 478), (812, 528, 914, 536)]:
        line(x1, y1, x2, y2, 6, (255, 250, 238))


def clock():
    cx, cy = 278, 618
    # kicking legs + shoes (drawn first, behind body)
    path(bez((225, 735), (175, 790), (150, 780), (118, 742)), 17, INK)
    path(bez((335, 738), (392, 782), (420, 762), (438, 718)), 17, INK)
    outlined_ellipse(108, 736, 42, 24, RED_D, rot=-32, ow=7)  # shoe L
    outlined_ellipse(448, 708, 42, 24, RED_D, rot=38, ow=7)   # shoe R
    arc(96, 700, 46, 34, 120, 250, 7, STAR)                   # kick motion
    arc(462, 672, 46, 34, 290, 60, 7, STAR)
    # left arm hoisting a cymbal overhead, face-on so it reads at a glance
    path(bez((168, 585), (105, 520), (92, 470), (104, 428)), 20, INK)
    disc(104, 362, 66, INK)
    disc(104, 362, 60, GOLD)
    arc(104, 362, 44, 44, 0, 360, 6, GOLD_D)
    arc(104, 362, 28, 28, 0, 360, 5, GOLD_D)
    disc(104, 362, 13, GOLD_D)
    arc(104, 362, 88, 88, 150, 300, 7, STAR)                  # clang arcs
    arc(104, 362, 110, 110, 165, 285, 6, STAR)
    # right arm: megaphone aimed at the cat's ear
    path(bez((392, 600), (448, 560), (462, 522), (470, 488)), 20, INK)
    # bells (right one will be squashed by the paw later)
    line(cx - 62, cy - 108, cx - 108, cy - 152, 14, INK)
    outlined_ellipse(cx - 128, cy - 168, 62, 40, GOLD, rot=-34, ow=7)
    ellipse(cx - 140, cy - 182, 30, 16, (255, 228, 140), rot=-34)
    line(cx + 62, cy - 108, cx + 104, cy - 148, 14, INK)
    outlined_ellipse(cx + 122, cy - 158, 62, 38, GOLD, rot=30, ow=7)
    # hammer between bells, mid-ring
    line(cx, cy - 128, cx + 26, cy - 178, 11, INK)
    disc(cx + 30, cy - 184, 16, RED_D)
    arc(cx, cy - 150, 205, 92, 205, 262, 7, STAR)             # ring motion
    arc(cx, cy - 150, 232, 108, 212, 255, 6, STAR)
    # body
    disc(cx, cy, 140, INK)
    disc(cx, cy, 133, RED)
    ellipse(cx - 52, cy - 62, 62, 44, (244, 110, 118), rot=-30)
    disc(cx, cy, 112, INK)
    disc(cx, cy, 106, FACE)
    # tick marks (no numerals: no text in the picture)
    for i in range(12):
        a = math.radians(i * 30)
        r1 = 88 if i % 3 == 0 else 94
        line(cx + r1 * math.sin(a), cy - r1 * math.cos(a),
             cx + 100 * math.sin(a), cy - 100 * math.cos(a),
             8 if i % 3 == 0 else 5, INK)
    # hands: seven o'clock, wake-up time, long overdue
    line(cx, cy, cx - 40, cy + 52, 13, INK)
    line(cx, cy, cx + 8, cy - 78, 10, INK)
    # panicked face over the dial
    for ex in (cx - 46, cx + 46):
        outlined_ellipse(ex, cy - 34, 27, 32, WHITE, ow=6)
        disc(ex + 11, cy - 30, 11, INK)                       # pupils -> cat
        disc(ex + 15, cy - 35, 4, WHITE)
    line(cx - 74, cy - 82, cx - 24, cy - 62, 11, INK)         # strained brows
    line(cx + 74, cy - 82, cx + 24, cy - 62, 11, INK)
    outlined_ellipse(cx, cy + 52, 34, 42, (122, 32, 44), ow=6)  # shouting
    ellipse(cx, cy + 76, 24, 17, PINK_D)                      # tongue
    ellipse(cx - 82, cy + 34, 20, 13, (255, 170, 160))        # effort flush
    ellipse(cx + 82, cy + 34, 20, 13, (255, 170, 160))
    disc(cx, cy, 10, RED_D)
    # sweat flying off in every direction
    teardrop(96, 540, 17, BLUE, ang=-55)
    teardrop(128, 640, 14, BLUE, ang=-80)
    teardrop(452, 600, 15, BLUE, ang=70)
    teardrop(408, 392, 14, BLUE, ang=45)
    teardrop(210, 372, 13, BLUE, ang=-30)
    star(742, 392, 20, STAR)


def megaphone():
    """Drawn last, in front of the cat's paw: the clock shouts point-blank
    into the cat's ear through a megaphone, and the sound just bounces
    off the earplug. This is the gag's loudest layer, so nothing covers it."""
    # arm reaching round the paw to the handle
    path(bez((398, 648), (440, 640), (452, 616), (458, 590)), 20, INK)
    # big cone aimed up-right, mouth point-blank at the cat's cheek
    poly([(434, 570), (507, 403), (623, 507), (478, 600)], RED)
    path([(434, 570), (507, 403), (623, 507), (478, 600), (434, 570)],
         8, INK)
    poly([(478, 600), (623, 507), (596, 470), (462, 574)], RED_D)
    # flared mouth, plane across the cone axis
    ellipse(565, 455, 80, 31, RED_D, rot=42)
    ellipse(565, 455, 63, 21, (122, 32, 44), rot=42)
    arc(565, 455, 80, 31, 0, 360, 7, INK, rot=42)
    disc(462, 588, 19, GOLD)                                  # gripping hand
    arc(462, 588, 19, 19, 0, 360, 5, INK)
    # sound blasts breaking over the sleeping cat's face, to no effect
    for r, w in [(36, 11), (68, 10)]:
        arc(628, 452, r, r * 1.15, -52, 38, w, GOLD)
    star(660, 596, 14, STAR)


def cat_paw_on_clock():
    # the heavy paw draped over the clock, squashing its bell flat
    arm = bez((585, 615), (480, 520), (420, 470), (372, 452))
    path(arm, 108, INK)
    path(arm, 94, CAT)
    for i in (10, 20):
        x, y = arm[i]
        line(x - 4, y - 40, x + 16, y + 38, 16, CAT_D)
    # squashed bell peeking out under the paw
    ellipse(400, 462, 66, 26, GOLD, rot=18)
    arc(400, 462, 66, 26, 0, 360, 6, INK, rot=18)
    # paw itself, toes splayed in total relaxation
    outlined_ellipse(368, 438, 84, 60, CAT, rot=14, ow=8)
    for dx, dy in [(-52, 26), (-18, 42), (20, 44), (54, 30)]:
        line(368 + dx, 438 + dy - 26, 368 + dx, 438 + dy, 7, CAT_D)
    ellipse(368, 462, 30, 19, PINK, rot=14)                   # pad
    # little motion ticks: the bell still trying to ring under there
    for (x, y, a) in [(300, 408, -40), (452, 398, 40)]:
        line(x, y, x + 26 * math.sin(math.radians(a)),
             y - 26 * math.cos(math.radians(a)), 8, STAR)


def props():
    # spilled coffee: even caffeine gave up. Mug on its side, handle up.
    ellipse(158, 932, 98, 22, BROWN)
    ellipse(248, 940, 42, 13, BROWN)
    poly([(96, 856), (160, 872), (150, 928), (88, 912)], TEAL)
    path([(96, 856), (160, 872), (150, 928), (88, 912), (96, 856)], 6, INK)
    ellipse(128, 864, 34, 13, BROWN, rot=14)                   # coffee surface
    arc(128, 864, 34, 13, 0, 360, 5, INK, rot=14)
    arc(84, 884, 22, 26, 80, 290, 9, TEAL)                    # handle


def scene():
    background()
    bed()
    pillow()
    dream_bubble()
    cat_body()
    clock()
    cat_head()
    cat_paw_on_clock()
    megaphone()
    props()


# ---------------------------------------------------------------- output
def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    scene()
    rgb = downscale()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, rgb)
    except OSError:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        size = write_png(path, rgb)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
