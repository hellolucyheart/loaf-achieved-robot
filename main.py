#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Pure standard library. A tiny software rasteriser (soft-edged ellipses,
rounded rectangles, capsules, polygons and arcs over a bytearray canvas)
paints a warm animated-film style scene and encodes it as a PNG.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
img = bytearray(W * H * 3)
rng = random.Random(20261214)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(x, y, color, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    if a > 1:
        a = 1.0
    i = (y * W + x) * 3
    ia = 1.0 - a
    img[i] = clamp(img[i] * ia + color[0] * a)
    img[i + 1] = clamp(img[i + 1] * ia + color[1] * a)
    img[i + 2] = clamp(img[i + 2] * ia + color[2] * a)


def mix(c1, c2, t):
    return tuple(clamp(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))


def shade(color, f):
    return tuple(clamp(c * f) for c in color)


def vertical_gradient(top, bottom, y0=0, y1=H):
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1)
        row = bytes(mix(top, bottom, t)) * W
        img[y * W * 3:(y + 1) * W * 3] = row


def ellipse(cx, cy, rx, ry, color, a=1.0, soft=2.5):
    x0, x1 = int(cx - rx - 3), int(cx + rx + 4)
    y0, y1 = int(cy - ry - 3), int(cy + ry + 4)
    for y in range(max(0, y0), min(H, y1)):
        dy = (y - cy) / ry
        for x in range(max(0, x0), min(W, x1)):
            dx = (x - cx) / rx
            d = dx * dx + dy * dy
            if d < 1.12:
                edge = min(1.0, max(0.0, (1.0 - math.sqrt(d)) * min(rx, ry) / soft + 0.5))
                blend(x, y, color, a * edge)


def circle(cx, cy, r, color, a=1.0, soft=2.5):
    ellipse(cx, cy, r, r, color, a, soft)


def rrect(x0, y0, x1, y1, r, color, a=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            qx = max(x0 + r - x, 0, x - (x1 - r))
            qy = max(y0 + r - y, 0, y - (y1 - r))
            d = math.hypot(qx, qy)
            if d < r + 2:
                blend(x, y, color, a * min(1.0, max(0.0, (r - d) / 2.5 + 0.5)))


def capsule(x0, y0, x1, y1, r, color, a=1.0):
    minx, maxx = int(min(x0, x1) - r - 3), int(max(x0, x1) + r + 4)
    miny, maxy = int(min(y0, y1) - r - 3), int(max(y0, y1) + r + 4)
    vx, vy = x1 - x0, y1 - y0
    length2 = vx * vx + vy * vy or 1
    for y in range(max(0, miny), min(H, maxy)):
        for x in range(max(0, minx), min(W, maxx)):
            t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / length2))
            d = math.hypot(x - (x0 + vx * t), y - (y0 + vy * t))
            if d < r + 2:
                blend(x, y, color, a * min(1.0, max(0.0, (r - d) / 2.5 + 0.5)))


def poly(points, color, a=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, a)


def arc(cx, cy, rx, ry, start, end, width, color, a=1.0):
    steps = max(24, int(abs(end - start) * max(rx, ry) / 3))
    prev = None
    for i in range(steps + 1):
        t = start + (end - start) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], width, color, a)
        prev = p


def bezier(p0, p1, p2, p3, width, color, a=1.0):
    prev = p0
    for i in range(1, 41):
        t = i / 40
        u = 1 - t
        p = (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
             u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])
        capsule(prev[0], prev[1], p[0], p[1], width, color, a)
        prev = p


def sparkle(cx, cy, r, color, a=0.95):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], color, a)
    circle(cx, cy, r * 0.18, (255, 252, 235), a)


def speckles(cx, cy, rx, ry, count, color, rmax=5, a=0.85):
    for _ in range(count):
        ang = rng.uniform(0, math.tau)
        rad = math.sqrt(rng.random())
        x = cx + math.cos(ang) * rx * rad
        y = cy + math.sin(ang) * ry * rad
        circle(x, y, rng.uniform(1.2, rmax), color, a * rng.uniform(0.4, 1.0), soft=3)


