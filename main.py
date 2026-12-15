#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

One editorial cartoon, drawn procedurally with the Python standard library
only: a golden retriever sits like a king in the middle of a sofa whose
centre cushion has exploded, white fluff everywhere -- on the seat, on the
floor, still in the air, and in a tuft on top of his head. Chin up,
half-lidded side-eye, one paw planted possessively on a mound of fluff,
he denies everything. A little sign propped in the fluff says so.

Rasterised at 2x and box-downsampled for clean edges, written as a PNG
with zlib/struct. Fully deterministic: no randomness, no network, no
third-party packages.

Usage:
    python3 main.py            -> writes /output/entry.png
    python3 main.py some.png   -> writes to the given path (local testing)
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2                      # supersampling factor
W = SIZE * SS
H = SIZE * SS


def C(hexstr):
    """'#rrggbb' -> (r, g, b)."""
    return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))


# Limited punchy palette: teal sofa, golden dog, white fluff, warm room.
INK = C("#26313b")          # outlines
WALL_TOP = C("#f6ddae")
WALL_BOT = C("#eec98f")
FLOOR = C("#b57e4e")
FLOOR_LINE = C("#9a683c")
RUG = C("#c4503f")
RUG_EDGE = C("#a53e30")
SOFA = C("#14666b")         # deep teal
SOFA_LIGHT = C("#1d7d82")
SOFA_DARK = C("#0e4c50")
SOFA_LINING = C("#e8dcc0")  # torn cushion lining
GOLD = C("#eaa63e")         # retriever coat
GOLD_DARK = C("#c97e24")    # ears / shading
GOLD_DEEP = C("#a8641a")
CREAM = C("#f8e7bd")        # muzzle, chest, paws
FLUFF = C("#ffffff")
FLUFF_SHADE = C("#dfe9ee")
COLLAR = C("#c23b2e")
TAG = C("#f4c542")
FRAME = C("#7a4a26")
PAPER = C("#fdf6e3")


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def fill_all(self, top, bottom):
        for y in range(H):
            t = y / (H - 1)
            row = bytes((
                int(top[0] + (bottom[0] - top[0]) * t),
                int(top[1] + (bottom[1] - top[1]) * t),
                int(top[2] + (bottom[2] - top[2]) * t),
            )) * W
            self.px[y * W * 3:(y + 1) * W * 3] = row

    def rect(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
        x0, x1 = max(0, x0), min(W, x1)
        row = bytes(color) * (x1 - x0)
        for y in range(max(0, y0), min(H, y1)):
            i = (y * W + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(max(0, y0), min(H, y1 + 1)):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            span = rx * math.sqrt(1 - dy * dy)
            x0 = max(0, int(cx - span))
            x1 = min(W, int(cx + span) + 1)
            i = (y * W + x0) * 3
            self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def ring(self, cx, cy, rx, ry, width, color):
        """Ellipse outline of the given width (in output pixels)."""
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        w = width * SS
        x0, x1 = int(cx - rx - w), int(cx + rx + w)
        y0, y1 = int(cy - ry - w), int(cy + ry + w)
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
                if abs(d - 1.0) * min(rx, ry) <= w / 2:
                    i = (y * W + x) * 3
                    self.px[i:i + 3] = bytes(color)

    def poly(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
            nodes = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                x0 = max(0, int(nodes[k]))
                x1 = min(W, int(nodes[k + 1]) + 1)
                if x1 > x0:
                    i = (y * W + x0) * 3
                    self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def line(self, x1, y1, x2, y2, width, color):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def polyline(self, points, width, color, closed=False):
        pts = list(points) + ([points[0]] if closed else [])
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, color)

    def blob_points(self, cx, cy, rx, ry, rot_deg=0, wobble=0.0, phase=0.0):
        """Sampled (optionally rotated / wobbled) ellipse outline points."""
        rot = math.radians(rot_deg)
        pts = []
        for k in range(48):
            a = 2 * math.pi * k / 48
            r_scale = 1.0 + wobble * math.sin(3 * a + phase)
            ex, ey = rx * r_scale * math.cos(a), ry * r_scale * math.sin(a)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        return pts

    def blob(self, cx, cy, rx, ry, color, rot_deg=0, wobble=0.0, phase=0.0,
             outline=0):
        pts = self.blob_points(cx, cy, rx, ry, rot_deg, wobble, phase)
        self.poly(pts, color)
        if outline:
            self.polyline(pts, outline, INK, closed=True)

    def rrect(self, x0, y0, x1, y1, r, color, outline=0):
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for k in range(9):
                a = math.radians(a0 + 90 * k / 8)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly(pts, color)
        if outline:
            self.polyline(pts, outline, INK, closed=True)

    def cloud(self, cx, cy, scale, shade=True):
        """A puff of cushion fluff: cluster of circles, ink underlay first."""
        puffs = [(-46, 8, 30), (-18, -12, 38), (16, -16, 42), (48, 4, 32),
                 (0, 14, 40), (-34, 20, 28), (36, 20, 30)]
        for dx, dy, r in puffs:
            self.circle(cx + dx * scale, cy + dy * scale,
                        r * scale + 4, INK)
        for dx, dy, r in puffs:
            self.circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)
        if shade:
            for dx, dy, r in puffs[4:]:
                self.ellipse(cx + dx * scale, cy + (dy + r * 0.45) * scale,
                             r * scale * 0.62, r * scale * 0.3, FLUFF_SHADE)

    def tuft(self, cx, cy, scale=1.0):
        """Small airborne wisp of fluff."""
        for dx, dy, r in ((-14, 4, 13), (2, -6, 17), (16, 5, 12)):
            self.circle(cx + dx * scale, cy + dy * scale,
                        r * scale + 3.5, INK)
        for dx, dy, r in ((-14, 4, 13), (2, -6, 17), (16, 5, 12)):
            self.circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)


