#!/usr/bin/env python3
"""Draw one wordless visual-comedy picture, offline, stdlib only.

Scene: a round robot vacuum and one lone stubborn sock face off in a
western high-noon standoff on a living-room rug. Both wear cowboy
hats, the vacuum's side brush is splayed like a gunslinger's hand,
a dust-bunny tumbleweed rolls between them, and the wall clock says
noon. There is deliberately no text, caption, letter or number
anywhere in the picture.

The image is rasterised by hand into a 1024x1024 RGB buffer and
encoded as PNG with zlib, so the program needs no third-party
packages and no network, and always produces identical bytes.
"""

import math
import os
import struct
import zlib

W = H = 1024

# Palette: warm living room, dusty western light.
WALL_TOP = (246, 226, 188)
WALL_BOT = (232, 199, 152)
WAINSCOT = (196, 152, 104)
FLOOR_A = (168, 116, 72)
FLOOR_B = (150, 100, 60)
RUG_RED = (168, 52, 48)
RUG_DARK = (128, 36, 38)
RUG_CREAM = (240, 214, 170)
RUG_TEAL = (52, 110, 108)
INK = (43, 32, 28)
VAC_BODY = (38, 52, 58)
VAC_TOP = (62, 84, 92)
VAC_BAND = (24, 34, 40)
VAC_GLOW = (255, 176, 66)
HAT = (122, 78, 44)
HAT_DARK = (92, 56, 30)
SOCK = (248, 244, 236)
SOCK_SHADE = (222, 214, 200)
STRIPE = (198, 54, 52)
DUST = (214, 188, 152)
CACTUS = (74, 138, 84)
POT = (176, 92, 58)
SUN = (255, 214, 110)
SKY = (178, 222, 238)