def flour_puff(cx, cy, scale, a=0.75):
    for dx, dy, r in [(-46, 8, 34), (-16, -14, 42), (20, -10, 38), (48, 10, 30), (0, 14, 40)]:
        circle(cx + dx * scale, cy + dy * scale, r * scale, (255, 251, 242), a, soft=14)
    speckles(cx, cy, 78 * scale, 42 * scale, 26, (255, 255, 250), 4, a)


# ---------------------------------------------------------------- palette
CREAM = (255, 238, 205)
PEACH = (244, 183, 128)
WALL = (250, 214, 166)
WOOD = (154, 96, 55)
WOOD_D = (116, 68, 38)
TEAL = (38, 128, 128)
TEAL_D = (24, 84, 92)
FACE = (23, 52, 64)
AMBER = (255, 190, 64)
PINK = (244, 141, 141)
CRUST = (190, 112, 48)
CRUST_D = (146, 76, 32)
CRUMB = (246, 205, 140)
FLOUR = (255, 251, 242)
METAL = (238, 226, 205)
METAL_D = (196, 178, 150)


def kitchen():
    vertical_gradient((255, 232, 190), (238, 164, 108))
    # soft window light, upper left
    ellipse(185, 250, 230, 300, (255, 246, 214), 0.55, soft=60)
    rrect(62, 92, 300, 430, 90, (255, 240, 196), 0.85)
    rrect(84, 114, 278, 408, 72, (190, 224, 222), 0.9)
    ellipse(150, 190, 62, 62, (255, 250, 220), 0.95, soft=20)
    ellipse(150, 356, 82, 48, (140, 190, 150), 0.75, soft=30)
    ellipse(238, 372, 64, 42, (112, 172, 138), 0.75, soft=30)
    capsule(181, 112, 181, 410, 7, WOOD, 0.9)
    capsule(84, 262, 278, 262, 7, WOOD, 0.9)
    rrect(62, 92, 300, 430, 90, WOOD, 0.0)
    # shelf with jars, upper right (kept quiet so the robot owns the frame)
    capsule(742, 300, 968, 300, 10, WOOD_D, 0.95)
    for x, w, h, col in [(770, 52, 86, (226, 164, 92)), (838, 44, 66, (176, 205, 190)),
                         (896, 56, 96, (238, 205, 150))]:
        rrect(x, 300 - h, x + w, 296, 14, col, 0.95)
        rrect(x + 4, 300 - h - 14, x + w - 4, 300 - h + 4, 7, WOOD_D, 0.95)
        ellipse(x + w / 2, 300 - h / 2, w * 0.3, h * 0.28, (255, 255, 255), 0.28, soft=16)
    # hanging pan + whisk silhouettes
    capsule(812, 330, 812, 392, 5, (120, 92, 70), 0.8)
    circle(812, 438, 46, (104, 112, 118), 0.9)
    circle(812, 438, 34, (140, 150, 154), 0.9)
    capsule(918, 330, 918, 398, 5, (120, 92, 70), 0.8)
    for dx in (-20, -7, 7, 20):
        bezier((918, 398), (918 + dx, 438), (918 + dx, 478), (918, 500), 3.5, (150, 150, 152), 0.85)
    # bunting across the top
    bezier((-20, 36), (300, 112), (724, 112), (1044, 30), 4, (150, 92, 58), 0.9)
    flag_cols = [(226, 108, 92), (246, 190, 92), (96, 168, 150), (238, 150, 120), (120, 178, 196)]
    for i in range(9):
        t = 0.06 + i * 0.11
        x = -20 + 1064 * t
        y = 36 + 150 * t * (1 - t) * 1.55
        poly([(x - 34, y), (x + 34, y - 4), (x, y + 58)], flag_cols[i % len(flag_cols)], 0.95)
    # counter
    poly([(0, 858), (1024, 858), (1024, 1024), (0, 1024)], WOOD)
    poly([(0, 858), (1024, 858), (1024, 884), (0, 884)], shade(WOOD, 1.18))
    for y in (912, 952, 992):
        capsule(0, y, 1024, y, 3, WOOD_D, 0.35)
    ellipse(512, 918, 300, 42, (90, 48, 24), 0.35, soft=26)
    # flour sack + rolling pin, low corners
    poly([(96, 866), (118, 772), (206, 772), (228, 866)], (232, 210, 172))
    ellipse(162, 776, 48, 20, FLOUR)
    speckles(162, 830, 52, 34, 22, FLOUR, 4, 0.8)
    capsule(792, 884, 946, 852, 20, (214, 164, 104))
    capsule(768, 890, 800, 882, 10, WOOD_D)
    capsule(940, 854, 974, 846, 10, WOOD_D)
    speckles(870, 866, 90, 18, 20, FLOUR, 4, 0.7)