# 5x7 bitmap font, only the letters the sign needs.
FONT = {
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def draw_text(cv, text, cx, cy, unit, color):
    width = len(text) * 6 * unit - unit
    x = cx - width / 2
    y = cy - 3.5 * unit
    for ch in text:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    cv.rect(x + col * unit, y + row * unit,
                            x + (col + 1) * unit, y + (row + 1) * unit, color)
        x += 6 * unit


def rotated_rect(cx, cy, w, h, deg):
    a = math.radians(deg)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2),
                   (-w / 2, h / 2)):
        pts.append((cx + dx * math.cos(a) - dy * math.sin(a),
                    cy + dx * math.sin(a) + dy * math.cos(a)))
    return pts


def draw_scene(cv):
    # ---- room ----------------------------------------------------------
    cv.fill_all(WALL_TOP, WALL_BOT)
    cv.rect(0, 838, SIZE, SIZE, FLOOR)
    cv.line(0, 838, SIZE, 838, 7, INK)
    for fx in (90, 300, 512, 724, 934):
        cv.line(fx, 845, fx - 46, SIZE, 4, FLOOR_LINE)
    cv.ellipse(512, 928, 430, 66, RUG)
    cv.ring(512, 928, 430, 66, 6, RUG_EDGE)

    # Crooked picture frame: the explosion knocked it askew.
    frame = rotated_rect(168, 168, 190, 150, -9)
    cv.poly(frame, FRAME)
    cv.polyline(frame, 7, INK, closed=True)
    inner = rotated_rect(168, 168, 156, 116, -9)
    cv.poly(inner, PAPER)
    # A bone silhouette inside the portrait.
    a = math.radians(-9)
    bx, by = 168, 168
    for dx, dy, r in ((-34, -12, 17), (-34, 14, 17), (34, -12, 17),
                      (34, 14, 17)):
        cv.circle(bx + dx * math.cos(a) - dy * math.sin(a),
                  by + dx * math.sin(a) + dy * math.cos(a), r, GOLD_DARK)
    cv.line(bx - 36 * math.cos(a), by - 36 * math.sin(a),
            bx + 36 * math.cos(a), by + 36 * math.sin(a), 26, GOLD_DARK)

    # Wall clock, also crooked, on the other side.
    cv.circle(862, 158, 62, PAPER)
    cv.ring(862, 158, 62, 62, 9, FRAME)
    cv.line(862, 158, 862, 116, 8, INK)
    cv.line(862, 158, 894, 174, 8, INK)
    cv.circle(862, 158, 8, INK)

    # ---- sofa ----------------------------------------------------------
    cv.ellipse(512, 884, 452, 40, C("#8a5a33"))          # floor shadow
    cv.rrect(104, 338, 920, 700, 64, SOFA, outline=9)    # backrest
    cv.rrect(140, 376, 428, 648, 44, SOFA_LIGHT, outline=7)   # back cushion L
    cv.rrect(596, 376, 884, 648, 44, SOFA_LIGHT, outline=7)   # back cushion R
    # Centre back cushion: burst open behind the dog.
    cv.rrect(428, 376, 596, 648, 40, SOFA_DARK, outline=7)
    cv.rrect(104, 726, 920, 848, 30, SOFA, outline=9)    # base front
    cv.rrect(128, 636, 442, 752, 36, SOFA_LIGHT, outline=7)   # seat cushion L
    cv.rrect(582, 636, 896, 752, 36, SOFA_LIGHT, outline=7)   # seat cushion R
    cv.rrect(56, 492, 212, 820, 58, SOFA, outline=9)     # armrest L
    cv.rrect(812, 492, 968, 820, 58, SOFA, outline=9)    # armrest R
    cv.ellipse(134, 540, 62, 34, SOFA_LIGHT)
    cv.ellipse(890, 540, 62, 34, SOFA_LIGHT)
    for lx in (150, 842):                                # legs
        cv.rrect(lx, 840, lx + 34, 892, 8, FRAME, outline=6)

    # Torn centre cushion: jagged fabric flaps peeling away from the dog.
    flap_l = [(448, 596), (356, 536), (378, 612), (300, 588), (352, 668),
              (282, 686), (372, 738), (448, 720)]
    flap_r = [(576, 596), (668, 536), (646, 612), (724, 588), (672, 668),
              (742, 686), (652, 738), (576, 720)]
    # Eruption halo: fluff bursting out behind his shoulders.
    cv.cloud(322, 560, 1.0)
    cv.cloud(702, 560, 1.0)

    # Fluff drifts on the seat, either side of the throne.
    cv.cloud(272, 726, 1.05)
    cv.cloud(752, 726, 1.05)
    cv.cloud(212, 640, 0.8)
    cv.cloud(812, 640, 0.8)

    # Torn flaps LAST among the sofa layers, draped over the fluff, so the
    # jagged teal fabric reads clearly against the white eruption.
    for flap in (flap_l, flap_r):
        cv.poly(flap, SOFA)
        cv.polyline(flap, 8, INK, closed=True)
        inner = [(512 + (x - 512) * 0.80, 640 + (y - 640) * 0.80)
                 for x, y in flap]
        cv.poly(inner, SOFA_LINING)
        cv.polyline(inner, 4, INK, closed=True)
    # Burst seam stitches along the tear.
    for sx, sy in ((424, 580), (402, 632), (420, 686), (600, 580),
                   (622, 632), (604, 686)):
        cv.line(sx - 10, sy - 8, sx + 10, sy + 8, 6, INK)
    # One torn strip of cushion fabric ended up draped over the left
    # armrest, lining out, jagged end hanging down.
    drape = [(92, 518), (150, 496), (204, 500), (216, 556), (182, 544),
             (194, 612), (156, 586), (146, 650), (112, 598), (96, 640),
             (84, 566)]
    cv.poly(drape, SOFA)
    cv.polyline(drape, 7, INK, closed=True)
    drape_inner = [(150 + (x - 150) * 0.78, 566 + (y - 566) * 0.78)
                   for x, y in drape]
    cv.poly(drape_inner, SOFA_LINING)

    # ---- the dog -------------------------------------------------------
    # Feathered tail curling proudly out to his left (viewer's right).
    cv.blob(730, 712, 112, 52, GOLD, rot_deg=-32, wobble=0.22, phase=1.2,
            outline=8)
    cv.blob(748, 700, 88, 38, GOLD_DARK, rot_deg=-32, wobble=0.26, phase=2.4)
    # Feather strokes along the tail (no pale tip: it read as a bone).
    for tx, ty in ((700, 726), (742, 706), (782, 684)):
        cv.line(tx - 26, ty + 14, tx + 30, ty - 16, 6, GOLD_DEEP)

    # Haunches: a wide, settled, kingly base.
    cv.blob(512, 690, 196, 128, GOLD, wobble=0.03, outline=9)
    cv.blob(368, 724, 84, 76, GOLD, wobble=0.04, outline=8)   # thigh L
    cv.blob(656, 724, 84, 76, GOLD, wobble=0.04, outline=8)   # thigh R
    # Chest, upright and proud.
    cv.blob(512, 556, 138, 150, GOLD, wobble=0.02, outline=9)
    cv.blob(512, 590, 88, 118, CREAM, wobble=0.05, phase=0.8)  # chest feathering

    # Front legs: one neat, one planted possessively on the fluff mound.
    cv.rrect(428, 610, 484, 776, 26, GOLD, outline=8)
    cv.line(602, 650, 662, 734, 70, INK)
    cv.line(602, 650, 662, 734, 54, GOLD)
    cv.ellipse(456, 782, 46, 30, CREAM)                    # neat paw
    cv.ring(456, 782, 46, 30, 7, INK)
    for tx in (436, 456, 476):
        cv.line(tx, 766, tx, 788, 5, INK)
    cv.cloud(700, 786, 0.95)                               # the claimed mound
    cv.ellipse(676, 752, 50, 32, CREAM)                    # paw on the mound
    cv.ring(676, 752, 50, 32, 7, INK)
    for tx in (654, 676, 698):
        cv.line(tx, 736, tx, 760, 5, INK)

    # Ears first, framing the head: long, floppy, darker gold.
    cv.blob(372, 372, 58, 132, GOLD_DARK, rot_deg=10, wobble=0.07, phase=0.5,
            outline=8)
    cv.blob(652, 372, 58, 132, GOLD_DARK, rot_deg=-10, wobble=0.07, phase=2.0,
            outline=8)
    cv.blob(378, 396, 34, 96, GOLD_DEEP, rot_deg=10, wobble=0.09, phase=1.4)
    cv.blob(646, 396, 34, 96, GOLD_DEEP, rot_deg=-10, wobble=0.09, phase=0.2)
    # Feather strokes in the ears.
    for ex, sgn in ((372, 1), (652, -1)):
        for dy in (-56, -8, 42):
            cv.line(ex - 18 * sgn, 372 + dy, ex + 14 * sgn, 404 + dy, 6,
                    GOLD_DEEP)

    # Head, held high.
    cv.blob(512, 322, 158, 146, GOLD, wobble=0.02, outline=9)
    cv.blob(512, 238, 96, 52, GOLD, wobble=0.10, phase=0.6)   # crown fur
    # Cream muzzle, chin up.
    cv.ellipse(512, 398, 88, 58, CREAM)
    cv.ring(512, 398, 88, 58, 6, INK)
    cv.ellipse(512, 362, 36, 26, INK)                      # nose
    cv.ellipse(499, 353, 12, 7, C("#5a6a76"))              # nose shine
    cv.line(512, 388, 512, 406, 6, INK)
    # The smirk: flat and unbothered on one side, hooked up on the other.
    cv.polyline([(458, 424), (512, 418), (560, 420), (586, 404)], 8, INK)

    # Half-lidded side-eye at the viewer; one eyebrow raised.
    for ex in (448, 576):
        cv.ellipse(ex, 302, 31, 22, FLUFF)
        cv.ring(ex, 302, 31, 22, 6, INK)
        cv.circle(ex - 16, 308, 12, INK)                   # pupils slid left
        cv.circle(ex - 20, 303, 4, FLUFF)
        # Heavy, nearly straight eyelid: bored, not worried.
        lid = [(ex - 34, 296), (ex - 20, 278), (ex + 20, 278), (ex + 34, 296),
               (ex + 20, 300), (ex - 20, 300)]
        cv.poly(lid, GOLD_DARK)
        cv.polyline([(ex - 34, 297), (ex + 34, 297)], 8, INK)
    cv.polyline([(416, 258), (450, 252), (482, 256)], 9, GOLD_DEEP)  # brow L
    cv.polyline([(544, 240), (578, 232), (610, 240)], 9, GOLD_DEEP)  # brow R, raised

    # Collar and tag: a respectable citizen.
    cv.poly([(420, 432), (512, 454), (604, 432), (592, 470), (512, 490),
             (432, 470)], COLLAR)
    cv.polyline([(420, 432), (432, 470), (512, 490), (592, 470), (604, 432)],
                7, INK)
    cv.circle(512, 498, 19, TAG)
    cv.ring(512, 498, 19, 19, 6, INK)
    cv.circle(512, 492, 5, INK)

    # Damning evidence he is ignoring: fluff on his head and cheek.
    cv.tuft(452, 182, 1.25)
    cv.tuft(624, 404, 0.8)

    # ---- aftermath -----------------------------------------------------
    cv.tuft(210, 322, 0.85)
    cv.tuft(820, 314, 0.8)
    cv.tuft(306, 150, 0.65)
    cv.tuft(716, 140, 0.7)
    cv.tuft(128, 452, 0.8)
    cv.tuft(902, 448, 0.85)
    # Small bits of fluff still settling around him.
    for fx, fy, fr in ((262, 430, 10), (772, 424, 11),
                       (226, 560, 9), (806, 556, 10)):
        cv.circle(fx, fy, fr + 3.5, INK)
        cv.circle(fx, fy, fr, FLUFF)
    cv.cloud(238, 884, 1.0)                                # floor drifts
    cv.cloud(800, 888, 0.9)
    cv.cloud(512, 852, 0.75)

    # The sign, propped in the fluff. He has prepared a statement.
    cv.line(392, 946, 376, 990, 10, FRAME)
    cv.line(632, 946, 648, 990, 10, FRAME)
    cv.rrect(302, 866, 722, 954, 14, PAPER, outline=8)
    draw_text(cv, "IT WASN'T ME.", 512, 910, 5, INK)


def write_png(cv, path):
    """Box-downsample 2x -> 1024x1024 and write a PNG (zlib/struct)."""
    raw = bytearray()
    px = cv.px
    for y in range(SIZE):
        raw.append(0)  # filter: none
        row_top = (2 * y) * W * 3
        row_bot = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i = row_top + 2 * x * 3
            j = row_bot + 2 * x * 3
            raw += bytes((
                (px[i] + px[i + 3] + px[j] + px[j + 3]) // 4,
                (px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) // 4,
                (px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) // 4,
            ))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    cv = Canvas()
    draw_scene(cv)
    write_png(cv, out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