class Canvas:
    """A tiny RGB rasteriser: scanline fills and thick strokes."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def hline(self, x0, x1, y, color):
        y = int(round(y))
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = bytes(color) * (x1 - x0 + 1)
        i = (y * self.w + x0) * 3
        self.px[i:i + len(row)] = row

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self.hline(x0, x1, y, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-int(ry), int(ry) + 1):
            t = 1.0 - (dy / ry) ** 2
            if t < 0:
                continue
            dx = rx * math.sqrt(t)
            self.hline(cx - dx, cx + dx, cy + dy, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.hline(nodes[i], nodes[i + 1], y, color)

    def line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width / 3.0)))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def polyline(self, points, width, color, close=False):
        pts = list(points) + ([points[0]] if close else [])
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def blend(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_room(c):
    # Wall with a soft vertical gradient.
    for y in range(0, 640):
        c.hline(0, W - 1, y, blend(WALL_TOP, WALL_BOT, y / 640))
    # Wainscot rail and panels.
    c.rect(0, 560, W - 1, 640, WAINSCOT)
    c.rect(0, 552, W - 1, 566, blend(WAINSCOT, INK, 0.25))
    for x in range(40, W, 170):
        c.polyline([(x, 584), (x + 120, 584), (x + 120, 626), (x, 626)],
                   5, blend(WAINSCOT, INK, 0.2), close=True)
    # Wooden floor planks running away from the viewer.
    for y in range(640, H):
        c.hline(0, W - 1, y, blend(FLOOR_A, FLOOR_B, (y - 640) / 384))
    for i, y in enumerate(range(668, H, 52)):
        c.line(0, y, W - 1, y, 4, blend(FLOOR_B, INK, 0.35))
    for x in range(-200, W + 200, 150):
        c.line(x, 640, x - 90, H - 1, 4, blend(FLOOR_B, INK, 0.3))
    # Window behind the duel: high-noon sun, no numbers, no words.
    c.rect(392, 66, 632, 330, blend(HAT, INK, 0.15))
    c.rect(408, 82, 616, 314, SKY)
    c.circle(512, 150, 52, SUN)
    c.circle(512, 150, 66, blend(SUN, SKY, 0.55))
    c.circle(512, 150, 52, SUN)
    c.ellipse(452, 262, 74, 26, (244, 248, 248))
    c.ellipse(572, 238, 64, 22, (244, 248, 248))
    c.rect(502, 82, 522, 314, blend(HAT, INK, 0.15))
    c.rect(408, 188, 616, 204, blend(HAT, INK, 0.15))
    # Curtains pulled to the sides like theatre drapes.
    for side in (0, 1):
        x = 392 if side == 0 else 632
        sgn = 1 if side == 0 else -1
        c.polygon([(x, 60), (x + sgn * 58, 60), (x + sgn * 34, 200),
                   (x + sgn * 52, 340), (x, 340)], RUG_DARK)
    # Sunlight pool spilling onto the rug between the duellists.
    c.polygon([(430, 640), (594, 640), (690, 900), (334, 900)],
              blend(FLOOR_A, SUN, 0.35))


def draw_rug(c):
    cx, cy = 512, 806
    # Fringe first, peeking out at both ends.
    for i in range(-6, 7):
        y = cy + i * 20
        c.line(cx - 462, y, cx - 498, y, 6, RUG_CREAM)
        c.line(cx + 462, y, cx + 498, y, 6, RUG_CREAM)
    c.ellipse(cx, cy, 478, 168, RUG_DARK)
    c.ellipse(cx, cy, 462, 156, RUG_RED)
    c.ellipse(cx, cy, 408, 132, RUG_CREAM)
    c.ellipse(cx, cy, 392, 122, RUG_TEAL)
    c.ellipse(cx, cy, 330, 98, RUG_RED)
    c.ellipse(cx, cy, 210, 60, RUG_CREAM)
    c.ellipse(cx, cy, 196, 52, RUG_DARK)
    # Diamond motifs around the border ring (pure pattern, no glyphs).
    for k in range(24):
        a = k * math.tau / 24
        x = cx + 435 * math.cos(a)
        y = cy + 144 * math.sin(a)
        c.polygon([(x, y - 13), (x + 13, y), (x, y + 13), (x - 13, y)],
                  RUG_CREAM)


def draw_clock_and_poster(c):
    # Wall clock with both hands straight up: high noon.
    c.circle(150, 170, 74, HAT_DARK)
    c.circle(150, 170, 62, (250, 246, 238))
    for k in range(12):
        a = k * math.tau / 12
        c.line(150 + 48 * math.cos(a), 170 + 48 * math.sin(a),
               150 + 56 * math.cos(a), 170 + 56 * math.sin(a), 6, INK)
    c.line(150, 170, 150, 122, 9, INK)
    c.line(150, 170, 150, 132, 13, INK)
    c.circle(150, 170, 9, STRIPE)
    # Blank wanted poster: only a sock silhouette, never any writing.
    c.rect(806, 96, 946, 306, blend(HAT, INK, 0.2))
    c.rect(818, 108, 934, 294, (238, 222, 190))
    sock = [(862, 140), (902, 140), (902, 216), (896, 238), (852, 252),
            (844, 236), (862, 222)]
    c.polygon(sock, blend(INK, (238, 222, 190), 0.25))
    # Sheriff star under the silhouette instead of any writing.
    star = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 20 if k % 2 == 0 else 9
        star.append((876 + r * math.cos(a), 272 + r * math.sin(a)))
    c.polygon(star, blend(VAC_GLOW, INK, 0.2))


def draw_cactus(c):
    # A houseplant cactus standing in for the desert, far left.
    c.polygon([(66, 596), (150, 596), (138, 668), (78, 668)], POT)
    c.rect(60, 578, 156, 600, blend(POT, INK, 0.2))
    c.ellipse(108, 492, 30, 96, CACTUS)
    c.ellipse(58, 500, 17, 46, CACTUS)
    c.ellipse(158, 488, 17, 52, CACTUS)
    c.line(58, 538, 92, 538, 24, CACTUS)
    c.line(158, 532, 124, 532, 24, CACTUS)
    c.line(108, 410, 108, 566, 6, blend(CACTUS, (255, 255, 255), 0.25))
    for x, y in [(94, 440), (122, 480), (96, 530), (56, 486), (160, 472),
                 (120, 420), (58, 516), (158, 506)]:
        c.circle(x, y, 4, blend(CACTUS, INK, 0.45))


def draw_hat(c, cx, cy, scale, tilt):
    # Cowboy hat: wide brim, pinched crown, dark band. Tilt in radians
    # is faked by shifting the crown sideways.
    shift = int(tilt * 60)
    c.ellipse(cx, cy, int(150 * scale), int(30 * scale), HAT_DARK)
    c.ellipse(cx, cy - int(6 * scale), int(146 * scale), int(28 * scale), HAT)
    crown = [(cx - int(78 * scale) + shift, cy - int(8 * scale)),
             (cx - int(58 * scale) + shift, cy - int(96 * scale)),
             (cx - int(18 * scale) + shift, cy - int(112 * scale)),
             (cx + int(30 * scale) + shift, cy - int(104 * scale)),
             (cx + int(66 * scale) + shift, cy - int(84 * scale)),
             (cx + int(80 * scale) + shift, cy - int(8 * scale))]
    c.polygon(crown, HAT)
    c.polyline(crown, 6, HAT_DARK)
    band = [(cx - int(80 * scale) + shift, cy - int(26 * scale)),
            (cx + int(82 * scale) + shift, cy - int(26 * scale)),
            (cx + int(80 * scale) + shift, cy - int(8 * scale)),
            (cx - int(78 * scale) + shift, cy - int(8 * scale))]
    c.polygon(band, RUG_DARK)


def draw_vacuum(c):
    cx, cy = 282, 700
    # Ground shadow and dust puffs kicked up behind it.
    c.ellipse(cx + 6, cy + 98, 178, 24, blend(RUG_RED, INK, 0.25))
    for x, y, r in [(96, 742, 34), (66, 706, 26), (122, 688, 22),
                    (88, 776, 28)]:
        c.circle(x, y, r, DUST)
        c.circle(x - 6, y - 8, r // 2, blend(DUST, (255, 255, 255), 0.4))
    # Scuff arcs on the rug showing it braked to a halt.
    c.arc(cx - 40, cy + 96, 150, 30, math.pi * 0.15, math.pi * 0.8, 7,
          blend(RUG_RED, INK, 0.35))
    # Round body: dark shell, lighter top deck, bumper band.
    c.ellipse(cx, cy, 198, 104, INK)
    c.ellipse(cx, cy - 8, 192, 100, VAC_BODY)
    c.ellipse(cx, cy - 44, 168, 74, VAC_TOP)
    c.ellipse(cx, cy - 52, 132, 54, blend(VAC_TOP, (255, 255, 255), 0.14))
    c.arc(cx, cy - 6, 188, 96, math.pi * 0.08, math.pi * 0.92, 26, VAC_BAND)
    c.arc(cx, cy - 44, 150, 62, math.pi * 1.05, math.pi * 1.7, 10,
          blend(VAC_TOP, (255, 255, 255), 0.35))
    # Power button glowing on the top deck.
    c.circle(cx - 118, cy - 58, 17, INK)
    c.circle(cx - 118, cy - 58, 11, VAC_GLOW)
    # Lidar turret with a glowing amber eye-slit, clear of the hat.
    c.ellipse(cx - 148, cy - 74, 46, 27, INK)
    c.ellipse(cx - 148, cy - 82, 42, 25, VAC_BAND)
    c.ellipse(cx - 148, cy - 86, 26, 11, VAC_GLOW)
    # Angry eyes on the front band, glaring right at the sock.
    for ex in (cx + 66, cx + 128):
        c.circle(ex, cy + 18, 27, (250, 250, 248))
        c.circle(ex + 11, cy + 20, 12, INK)
        c.circle(ex + 15, cy + 15, 4, (255, 255, 255))
    c.line(cx + 36, cy - 22, cx + 88, cy - 2, 13, INK)    # left brow
    c.line(cx + 158, cy - 22, cx + 106, cy - 2, 13, INK)  # right brow
    # Grim little grille mouth, pale against the dark shell.
    c.arc(cx + 97, cy + 58, 32, 15, math.pi * 1.12, math.pi * 1.88, 8,
          blend(VAC_TOP, (255, 255, 255), 0.55))
    # Side brush splayed like a gunslinger's hand over its holster,
    # low and clear of the face so the fingers read at a glance.
    hx, hy = cx + 196, cy + 84
    for ang in (-1.05, -0.55, -0.05, 0.45, 0.95):
        ex = hx + 82 * math.cos(ang)
        ey = hy + 82 * math.sin(ang) + 14
        c.line(hx, hy, ex, ey, 12, VAC_GLOW)
        c.circle(ex, ey, 11, blend(VAC_GLOW, INK, 0.25))
    c.circle(hx, hy, 24, INK)
    c.circle(hx, hy, 17, VAC_BAND)
    # Sweat drop of pure tension.
    c.polygon([(cx + 168, cy - 128), (cx + 186, cy - 92),
               (cx + 150, cy - 92)], SKY)
    c.circle(cx + 168, cy - 92, 18, SKY)
    draw_hat(c, cx + 22, cy - 122, 0.92, -0.18)


def draw_sock(c):
    # One lone sock standing its ground, toe pointed at the vacuum.
    c.ellipse(796, 740, 128, 20, blend(RUG_RED, INK, 0.25))
    for x, y, r in [(916, 780, 26), (946, 744, 20), (900, 742, 18)]:
        c.circle(x, y, r, DUST)
    body = [(768, 372), (868, 372), (868, 612), (862, 664),
            (800, 700), (716, 714), (672, 700), (668, 664),
            (706, 632), (762, 612), (768, 560)]
    c.polygon([(x + 7, y + 8) for x, y in body], blend(SOCK_SHADE, INK, 0.35))
    c.polygon(body, SOCK)
    c.ellipse(690, 682, 34, 34, SOCK)          # rounded toe cap
    c.ellipse(852, 640, 30, 44, SOCK)          # heel bulge
    c.polyline(body, 7, blend(SOCK_SHADE, INK, 0.45), close=True)
    # Cuff with two red stripes, the sock's uniform.
    c.rect(768, 372, 868, 448, SOCK_SHADE)
    c.rect(768, 388, 868, 408, STRIPE)
    c.rect(768, 420, 868, 440, STRIPE)
    c.polyline([(768, 372), (868, 372), (868, 448), (768, 448)], 7,
               blend(SOCK_SHADE, INK, 0.45), close=True)
    # Heel and toe patches in stripe red, kept small so the sock
    # shape stays readable.
    c.ellipse(856, 646, 17, 30, STRIPE)
    c.ellipse(682, 686, 19, 22, STRIPE)
    # Stubborn face high on the leg, glaring left, chin up.
    for ex in (792, 836):
        c.circle(ex, 512, 21, (255, 255, 255))
        c.circle(ex - 9, 514, 9, INK)
        c.circle(ex - 12, 510, 3, (255, 255, 255))
    c.line(768, 478, 806, 492, 11, INK)
    c.line(860, 478, 822, 492, 11, INK)
    c.arc(814, 552, 26, 13, math.pi * 1.15, math.pi * 1.85, 8, INK)
    # Arms akimbo: thin lines with mitten hands on hips.
    c.line(772, 548, 724, 606, 13, blend(SOCK_SHADE, INK, 0.3))
    c.line(724, 606, 762, 640, 13, blend(SOCK_SHADE, INK, 0.3))
    c.circle(762, 640, 15, SOCK)
    c.line(864, 548, 912, 600, 13, blend(SOCK_SHADE, INK, 0.3))
    c.line(912, 600, 876, 638, 13, blend(SOCK_SHADE, INK, 0.3))
    c.circle(876, 638, 15, SOCK)
    # A lint-ball holster at its hip, because of course.
    c.ellipse(884, 664, 30, 22, HAT_DARK)
    c.circle(884, 650, 17, DUST)
    # Sweat drop, mirroring the vacuum's.
    c.polygon([(736, 430), (752, 462), (720, 462)], SKY)
    c.circle(736, 462, 16, SKY)
    draw_hat(c, 818, 366, 0.72, 0.22)


def draw_tumbleweed(c):
    # Dust-bunny tumbleweed rolling through the middle of the duel.
    cx, cy, r = 566, 756, 40
    c.ellipse(cx, cy + 40, 46, 10, blend(RUG_RED, INK, 0.38))
    for k in range(14):
        a = k * math.tau / 14
        c.arc(cx, cy, r, r, a, a + 2.2, 6, blend(DUST, INK, 0.3))
    for k in range(10):
        a = k * math.tau / 10 + 0.3
        c.arc(cx, cy, r * 0.62, r * 0.62, a, a + 2.6, 5,
              blend(DUST, INK, 0.45))
    c.circle(cx, cy, 10, blend(DUST, INK, 0.35))
    # Motion puffs trailing behind it.
    for x, y, rr in [(500, 782, 15), (470, 766, 11), (444, 782, 8)]:
        c.circle(x, y, rr, blend(DUST, RUG_RED, 0.35))


def draw_tension(c):
    # Radiating tension ticks in the gap between the duellists.
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.32
        x0 = 512 + 44 * math.cos(a)
        y0 = 520 + 44 * math.sin(a)
        x1 = 512 + 74 * math.cos(a)
        y1 = 520 + 74 * math.sin(a)
        c.line(x0, y0, x1, y1, 8, blend(STRIPE, INK, 0.15))


def encode_png(c):
    raw = bytearray()
    stride = c.w * 3
    for y in range(c.h):
        raw.append(0)
        raw += c.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    c = Canvas(W, H)
    draw_room(c)
    draw_clock_and_poster(c)
    draw_cactus(c)
    draw_rug(c)
    draw_tension(c)
    draw_tumbleweed(c)
    draw_vacuum(c)
    draw_sock(c)
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "entry.png"), "wb") as fh:
        fh.write(encode_png(c))


if __name__ == "__main__":
    main()