def loaf_and_board():
    # steam curls first, behind the loaf
    for x, lean in [(408, -26), (512, 20), (618, -18)]:
        bezier((x, 150), (x + lean, 112), (x - lean, 82), (x + lean // 2, 46),
               7, (255, 252, 244), 0.55)
    # wooden board, tilted so the loaf visibly wants to slide right
    poly([(206, 342), (824, 298), (842, 348), (224, 396)], (196, 132, 74))
    poly([(206, 342), (824, 298), (830, 322), (214, 368)], (222, 164, 100))
    capsule(262, 374, 786, 334, 5, WOOD_D, 0.55)
    capsule(300, 388, 730, 352, 4, WOOD_D, 0.4)
    ellipse(516, 352, 252, 26, (96, 54, 26), 0.35, soft=18)
    # lopsided sourdough: proud dome on the left, sagging melt on the right
    ellipse(512, 252, 252, 118, CRUST_D)                    # crust silhouette
    ellipse(452, 218, 196, 112, CRUST)                      # high proud side
    ellipse(636, 262, 150, 82, CRUST)                       # low sagging side
    ellipse(738, 288, 64, 62, CRUST)                        # drip over the edge
    ellipse(798, 360, 34, 56, CRUST)                        # drip stretching down
    circle(804, 432, 18, CRUST)                             # droplet about to fall
    ellipse(452, 196, 168, 88, shade(CRUST, 1.16))          # baked highlight
    ellipse(618, 244, 118, 58, shade(CRUST, 1.1))
    ellipse(420, 168, 104, 46, (232, 166, 92), 0.85, soft=24)
    # scored slashes opening to pale crumb
    for cx, cy, rx, rot in [(398, 196, 62, -0.5), (500, 178, 66, -0.42), (596, 206, 54, -0.3)]:
        for k in range(9):
            t = -1 + k / 4
            x = cx + rx * t * math.cos(rot)
            y = cy + rx * t * math.sin(rot) + 10 * (1 - t * t)
            ellipse(x, y, 17, 8, CRUMB, 0.95, soft=5)
    # flour dusting on top + a dusting handprint of white on the crust
    speckles(478, 158, 190, 44, 90, FLOUR, 6, 0.8)
    speckles(650, 226, 110, 34, 40, FLOUR, 5, 0.65)
    ellipse(340, 238, 40, 26, FLOUR, 0.5, soft=18)
    flour_puff(258, 318, 0.9, 0.65)
    flour_puff(786, 286, 0.85, 0.6)


def robot():
    # raised arms behind the board, straining with pride
    for sx, hx in [(386, 318), (638, 706)]:
        capsule(sx, 668, (sx + hx) / 2 + (14 if sx < 512 else -14), 500, 34, TEAL_D)
        capsule((sx + hx) / 2, 500, hx, 352, 30, TEAL)
        circle((sx + hx) / 2, 500, 36, METAL_D)
        circle((sx + hx) / 2, 500, 24, METAL)
        # three-finger gripper hands clutching the board edge
        for dx in (-26, 0, 26):
            capsule(hx + dx, 356, hx + dx * 1.25, 318, 11, METAL_D)
            circle(hx + dx * 1.25, 316, 12, METAL)
        speckles(hx, 430, 34, 90, 18, FLOUR, 4, 0.75)
    # little legs + shoes peeking under the counter line
    capsule(458, 856, 452, 904, 24, TEAL_D)
    capsule(566, 856, 572, 904, 24, TEAL_D)
    ellipse(446, 912, 48, 20, (196, 84, 70))
    ellipse(578, 912, 48, 20, (196, 84, 70))
    # body: squat rounded tin
    ellipse(512, 742, 176, 158, TEAL_D)
    ellipse(512, 730, 168, 150, TEAL)
    ellipse(452, 668, 92, 76, shade(TEAL, 1.22), 0.8, soft=30)
    # apron, already losing its fight with the flour
    poly([(428, 648), (596, 648), (632, 856), (392, 856)], (252, 242, 220))
    poly([(428, 648), (596, 648), (604, 706), (420, 706)], (246, 232, 204))
    capsule(428, 648, 392, 856, 5, (222, 202, 168), 0.9)
    capsule(596, 648, 632, 856, 5, (222, 202, 168), 0.9)
    rrect(466, 770, 558, 842, 18, (244, 228, 198))
    capsule(466, 792, 558, 792, 4, (214, 192, 156))
    # heart stitched on the pocket
    circle(496, 816, 15, (226, 108, 108))
    circle(528, 816, 15, (226, 108, 108))
    poly([(483, 822), (541, 822), (512, 856)], (226, 108, 108))
    # flour handprints + smears all over the apron
    for cx, cy in [(452, 724), (574, 742), (512, 700)]:
        ellipse(cx, cy, 30, 24, FLOUR, 0.75, soft=12)
        for dx in (-22, -8, 8, 22):
            capsule(cx + dx, cy - 18, cx + dx * 1.2, cy - 42, 6, FLOUR, 0.7)
    speckles(512, 756, 128, 104, 110, FLOUR, 5, 0.8)
    # neck + head dome
    rrect(478, 596, 546, 652, 16, METAL_D)
    ellipse(512, 500, 196, 168, METAL_D)
    ellipse(512, 490, 188, 160, METAL)
    ellipse(438, 408, 104, 66, (255, 250, 236), 0.9, soft=30)
    # ear caps + antenna with a proud little flag
    circle(322, 508, 34, TEAL)
    circle(702, 508, 34, TEAL)
    circle(322, 508, 18, AMBER)
    circle(702, 508, 18, AMBER)
    capsule(512, 336, 512, 386, 7, METAL_D)
    circle(512, 330, 15, (226, 108, 92))
    # face screen
    ellipse(512, 506, 152, 122, FACE)
    ellipse(512, 496, 144, 114, shade(FACE, 1.25))
    ellipse(446, 430, 74, 40, (120, 190, 196), 0.35, soft=26)
    # left eye: big, glowing, hopeful
    circle(452, 492, 44, shade(AMBER, 0.72), 0.55, soft=18)
    circle(452, 492, 34, AMBER)
    circle(452, 492, 17, (84, 48, 20))
    circle(440, 478, 10, (255, 255, 255))
    circle(464, 504, 5, (255, 255, 255), 0.9)
    # right eye: squinting shut with pride (happy arc)
    arc(578, 500, 36, 30, math.pi * 1.08, math.pi * 1.92, 9, AMBER)
    # raised brows
    arc(452, 446, 42, 26, math.pi * 1.12, math.pi * 1.88, 7, (255, 224, 168))
    arc(578, 452, 38, 24, math.pi * 1.12, math.pi * 1.88, 7, (255, 224, 168))
    # open proud smile with a tiny tongue
    arc(512, 536, 46, 38, math.pi * 0.12, math.pi * 0.88, 10, (255, 224, 168))
    ellipse(512, 566, 34, 20, (96, 40, 44))
    ellipse(512, 576, 22, 12, PINK)
    # rosy cheeks
    ellipse(396, 548, 34, 20, PINK, 0.75, soft=14)
    ellipse(628, 548, 34, 20, PINK, 0.75, soft=14)
    # flour all over the face and dome: it lost, gloriously
    ellipse(614, 404, 74, 44, FLOUR, 0.92, soft=16)
    ellipse(392, 380, 56, 34, FLOUR, 0.85, soft=16)
    ellipse(512, 356, 88, 30, FLOUR, 0.9, soft=16)
    speckles(512, 430, 176, 110, 120, FLOUR, 5, 0.85)
    ellipse(636, 566, 40, 26, FLOUR, 0.55, soft=14)
    ellipse(388, 470, 30, 44, FLOUR, 0.45, soft=14)
    # (chef hat lost to the flour somewhere off-frame)


FONT = {
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def draw_text(text, cx, cy, scale, color):
    width = len(text) * 6 * scale - scale
    x = cx - width / 2
    for ch in text:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    px = x + col * scale
                    py = cy - 3.5 * scale + row * scale
                    poly([(px, py), (px + scale, py), (px + scale, py + scale), (px, py + scale)], color)
        x += 6 * scale


def finish():
    # board front edge, a clear wooden strip between loaf and head
    poly([(222, 352), (826, 310), (834, 352), (232, 396)], (206, 142, 82))
    poly([(222, 352), (826, 310), (830, 330), (228, 374)], (230, 176, 112))
    capsule(268, 382, 788, 342, 5, WOOD_D, 0.5)
    capsule(330, 392, 720, 356, 4, WOOD_D, 0.35)
    # arms outside the silhouette, elbows out, straining upward
    for sx, ex, hx in [(392, 272, 318), (632, 752, 706)]:
        capsule(sx, 676, ex, 540, 36, TEAL_D)
        capsule(ex, 540, hx, 392, 31, TEAL)
        circle(ex, 540, 38, METAL_D)
        circle(ex, 540, 25, METAL)
        circle(sx, 676, 40, TEAL_D)
        speckles((ex + hx) / 2, 452, 30, 84, 16, FLOUR, 4, 0.8)
    # gripper fingers back over the board edge, flour bursting at the lift
    for hx in (318, 706):
        for dx in (-26, 0, 26):
            capsule(hx + dx, 398, hx + dx * 1.25, 356, 11, METAL_D)
            circle(hx + dx * 1.25, 354, 12, METAL)
    flour_puff(262, 404, 0.8, 0.55)
    flour_puff(764, 392, 0.75, 0.5)
    flour_puff(512, 640, 0.8, 0.4)
    speckles(512, 470, 330, 300, 130, FLOUR, 4, 0.55)
    # celebration sparkles around the loaf, none over the face
    for cx, cy, r in [(226, 196, 30), (820, 168, 34), (884, 300, 24),
                      (168, 330, 22), (770, 452, 20), (252, 470, 18)]:
        sparkle(cx, cy, r, (255, 214, 110))
    # ribbon banner on the counter front: the punchline, readable at a glance
    poly([(252, 946), (772, 946), (772, 1006), (252, 1006)], TEAL_D)
    poly([(252, 946), (196, 930), (214, 976), (196, 1022), (252, 1006)], shade(TEAL_D, 0.8))
    poly([(772, 946), (828, 930), (810, 976), (828, 1022), (772, 1006)], shade(TEAL_D, 0.8))
    capsule(252, 946, 772, 946, 4, AMBER, 0.9)
    capsule(252, 1006, 772, 1006, 4, AMBER, 0.9)
    draw_text("LOAF ACHIEVED!", 512, 978, 6, (255, 240, 205))
    # gentle warm vignette to keep the eye on robot + loaf
    for y in range(H):
        for x in range(0, W, 4):
            d = math.hypot(x - 512, y - 470) / 760
            if d > 0.72:
                a = min(0.32, (d - 0.72) * 0.55)
                for dx in range(4):
                    blend(x + dx, y, (96, 48, 28), a)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += img[y * W * 3:(y + 1) * W * 3]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    kitchen()
    robot()
    loaf_and_board()
    finish()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"))
    print(f"entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
