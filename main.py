#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One original 1024x1024 cartoon PNG, standard library only.  A grey tabby
sits squarely on a keyboard, one paw still planted on the keys, the other
raised palm-out in denial, eyes wide and innocent, while the monitor
behind glows with rows of gibberish it has just typed.  Drawn at 2x with
a scanline rasteriser and box-downsampled; two runs write byte-identical
output.
"""
import math
import os
import struct
import sys
import zlib

S = 2
W = 1024 * S

INK = (40, 34, 52)
WALL_T = (88, 70, 110)
WALL_B = (122, 92, 122)
DESK = (150, 96, 62)
DESK_D = (118, 72, 44)
SCREEN = (178, 236, 248)
SCREEN_D = (120, 200, 228)
BEZEL = (44, 44, 64)
CAT = (148, 154, 172)
CAT_D = (104, 110, 132)
CAT_L = (196, 200, 216)
CREAM = (255, 250, 240)
PINK = (248, 158, 168)
KEY = (246, 242, 234)
KEY_D = (206, 200, 190)
KEYBOARD = (64, 64, 92)
KEYBOARD_D = (46, 46, 70)
CORAL = (240, 110, 88)
GOLD = (250, 196, 76)
TEAL = (52, 184, 188)
WHITE = (255, 255, 255)
GREEN = (96, 214, 140)


class Canvas:
    def __init__(self):
        self.rows = [bytearray(W * 3) for _ in range(W)]

    def span(self, y, x0, x1, c):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        self.rows[y][x0 * 3:(x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x * S, (x + w) * S - 1, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self.span(yy, cx - dx, cx + dx, c)
            return
        ca, sa = math.cos(rot), math.sin(rot)
        ey = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        a = (ca / rx) ** 2 + (sa / ry) ** 2
        for yy in range(int(cy - ey), int(cy + ey) + 1):
            dy = yy - cy
            b = 2 * dy * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
            cc = dy * dy * ((sa / rx) ** 2 + (ca / ry) ** 2) - 1
            disc = b * b - 4 * a * cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            self.span(yy, cx + (-b - sq) / (2 * a), cx + (-b + sq) / (2 * a), c)

    def poly(self, pts, c):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x0, y0 = p[i]
                x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], c)

    def rrect(self, x, y, w, h, r, c):
        pts = []
        for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r, y + r, 270),
                           (x + w - r, y + h - r, 0), (x + r, y + h - r, 90)):
            for a in range(a0, a0 + 91, 10):
                pts.append((cx + r * math.cos(math.radians(a)),
                            cy + r * math.sin(math.radians(a))))
        self.poly(pts, c)

    def line(self, p0, p1, width, c):
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(2, int(dist / max(2.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(p0[0] + (p1[0] - p0[0]) * t,
                         p0[1] + (p1[1] - p0[1]) * t,
                         width / 2, width / 2, c)

    def arc(self, cx, cy, rx, ry, a0, a1, width, c):
        steps = max(8, int(abs(a1 - a0) / 3))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev, pt, width, c)
            prev = pt


def oe(cv, cx, cy, rx, ry, c, rot=0.0, w=6):
    cv.ellipse(cx, cy, rx + w, ry + w, INK, rot)
    cv.ellipse(cx, cy, rx, ry, c, rot)


def sparkle(cv, cx, cy, r, c):
    cv.poly([(cx, cy - r), (cx + r * .2, cy - r * .2), (cx + r, cy),
             (cx + r * .2, cy + r * .2), (cx, cy + r),
             (cx - r * .2, cy + r * .2), (cx - r, cy),
             (cx - r * .2, cy - r * .2)], c)


# Tiny 5x7 pixel font, only the glyphs the gibberish needs.
FONT = {
    'a': ["01110", "00001", "01111", "10001", "10001", "10001", "01111"],
    's': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'd': ["00001", "00001", "01111", "10001", "10001", "10001", "01111"],
    'f': ["00111", "01000", "01000", "11110", "01000", "01000", "01000"],
    'g': ["01111", "10001", "10001", "01111", "00001", "10001", "01110"],
    'h': ["10000", "10000", "10110", "11001", "10001", "10001", "10001"],
    'j': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'k': ["10000", "10000", "10010", "10100", "11000", "10100", "10010"],
    'l': ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    'q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'w': ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    'e': ["01110", "10001", "10000", "11110", "10000", "10001", "01110"],
    'r': ["10110", "11001", "10000", "10000", "10000", "10000", "10000"],
    't': ["01000", "01000", "11100", "01000", "01000", "01001", "00110"],
    'y': ["10001", "10001", "10001", "01111", "00001", "00001", "01110"],
    'u': ["10001", "10001", "10001", "10001", "10001", "10011", "01101"],
    'i': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'o': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'p': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    'x': ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    'c': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'v': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'b': ["10000", "10000", "10110", "11001", "10001", "10001", "10110"],
    'n': ["10000", "10000", "10110", "11001", "10001", "10001", "10001"],
    'm': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    ';': ["00100", "00100", "00000", "00000", "00100", "00100", "01000"],
    ',': ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    ' ': ["00000"] * 7,
}


def text(cv, x, y, s, scale, c):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    cv.rect(cx + gx * scale, y + gy * scale, scale, scale, c)
        cx += 6 * scale


def draw():
    cv = Canvas()
    # Warm wall, then the desk.
    for y in range(1024):
        t = y / 1023
        c = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        cv.rect(0, y, 1024, 1, c)
    cv.rect(0, 742, 1024, 282, DESK)
    cv.rect(0, 742, 1024, 12, DESK_D)
    for x in range(-40, 1100, 170):
        cv.line((x, 1024), (x + 70, 754), 5, DESK_D)

    # ---- Monitor behind, glowing with fresh gibberish. ----
    cv.rrect(64, 44, 896, 512, 30, INK)
    cv.rrect(78, 58, 868, 484, 22, BEZEL)
    cv.rrect(100, 80, 824, 424, 14, SCREEN)
    cv.poly([(100, 504), (420, 80), (620, 80), (300, 504)], SCREEN_D)
    # Window dots and a title bar line.
    for i, c in enumerate((CORAL, GOLD, GREEN)):
        cv.ellipse(136 + i * 40, 112, 13, 13, c)
    cv.rrect(268, 102, 300, 20, 10, SCREEN_D)
    # Gibberish rows, left and right of where the cat's head will sit.
    ink_text = (38, 84, 110)
    rows = [
        "asdfghjkl;;;;", "qwertyuioppp", "zxcvbnm,,,,,,",
        "lkjhgfdsa;;;;", "poiuytrewq,,,", "mnbvcxz;;;;;;",
        "aaaaasssssddd", "ffffgggghhhhj",
    ]
    for i, row in enumerate(rows):
        y = 156 + i * 42
        text(cv, 124, y, row[:6], 4, ink_text)
        text(cv, 700, y, row[6:], 4, ink_text)
    # Blinking cursor block after the last burst.
    cv.rect(880, 452, 22, 34, ink_text)
    # Monitor stand, mostly hidden by the cat.
    cv.poly([(462, 556), (562, 556), (592, 660), (432, 660)], INK)
    cv.poly([(474, 556), (550, 556), (576, 648), (448, 648)], BEZEL)

    # ---- Keyboard in perspective across the desk. ----
    kb = [(118, 760), (906, 760), (972, 986), (52, 986)]
    cv.poly([(kb[0][0], kb[0][1] + 16), (kb[1][0], kb[1][1] + 16),
             kb[2], kb[3]], KEYBOARD_D)
    cv.poly(kb, INK)
    inner = [(136, 776), (888, 776), (946, 968), (78, 968)]
    cv.poly(inner, KEYBOARD)
    # Key rows: trapezoids that widen toward the viewer.
    pressed = {(1, 4), (1, 5), (2, 6), (0, 7), (3, 3)}
    for r in range(4):
        y0 = 792 + r * 44
        y1 = y0 + 34
        # Horizontal span of the board at this depth.
        t0 = (y0 - 776) / 192
        t1 = (y1 - 776) / 192
        lx0 = 136 + (78 - 136) * t0
        rx0 = 888 + (946 - 888) * t0
        lx1 = 136 + (78 - 136) * t1
        rx1 = 888 + (946 - 888) * t1
        n = 11
        for k in range(n):
            if r == 3 and 3 <= k <= 7:
                continue  # spacebar drawn below
            f0, f1 = k / n, (k + 1) / n
            pad = 5
            pts = [(lx0 + (rx0 - lx0) * f0 + pad, y0),
                   (lx0 + (rx0 - lx0) * f1 - pad, y0),
                   (lx1 + (rx1 - lx1) * f1 - pad, y1),
                   (lx1 + (rx1 - lx1) * f0 + pad, y1)]
            c = GOLD if (r, k) in pressed else KEY
            cv.poly(pts, INK)
            pts2 = [(x + (512 - x) * 0.03, y + (880 - y) * 0.05) for x, y in pts]
            cv.poly(pts2, c)
            # A faint glyph dash on each cap.
            mx = sum(p[0] for p in pts) / 4
            my = sum(p[1] for p in pts) / 4
            cv.line((mx - 9, my), (mx + 9, my), 5, KEY_D)
    # Spacebar, dented in the middle where the cat sits.
    cv.poly([(330, 924), (700, 924), (716, 958), (314, 958)], INK)
    cv.poly([(340, 930), (690, 930), (702, 952), (328, 952)], KEY)
    cv.ellipse(515, 941, 90, 9, KEY_D)

    # Mouse dangling off the desk edge by its cord, tail-adjacent.
    cv.arc(934, 700, 60, 90, -80, 160, 7, INK)
    oe(cv, 946, 806, 44, 58, CORAL, rot=0.15, w=6)
    cv.line((946, 756), (946, 800), 6, INK)
    cv.ellipse(946, 782, 9, 16, INK)

    # Tipped mug on its side, coffee puddle spreading: collateral damage.
    cv.ellipse(168, 724, 96, 20, (96, 54, 36))
    cv.ellipse(168, 720, 72, 14, (128, 76, 48))
    # Mug body lying sideways, open end facing left toward the puddle.
    cv.poly([(96, 640), (196, 656), (190, 724), (92, 712)], INK)
    cv.poly([(104, 648), (188, 662), (183, 716), (100, 706)], TEAL)
    cv.poly([(104, 648), (140, 654), (138, 710), (100, 706)], (32, 140, 156))
    oe(cv, 98, 677, 20, 38, (32, 140, 156), rot=0.12, w=6)
    cv.ellipse(98, 677, 11, 28, (96, 54, 36), rot=0.12)
    # Handle on top of the fallen mug.
    cv.arc(168, 646, 30, 24, 180, 360, 12, INK)
    cv.arc(168, 646, 30, 24, 180, 360, 6, TEAL)

    # ---- The cat, sitting squarely on the keyboard. ----
    # Tail curling around the right side, tip up, striped.
    cv.arc(700, 720, 210, 130, -30, 130, 56, INK)
    cv.arc(700, 720, 210, 130, -30, 130, 42, CAT)
    for a in (6, 40, 74, 108):
        x = 700 + 210 * math.cos(math.radians(a))
        y = 720 + 130 * math.sin(math.radians(a))
        cv.line((x - 6, y - 20), (x + 6, y + 20), 14, CAT_D)
    oe(cv, 884, 612, 38, 32, CAT_L, rot=0.6, w=6)
    # Body: a seated pear, belly cream.
    oe(cv, 512, 664, 196, 186, CAT, w=7)
    cv.ellipse(512, 706, 128, 132, CAT_L)
    cv.ellipse(512, 726, 96, 104, CREAM)
    # Side stripes.
    for sx, sy in ((372, 606), (360, 664), (652, 606), (664, 664)):
        sgn = -1 if sx < 512 else 1
        cv.line((sx, sy), (sx + sgn * 44, sy + 10), 15, CAT_D)
    # Haunches and back feet planted on the keys.
    oe(cv, 356, 796, 86, 62, CAT, rot=0.25, w=6)
    oe(cv, 668, 796, 86, 62, CAT, rot=-0.25, w=6)
    oe(cv, 330, 856, 66, 36, CAT_L, rot=0.12, w=6)
    oe(cv, 694, 856, 66, 36, CAT_L, rot=-0.12, w=6)
    for dx in (-34, -8, 18):
        cv.line((330 + dx, 832), (332 + dx, 856), 6, CAT_D)
        cv.line((694 - dx, 832), (692 - dx, 856), 6, CAT_D)
    # Left foreleg straight down, paw still planted on the keys.
    cv.line((428, 700), (404, 852), 62, INK)
    cv.line((428, 700), (404, 852), 48, CAT)
    oe(cv, 402, 866, 52, 34, CAT_L, w=6)
    for dx in (-28, 0, 28):
        cv.line((402 + dx, 844), (404 + dx, 868), 6, CAT_D)
    # Keys buckling under the planted paw.
    sparkle(cv, 322, 900, 15, GOLD)
    sparkle(cv, 486, 908, 12, GOLD)
    # Right foreleg raised, palm out: the denial.
    cv.line((596, 688), (716, 560), 62, INK)
    cv.line((596, 688), (716, 560), 48, CAT)
    oe(cv, 742, 522, 56, 62, CAT_L, rot=-0.25, w=6)
    # Toe beans on the raised paw.
    cv.ellipse(742, 540, 26, 20, PINK, rot=-0.25)
    for dx, dy in ((-34, -34), (-12, -46), (12, -46), (34, -32)):
        cv.ellipse(742 + dx, 522 + dy, 11, 14, PINK)
    # Denial motion arcs by the raised paw.
    for r in (86, 118):
        cv.arc(742, 522, r, r, -70, 30, 9, GOLD)

    # Head: big, round, caught.
    for pts in ([(362, 372), (384, 238), (478, 330)],
                [(546, 330), (640, 238), (662, 372)]):
        cv.poly(pts, INK)
        inner_e = [(x + (512 - x) * 0.16, y + (420 - y) * 0.16) for x, y in pts]
        cv.poly(inner_e, CAT)
        inner2 = [(x + (512 - x) * 0.36, y + (420 - y) * 0.36) for x, y in pts]
        cv.poly(inner2, PINK)
    oe(cv, 512, 438, 168, 148, CAT, w=7)
    cv.ellipse(512, 494, 116, 86, CAT_L)
    cv.ellipse(512, 518, 78, 56, CREAM)
    # Forehead stripes.
    for x in (462, 512, 562):
        cv.line((x, 310), (x, 362), 16, CAT_D)
    # Cheek stripes.
    for sx, sy in ((360, 456), (364, 496), (664, 456), (660, 496)):
        sgn = -1 if sx < 512 else 1
        cv.line((sx, sy), (sx + sgn * 42, sy + 8), 12, CAT_D)
    # Raised innocent brows.
    cv.arc(442, 392, 40, 26, 195, 345, 10, CAT_D)
    cv.arc(582, 392, 40, 26, 195, 345, 10, CAT_D)
    # Huge wide eyes, pupils slid up and away: who, me?
    oe(cv, 442, 442, 42, 50, WHITE, w=6)
    oe(cv, 582, 442, 42, 50, WHITE, w=6)
    cv.ellipse(424, 420, 19, 25, INK)
    cv.ellipse(564, 420, 19, 25, INK)
    cv.ellipse(418, 410, 7, 9, WHITE)
    cv.ellipse(558, 410, 7, 9, WHITE)
    cv.ellipse(432, 434, 4, 5, WHITE)
    cv.ellipse(572, 434, 4, 5, WHITE)
    # Nose and a tiny whistling o of a mouth.
    cv.poly([(494, 508), (530, 508), (512, 526)], INK)
    cv.poly([(498, 511), (526, 511), (512, 523)], PINK)
    oe(cv, 512, 552, 15, 18, (120, 52, 64), w=5)
    cv.ellipse(512, 560, 8, 7, PINK)
    # Whiskers, stiff with alarm.
    for y0, y1 in ((502, 490), (520, 524), (536, 552)):
        cv.line((420, y0), (318, y1), 5, INK)
        cv.line((604, y0), (706, y1), 5, INK)
    # Blush.
    cv.ellipse(404, 532, 28, 15, PINK)
    cv.ellipse(620, 532, 28, 15, PINK)
    # One innocent sweat drop, outlined so it reads on the screen glow.
    cv.ellipse(682, 396, 15, 21, INK)
    cv.ellipse(682, 396, 11, 17, (150, 224, 250))
    cv.ellipse(678, 389, 4, 7, WHITE)
    # Halo of innocence, tilted, slightly too small.
    cv.arc(512, 238, 92, 26, 0, 360, 13, INK)
    cv.arc(512, 238, 92, 26, 0, 360, 7, GOLD)
    sparkle(cv, 640, 214, 14, GOLD)
    sparkle(cv, 384, 222, 11, GOLD)
    # Keycaps popping off the board.
    for kx, ky, rot in ((252, 724, 0.4), (830, 724, -0.5), (262, 628, -0.3)):
        oe(cv, kx, ky, 30, 24, KEY, rot=rot, w=5)
        cv.line((kx - 10, ky), (kx + 10, ky), 5, KEY_D)
    return cv


def encode_png(cv):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0, r1 = cv.rows[2 * y], cv.rows[2 * y + 1]
        for x in range(1024):
            i = 6 * x
            raw += bytes((
                (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) // 4,
                (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) // 4,
                (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    data = encode_png(draw())
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()

# Design notes:
# The joke is the contradiction in one frame: the raised paw and
# the halo say "not me", the other paw still planted on the keys,
# the gibberish glowing on the monitor and the tipped mug say
# otherwise.  Pupils slid up and away sell the denial better than
# looking at the viewer, who is clearly the one who just walked in.
# The keyboard is drawn in perspective across the whole desk so
# "sitting on it" reads at thumbnail size, and the spacebar dents
# under the cat's weight.
# Gibberish is real home-row mash, split either side of the head
# so the face stays the focal point and the screen still tells
# its half of the story.
