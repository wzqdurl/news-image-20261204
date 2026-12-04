#!/usr/bin/env python3
"""
THE WORLD IN ONE DAY - Friday 4 December 2026
Dense newspaper front page drawn entirely in code (stdlib only).

Writes entry.png (1024x1024, < 1 MiB), deterministic: same bytes every run.
No network, no external files read at runtime, no timestamps, no randomness.

Layout (1024 x 1024):
  masthead ......... y   0 -  56
  numbers strip .... y  56 -  96
  13 panels ........ y  96 - 596   (lead spans 2x2, 12 small panels)
  ALSO band ........ y 596 - 712   (23 one-liners, 2 columns)
  world map ........ y 712 - 868   (13 pins)
  DATE CHECK ....... y 868 - 984   (12 items, NOT 4 Dec news)
  sources line ..... y 984 - 1024
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (245, 239, 224)   # newsprint cream
INK = (26, 26, 26)        # near-black
RED = (163, 59, 46)       # headline accent / pins
BLUE = (31, 78, 121)      # steel blue
GRAY = (112, 108, 98)     # muted gray
LIGHT = (231, 224, 206)   # light panel tint
LAND = (214, 205, 180)    # map land
SKY = (205, 218, 228)     # scene sky
SEA = (168, 190, 205)     # scene sea
ORANGE = (214, 120, 40)
YELLOW = (232, 196, 80)
GREEN = (74, 110, 68)
DARK = (52, 52, 52)

# ---------------------------------------------------------------- 5x7 font
# Every glyph is 7 rows of 5 pixels ('1' = on). Uppercase only; all text is
# normalised to upper case before rendering.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "00000", "01100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "01100", "01000"),
    '-': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "'": ("00100", "00100", "00000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00000", "00100", "11111", "00100", "00000", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '~': ("00000", "00000", "01101", "10110", "00000", "00000", "00000"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}

CHAR_W, CHAR_H = 6, 7  # 5 px glyph + 1 px spacing, 7 px tall


def normalize(text):
    """Upper-case and fold stray punctuation into glyphs we own."""
    out = []
    for ch in text:
        if ch in ("\u2014", "\u2013", "\u2011"):
            out.append('-')
        elif ch in ("\u2018", "\u2019", "\u201b"):
            out.append("'")
        elif ch in ("\u201c", "\u201d"):
            out.append('"')
        elif ch == "\u00b7":
            out.append('|')
        else:
            out.append(ch.upper())
    return ''.join(out)


def text_width(text, scale):
    text = normalize(text)
    if not text:
        return 0
    return len(text) * CHAR_W * scale - scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bg[0] for _ in range(w * h))  # placeholder
        # build RGB buffer properly
        self.buf = bytearray(w * h * 3)
        for i in range(w * h):
            self.buf[i * 3] = bg[0]
            self.buf[i * 3 + 1] = bg[1]
            self.buf[i * 3 + 2] = bg[2]
        self.clip = None            # (x, y, w, h) or None
        self.clip_violations = 0    # draw attempts outside the active clip
        self.text_boxes = []        # (x, y, w, h, label) for overlap checks

    def px(self, x, y, color):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        if self.clip is not None:
            cx, cy, cw, ch = self.clip
            if not (cx <= x < cx + cw and cy <= y < cy + ch):
                self.clip_violations += 1
                return
        i = (y * self.w + x) * 3
        self.buf[i] = color[0]
        self.buf[i + 1] = color[1]
        self.buf[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, color)

    def rect(self, x, y, w, h, color, lw=1):
        for t in range(lw):
            for xx in range(x, x + w):
                self.px(xx, y + t, color)
                self.px(xx, y + h - 1 - t, color)
            for yy in range(y, y + h):
                self.px(x + t, yy, color)
                self.px(x + w - 1 - t, yy, color)

    def hline(self, x, y, w, color):
        for xx in range(x, x + w):
            self.px(xx, y, color)

    def vline(self, x, y, h, color):
        for yy in range(y, y + h):
            self.px(x, yy, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.px(xx, yy, color)

    def triangle(self, p0, p1, p2, color):
        self.poly([p0, p1, p2], color)

    def poly(self, pts, color):
        """Scanline fill for a simple polygon (integer points)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa, xb = int(xs[i] + 0.5), int(xs[i + 1] + 0.5)
                for xx in range(xa, xb + 1):
                    self.px(xx, y, color)

    # ------------------------------------------------------------- text
    def draw_char(self, x, y, ch, scale, color):
        glyph = FONT[ch]
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    for dy in range(scale):
                        for dx in range(scale):
                            self.px(x + col * scale + dx,
                                    y + row * scale + dy, color)

    def draw_text(self, x, y, text, scale, color, label=""):
        """Draw one line; register its box for the overlap check."""
        text = normalize(text)
        for i, ch in enumerate(text):
            if ch not in FONT:
                raise SystemExit("GLYPH MISSING: %r in %r" % (ch, text))
            self.draw_char(x + i * CHAR_W * scale, y, ch, scale, color)
        w = text_width(text, scale)
        self.text_boxes.append((x, y, w, CHAR_H * scale, label or text[:24]))
        return w

    def wrap(self, text, max_px, scale):
        """Greedy word wrap; returns a list of lines (never empty)."""
        text = normalize(text)
        max_chars = max(1, max_px // (CHAR_W * scale))
        words = text.split(' ')
        lines, cur = [], ''
        for word in words:
            # hard-split an over-long word
            while len(word) > max_chars:
                if cur:
                    lines.append(cur)
                    cur = ''
                lines.append(word[:max_chars])
                word = word[max_chars:]
            cand = (cur + ' ' + word).strip() if cur else word
            if len(cand) <= max_chars:
                cur = cand
            else:
                lines.append(cur)
                cur = word
        if cur or not lines:
            lines.append(cur)
        return lines


# ---------------------------------------------------------------- PNG
def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(ctype, data):
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(
            ">I", zlib.crc32(c) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                      8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- scenes
# Each scene draws inside rect (x, y, w, h) with clipping on; anything that
# tries to leave the rect is counted as a clip violation (self-check).

def _sky(c, x, y, w, h, color=SKY):
    c.fill_rect(x, y, w, h, color)


def scene_naval(c, x, y, w, h):
    """Saudi naval base: sea, warship, explosion, base buildings."""
    _sky(c, x, y, w, h)
    c.fill_rect(x, y + int(h * 0.62), w, h - int(h * 0.62), SEA)
    # base buildings on the shore (left)
    c.fill_rect(x + 2, y + int(h * 0.42), 16, int(h * 0.20), DARK)
    c.fill_rect(x + 20, y + int(h * 0.48), 12, int(h * 0.14), GRAY)
    c.fill_rect(x + 4, y + int(h * 0.42) - 6, 3, 6, DARK)  # mast
    # warship (centre-right)
    hx, hy = x + int(w * 0.42), y + int(h * 0.62)
    c.poly([(hx, hy), (hx + int(w * 0.42), hy),
            (hx + int(w * 0.36), hy + 7), (hx + 4, hy + 7)], DARK)
    c.fill_rect(hx + 8, hy - 8, 22, 8, DARK)               # superstructure
    c.fill_rect(hx + 16, hy - 14, 3, 6, DARK)              # funnel/mast
    # explosion burst above the base
    ex, ey = x + 10, y + int(h * 0.30)
    for r, col in ((9, ORANGE), (6, YELLOW), (3, RED)):
        c.circle(ex, ey, r, col)
    c.circle(ex + 12, ey - 4, 5, GRAY)                     # smoke
    c.circle(ex - 6, ey - 7, 3, GRAY)
    c.circle(ex + 5, ey + 5, 4, ORANGE)


def scene_volcano(c, x, y, w, h):
    """Shiveluch: mountain, ash column, red aviation alert glow."""
    _sky(c, x, y, w, h, (228, 196, 168))
    mx, my = x + w // 2, y + h - 2
    c.poly([(x + int(w * 0.22), y + h - 2), (mx, y + int(h * 0.30)),
            (x + int(w * 0.78), y + h - 2)], (74, 62, 58))
    c.poly([(mx - 7, y + int(h * 0.30) + 6), (mx, y + int(h * 0.30)),
            (mx + 7, y + int(h * 0.30) + 6)], (245, 239, 224))  # snow cap
    # glowing crater
    c.circle(mx, y + int(h * 0.30) + 4, 4, RED)
    # ash column rising, widening
    cx = mx
    for dy, r in ((0, 4), (-5, 4), (-9, 5), (-13, 6)):
        yy = y + int(h * 0.30) + dy
        if yy - r < y + 1:
            break
        c.circle(cx, yy, r, (96, 88, 84))
    c.circle(cx + 6, y + 6, 5, (96, 88, 84))
    c.circle(cx - 6, y + 8, 4, (120, 112, 106))
    # lava streaks
    c.line(mx - 2, y + int(h * 0.30) + 6, mx - 8, y + h - 4, ORANGE)
    c.line(mx + 3, y + int(h * 0.30) + 6, mx + 9, y + h - 4, ORANGE)


def scene_fire(c, x, y, w, h):
    """Sarov: research-centre building in flames, smoke."""
    _sky(c, x, y, w, h, (226, 214, 196))
    bx, by = x + 6, y + int(h * 0.45)
    bw, bh = w - 12, h - int(h * 0.45) - 2
    c.fill_rect(bx, by, bw, bh, DARK)
    c.fill_rect(bx - 2, by - 3, bw + 4, 3, INK)             # roof slab
    for i in range(4):                                      # windows
        c.fill_rect(bx + 4 + i * 9, by + 5, 5, 5, YELLOW)
    # flames licking from the roof
    fx = bx + bw // 2
    c.triangle((fx - 12, by - 2), (fx - 3, by - 11), (fx + 2, by - 2), ORANGE)
    c.triangle((fx - 2, by - 2), (fx + 5, by - 9), (fx + 12, by - 2), YELLOW)
    c.triangle((fx + 8, by - 2), (fx + 13, by - 8), (fx + 18, by - 2), ORANGE)
    # smoke
    c.circle(fx - 8, by - 12, 3, GRAY)
    c.circle(fx + 2, by - 13, 3, (140, 134, 124))
    c.circle(fx + 10, by - 11, 2, GRAY)


def scene_riots(c, x, y, w, h):
    """Papua: street, burning barricade, crowd (no faces)."""
    _sky(c, x, y, w, h, (232, 200, 170))
    c.fill_rect(x, y + int(h * 0.55), w, h - int(h * 0.55), (120, 112, 100))
    # buildings both sides
    c.fill_rect(x + 2, y + int(h * 0.28), 14, int(h * 0.27), DARK)
    c.fill_rect(x + w - 16, y + int(h * 0.22), 14, int(h * 0.33), DARK)
    c.fill_rect(x + 4, y + int(h * 0.32), 3, 3, YELLOW)
    c.fill_rect(x + w - 12, y + int(h * 0.26), 3, 3, YELLOW)
    # barricade fire (centre)
    fx, fy = x + w // 2, y + int(h * 0.62)
    c.fill_rect(fx - 12, fy, 24, 4, DARK)
    c.triangle((fx - 8, fy), (fx - 2, fy - 12), (fx + 3, fy), ORANGE)
    c.triangle((fx, fy), (fx + 5, fy - 9), (fx + 10, fy), YELLOW)
    c.circle(fx - 4, fy - 14, 4, GRAY)
    # crowd: rows of heads + shoulders, no faces
    for i in range(7):
        hx = x + 6 + i * 8
        hy = y + int(h * 0.78)
        c.circle(hx, hy, 3, INK)
        c.fill_rect(hx - 3, hy + 3, 6, 5, (60 + (i % 3) * 20, 50, 44))
    for i in range(5):
        hx = x + 12 + i * 9
        hy = y + int(h * 0.84)
        c.circle(hx, hy, 3, DARK)
        c.fill_rect(hx - 3, hy + 3, 6, 3, RED if i % 2 else BLUE)


def scene_parliament(c, x, y, w, h):
    """Israel: parliament building with dome and columns."""
    _sky(c, x, y, w, h)
    bx, by = x + 4, y + int(h * 0.45)
    bw, bh = w - 8, h - int(h * 0.45) - 2
    c.fill_rect(bx, by, bw, bh, LIGHT)
    c.rect(bx, by, bw, bh, INK)
    # pediment + dome
    c.triangle((bx + bw // 2 - 14, by), (bx + bw // 2, by - 12),
               (bx + bw // 2 + 14, by), INK)
    c.circle(bx + bw // 2, by - 10, 4, BLUE)
    # columns
    for i in range(5):
        cx = bx + 6 + i * ((bw - 12) // 4)
        c.fill_rect(cx, by + 8, 3, bh - 12, INK)
    # steps
    c.fill_rect(bx - 2, by + bh, bw + 4, 2, INK)
    # flags (plain, no logos)
    c.vline(bx + 2, by - 16, 16, INK)
    c.fill_rect(bx + 3, by - 16, 8, 5, BLUE)
    c.vline(bx + bw - 3, by - 16, 16, INK)
    c.fill_rect(bx + bw - 11, by - 16, 8, 5, RED)


def scene_jobs(c, x, y, w, h):
    """US jobs: descending bar chart with a red down arrow."""
    c.fill_rect(x, y, w, h, PAPER)
    ox, oy = x + 6, y + h - 8
    c.line(ox, y + 4, ox, oy, INK)                         # y axis
    c.line(ox, oy, x + w - 4, oy, INK)                     # x axis
    bars = [30, 26, 21, 14, 6]
    bw = (w - 16) // len(bars)
    for i, v in enumerate(bars):
        bx = ox + 3 + i * bw
        bh = int(v * (h - 16) / 32)
        c.fill_rect(bx, oy - bh, bw - 3, bh, BLUE if i < 4 else RED)
    # red down arrow over the last bars
    ax, ay = x + w - 16, y + 6
    c.line(ax, ay, ax + 9, ay + 9, RED)
    c.line(ax + 9, ay + 9, ax + 9, ay + 14, RED)
    c.triangle((ax + 5, ay + 14), (ax + 13, ay + 14), (ax + 9, ay + 19), RED)


def scene_market(c, x, y, w, h):
    """Markets: falling line chart, candlesticks, coin."""
    c.fill_rect(x, y, w, h, PAPER)
    ox, oy = x + 6, y + h - 8
    c.line(ox, y + 4, ox, oy, INK)
    c.line(ox, oy, x + w - 4, oy, INK)
    pts = [(ox + 2, y + 8), (ox + 12, y + 12), (ox + 22, y + 10),
           (ox + 32, y + 18), (ox + 42, y + 16), (ox + 52, y + 26),
           (ox + 62, y + 30)]
    for a, b in zip(pts, pts[1:]):
        c.line(a[0], a[1], b[0], b[1], RED)
    for (px, py) in pts:
        c.circle(px, py, 2, RED)
    # candlesticks (right side)
    for i, (ch, cl) in enumerate(((10, 18), (16, 26), (22, 32))):
        cx = x + w - 24 + i * 8
        c.fill_rect(cx, y + ch, 5, cl - ch, DARK if i % 2 else RED)
        c.vline(cx + 2, y + ch - 3, 3, DARK)
        c.vline(cx + 2, y + cl, 2, DARK)
    # gold coin
    c.circle(x + 12, y + h - 14, 5, YELLOW)
    c.circle(x + 12, y + h - 14, 3, ORANGE)


def scene_bank(c, x, y, w, h):
    """RBI: classical bank with columns and a rising-rate arrow."""
    _sky(c, x, y, w, h, (214, 222, 214))
    bx, by = x + 6, y + int(h * 0.34)
    bw, bh = w - 12, h - int(h * 0.34) - 2
    c.fill_rect(bx, by, bw, bh, LIGHT)
    c.rect(bx, by, bw, bh, INK)
    c.triangle((bx + bw // 2 - 16, by), (bx + bw // 2, by - 12),
               (bx + bw // 2 + 16, by), INK)
    for i in range(4):
        cx = bx + 8 + i * ((bw - 16) // 3)
        c.fill_rect(cx, by + 8, 4, bh - 12, INK)
    # green up arrow (rate hike)
    ax, ay = x + w - 18, y + 10
    c.line(ax, ay + 8, ax + 7, ay, GREEN)
    c.line(ax + 7, ay, ax + 7, ay + 10, GREEN)
    c.triangle((ax + 3, ay), (ax + 11, ay), (ax + 7, ay - 4), GREEN)


def scene_party(c, x, y, w, h):
    """India politics: two podiums, an arrow switching sides."""
    _sky(c, x, y, w, h, (226, 222, 208))
    # two podiums
    c.fill_rect(x + 4, y + int(h * 0.55), 16, int(h * 0.40), (214, 120, 40))
    c.fill_rect(x + w - 20, y + int(h * 0.55), 16, int(h * 0.40), BLUE)
    c.fill_rect(x + 2, y + int(h * 0.50), 20, 5, (214, 120, 40))
    c.fill_rect(x + w - 22, y + int(h * 0.50), 20, 5, BLUE)
    # person silhouettes behind podiums (no faces)
    c.circle(x + 12, y + int(h * 0.42), 4, INK)
    c.circle(x + w - 12, y + int(h * 0.42), 4, INK)
    # arrow from left podium to right
    ay = y + int(h * 0.28)
    c.line(x + 24, ay, x + w - 26, ay, RED)
    c.triangle((x + w - 26, ay - 4), (x + w - 18, ay), (x + w - 26, ay + 4), RED)
    # small flags above
    c.vline(x + 8, y + 6, 10, INK)
    c.fill_rect(x + 9, y + 6, 8, 5, (214, 120, 40))
    c.vline(x + w - 9, y + 6, 10, INK)
    c.fill_rect(x + w - 17, y + 6, 8, 5, BLUE)


def scene_street(c, x, y, w, h):
    """Texas: suburban house, police car, tape line."""
    _sky(c, x, y, w, h)
    c.fill_rect(x, y + int(h * 0.60), w, h - int(h * 0.60), (150, 148, 132))
    # house
    hx, hy = x + 4, y + int(h * 0.34)
    c.fill_rect(hx, hy, 26, int(h * 0.26), (196, 178, 150))
    c.triangle((hx - 2, hy), (hx + 13, hy - 10), (hx + 28, hy), RED)
    c.fill_rect(hx + 10, hy + 8, 6, int(h * 0.26) - 8, DARK)  # door
    c.fill_rect(hx + 3, hy + 4, 4, 4, SKY)                    # window
    # police car
    cx, cy = x + int(w * 0.48), y + int(h * 0.62)
    c.fill_rect(cx, cy, 30, 8, (240, 240, 240))
    c.fill_rect(cx + 6, cy - 6, 16, 6, (240, 240, 240))
    c.fill_rect(cx + 12, cy - 8, 6, 2, RED)                   # light bar
    c.fill_rect(cx + 18, cy - 8, 6, 2, BLUE)
    c.circle(cx + 7, cy + 9, 3, INK)
    c.circle(cx + 23, cy + 9, 3, INK)
    # tape line
    c.hline(x + 2, y + int(h * 0.52), w - 4, YELLOW)
    c.vline(x + 6, y + int(h * 0.52), 4, INK)


def scene_plane(c, x, y, w, h):
    """Cuba: small plane dropping leaflets, fighter jets behind."""
    _sky(c, x, y, w, h)
    # clouds
    c.circle(x + 12, y + 8, 5, PAPER)
    c.circle(x + 18, y + 8, 6, PAPER)
    c.circle(x + w - 16, y + 12, 5, PAPER)
    # leaflets falling
    for i, (lx, ly) in enumerate(((30, 18), (38, 24), (26, 28), (44, 30))):
        c.fill_rect(x + lx, y + ly, 4, 5, PAPER)
        c.rect(x + lx, y + ly, 4, 5, GRAY)
    # small plane (centre)
    px, py = x + w // 2, y + int(h * 0.42)
    c.fill_rect(px - 16, py, 32, 4, DARK)                     # fuselage
    c.fill_rect(px - 2, py - 8, 5, 16, DARK)                  # wing
    c.fill_rect(px + 14, py - 6, 4, 6, DARK)                  # tail
    c.circle(px - 16, py + 2, 2, DARK)
    # fighter jets (top right, small triangles + contrails)
    for jx, jy in ((w - 26, 8), (w - 14, 16)):
        c.triangle((x + jx, y + jy), (x + jx + 10, y + jy + 3),
                   (x + jx, y + jy + 6), RED)
        c.line(x + jx - 8, y + jy + 3, x + jx, y + jy + 3, GRAY)


def scene_court(c, x, y, w, h):
    """Korea: courthouse and the scales of justice."""
    _sky(c, x, y, w, h, (214, 220, 226))
    # courthouse (left)
    bx, by = x + 4, y + int(h * 0.40)
    bw, bh = 24, h - int(h * 0.40) - 2
    c.fill_rect(bx, by, bw, bh, LIGHT)
    c.rect(bx, by, bw, bh, INK)
    c.triangle((bx + bw // 2 - 10, by), (bx + bw // 2, by - 8),
               (bx + bw // 2 + 10, by), INK)
    for i in range(3):
        cx = bx + 4 + i * 7
        c.fill_rect(cx, by + 7, 3, bh - 10, INK)
    # scales (right)
    sx, sy = x + w - 22, y + int(h * 0.30)
    c.vline(sx, sy, int(h * 0.55), INK)
    c.fill_rect(sx - 4, sy + int(h * 0.55), 9, 2, INK)        # base
    c.hline(sx - 12, sy + 2, 25, INK)                         # beam
    c.line(sx - 12, sy + 2, sx - 8, sy + 14, INK)
    c.line(sx - 4, sy + 2, sx - 8, sy + 14, INK)
    c.triangle((sx - 12, sy + 14), (sx - 4, sy + 14), (sx - 8, sy + 18), BLUE)
    c.line(sx + 13, sy + 2, sx + 9, sy + 14, INK)
    c.line(sx + 21, sy + 2, sx + 17, sy + 14, INK)
    c.triangle((sx + 13, sy + 14), (sx + 21, sy + 14), (sx + 17, sy + 18), BLUE)
    c.circle(sx, sy - 3, 3, YELLOW)                           # finial


def scene_smog(c, x, y, w, h):
    """Lahore: smoggy skyline, dim sun, haze bands."""
    _sky(c, x, y, w, h, (226, 208, 180))
    # dim sun
    c.circle(x + w - 14, y + 10, 7, (232, 200, 140))
    c.circle(x + w - 14, y + 10, 4, (240, 220, 170))
    # skyline silhouettes
    heights = [0.42, 0.58, 0.34, 0.66, 0.48, 0.38, 0.55]
    bw = w // len(heights)
    for i, f in enumerate(heights):
        bh = int(h * f)
        c.fill_rect(x + i * bw + 1, y + h - bh - 2, bw - 2, bh, (96, 92, 84))
        c.fill_rect(x + i * bw + 3, y + h - bh + 4, 3, 3, YELLOW)  # lit window
    # haze bands over the city
    c.fill_rect(x, y + int(h * 0.45), w, 4, (232, 222, 200))
    c.fill_rect(x, y + int(h * 0.62), w, 5, (236, 228, 208))
    c.fill_rect(x, y + int(h * 0.78), w, 4, (232, 222, 200))


SCENES = [scene_naval, scene_volcano, scene_fire, scene_riots,
          scene_parliament, scene_jobs, scene_market, scene_bank,
          scene_party, scene_street, scene_plane, scene_court,
          scene_smog]

# ---------------------------------------------------------------- content
# All facts come from NEWS.md for Friday 4 December 2026. Bodies are
# condensed to fit the panel; nothing here invents facts, figures or quotes.

PANELS = [
    ("SAUDI", "HOUTHI STRIKE KILLS SYRIA'S NAVY CHIEF",
     "REPORTED, DISPUTED: FOUR SYRIAN OFFICIALS TELL REUTERS A HOUTHI "
     "STRIKE ON A SAUDI NAVAL BASE KILLED SYRIA'S NAVY COMMANDER BRIG GEN "
     "MOHAMMED AL-SAUD AND THREE OTHER OFFICERS. DAMASCUS AND RIYADH SAY "
     "IT WAS AN ACCIDENT DURING A JOINT TRAINING EXERCISE. THE HOUTHIS "
     "CLAIM ATTACKS ON TWO MILITARY CAMPS IN THE SOUTH."),
    ("SHIVELUCH", "VOLCANO ERUPTS, ASH 10 KM HIGH",
     "RUSSIA'S SHIVELUCH VOLCANO ON KAMCHATKA ERUPTS, SENDING ASH ABOUT "
     "10 KM HIGH. KVERT RAISES THE AVIATION CODE TO RED, WARNING ASH COULD "
     "REACH 12 KM."),
    ("SAROV", "FIRE AT RUSSIA'S NUCLEAR CENTRE, 5 DEAD",
     "FIRE AT RUSSIA'S MAIN NUCLEAR RESEARCH CENTRE IN SAROV LEAVES FIVE "
     "STAFF DEAD. OFFICIALS SAY RADIATION LEVELS ARE NORMAL, NO THREAT TO "
     "THE PUBLIC."),
    ("PAPUA", "RIOTS KILL 64, THOUSANDS DISPLACED",
     "TWO DAYS OF RIOTS LINKED TO THE INDEPENDENCE AMBITIONS OF PAPUA "
     "ISLAND KILL 64 PEOPLE AND DISPLACE THOUSANDS ACROSS MULTIPLE CITIES, "
     "POLICE SAY."),
    ("ISRAEL", "EISENKOT VOWS GOVERNMENT NEXT WEEK",
     "EX-MILITARY CHIEF GADI EISENKOT EXPECTS TO ANNOUNCE A NEW ISRAELI "
     "GOVERNMENT NEXT WEEK, WARNING HE WILL CALL FRESH ELECTIONS IF TALKS "
     "FAIL."),
    ("US JOBS", "PAYROLLS FALL 6,000; JOBLESS 4.0%",
     "THE US SHEDS 6,000 JOBS IN NOVEMBER, FAR BELOW THE ABOUT 90,000 "
     "EXPECTED, THE BUREAU OF LABOR STATISTICS REPORTS. UNEMPLOYMENT EDGES "
     "DOWN TO 4.0%."),
    ("MARKETS", "BITCOIN SINKS TO TWO-YEAR LOW",
     "BITCOIN FALLS TO ABOUT $50,700, DOWN 6.5% IN 24 HOURS AND NEAR A "
     "TWO-YEAR LOW. US STOCKS FALL, GOLD RISES TO $3,694, BRENT FALLS 2.3% "
     "TO $90.81."),
    ("INDIA | RBI", "RBI HIKES RATE 50BPS TO 6%",
     "THE RESERVE BANK OF INDIA RAISES ITS POLICY REPO RATE BY 50 BASIS "
     "POINTS TO 6.00% AS IT CONTINUES ITS TIGHTENING CYCLE TO CURB "
     "INFLATION."),
    ("INDIA | POLITICS", "AMARINDER QUITS BJP, REJOINS CONGRESS",
     "EX-PUNJAB CHIEF MINISTER AMARINDER SINGH QUITS THE BJP AND "
     "REJOINS CONGRESS, DAYS AFTER RAHUL GANDHI NAMED HIM HIS FAVOURITE "
     "POLITICIAN."),
    ("TEXAS", "MASS SHOOTING IN CONROE, GUNMAN KILLED",
     "A GUNMAN BARGES INTO A HOME, HOLDS A WOMAN AND THREE CHILDREN "
     "HOSTAGE AND WOUNDS FOUR DEPUTIES AND A CHILD. BUCK CAPLES, 45, IS "
     "KILLED."),
    ("CUBA", "LEAFLET PLANE OVER HAVANA, JETS SCRAMBLED",
     "A SMALL PLANE OF UNCLEAR ORIGIN DROPS ANTI-GOVERNMENT LEAFLETS OVER "
     "HAVANA. CUBA CALLS IT A VIOLATION OF NATIONAL AIRSPACE AND SCRAMBLES "
     "FIGHTER JETS."),
    ("KOREA", "EX-FIRST LADY'S 5-YEAR TERM UPHELD",
     "SOUTH KOREA'S SUPREME COURT UPHOLDS A FIVE-YEAR PRISON TERM FOR "
     "EX-FIRST LADY KIM KEON HEE, WIFE OF OUSTED PRESIDENT YOON SUK YEOL, "
     "FOR BRIBES."),
    ("LAHORE", "WORLD'S MOST POLLUTED CITY",
     "LAHORE RECORDS AN AIR QUALITY INDEX OF 520 AT 0400 GMT, RANKING IT "
     "THE WORLD'S MOST POLLUTED MAJOR CITY, SWISS MONITOR IQAIR SAYS."),
]

ALSO = [
    "KREMLIN READS OUT BOGUS BURNHAM-MACRON CALL TRANSCRIPT; FRANCE'S ENVOY SUMMONED.",
    "RUBIO TELLS NATO DIPLOMATS RUSSIA IS NOT SERIOUS ABOUT NEGOTIATING A PEACE DEAL.",
    "UK CHARGES THREE CITIZENS OVER BID TO ENTER SHEFFIELD FORGEMASTERS STEEL PLANT.",
    "IRAN HOSTS A SUMMIT OF EURASIAN NEIGHBOURS TO SHOW THE LIMITS OF US SANCTIONS.",
    "REPORTED: IRAN-LINKED HACKERS STOLE US INMATE DATA AND SENT BOMB THREATS.",
    "TRUMP SAYS HE DOES NOT THINK PUTIN WILL ATTEND G20 TALKS IN FLORIDA.",
    "TRUMP AGAIN BACKS NVIDIA CHIEF HUANG: 'WITHOUT HUANG NVIDIA WILL NOT EXIST.'",
    "INDIA'S UPPER HOUSE PASSES A BILL TO EXPAND THE LOK SABHA FROM 550 TO 850 SEATS.",
    "ETHIOPIA APPROVES CONSTITUTIONAL AMENDMENTS SHIFTING TO A PRESIDENTIAL SYSTEM.",
    "EDMUNDO GONZALEZ ANNOUNCES HE IS RETURNING TO VENEZUELA FROM EXILE IN SPAIN.",
    "AUSTRIA EXTENDS MILITARY SERVICE TO NINE MONTHS FROM JANUARY 2027, CITING RUSSIA.",
    "M5.4 EARTHQUAKE 121 KM SOUTH OF UNALASKA, ALASKA.",
    "MEXICO ARRESTS FOUR MUNICIPAL PRESIDENTS IN A NATIONWIDE CORRUPTION CRACKDOWN.",
    "HUNDREDS MARCH IN YANGON AND MANDALAY AGAINST THE ICJ ROHINGYA GENOCIDE RULING.",
    "FOUR SECURITY PERSONNEL KILLED IN SEPARATIST-LED AMBUSH IN THE BANGLADESH HILLS.",
    "BUKELE: HAITIAN AND SALVADORAN FORCES SECURE POWER FACILITY NEAR PORT-AU-PRINCE.",
    "CANADA'S PM MARK CARNEY UNVEILS A NEW PLAN TO CUT CARBON EMISSIONS.",
    "TIKTOK BEGINS REMOVING MIGRATION-RELATED CONTENT AT SENEGALESE POLICE REQUEST.",
    "ALLIES TO DISCUSS TARGETING FUEL SUPPLIES TO RUSSIA, FRANCE SAYS.",
    "A SECOND FEDERAL JUDGE BLOCKS TRUMP'S PROPOSED MEMORIAL ARCH.",
    "GERMANY'S CHANCELLOR MERZ UNDERGOES FINGER SURGERY AND RESUMES WORK.",
    "THE UN MARITIME AGENCY DELAYS ADOPTING ITS PLAN TO DECARBONIZE SHIPS.",
    "A DUTCH COURT JAILS A DAESH MEMBER FOR 12 YEARS.",
]

DATE_CHECK = [
    "HORMUZ: TANKER HITS A MINE AND EXPLODES LEAVING THE STRAIT (3 DEC). A DIFFERENT INCIDENT FROM TODAY'S SAUDI BASE STORY.",
    "KYIV: RUSSIAN STRIKE HITS A SHOPPING CENTRE ROOF, 4 KILLED (3 DEC).",
    "BITCOIN ROUT: DOWN 14% IN A DAY TO ABOUT $52,000 (3 DEC). TODAY'S SLIDE CONTINUES FROM THERE.",
    "NVIDIA: HUANG TESTIFIES TO THE SENATE BANKING COMMITTEE (3 DEC).",
    "ISRAEL: EISENKOT BACK ON TRACK TO UNSEAT NETANYAHU AFTER BENNETT FACTION BREAKS RANKS (3 DEC). TODAY: HIS VOW TO FORM A GOVERNMENT NEXT WEEK.",
    "DENMARK AND FRANCE SIGN A NUCLEAR-DETERRENCE PACT (3 DEC).",
    "NOBEL: PEACE PRIZE COMMITTEE HEAD REMOVED BY NORWAY'S LABOUR PARTY (3 DEC).",
    "NEPAL: ABOUT 4,000 FLOOD MISSING DECLARED DEAD, TOLL 5,366 (3 DEC).",
    "EL NINO STRONGEST ON RECORD; NOVEMBER 2.05C ABOVE PRE-INDUSTRIAL (3 DEC).",
    "US CUTS PAKISTANI BANK UBL OFF FROM DOLLAR ACCESS OVER IRAN (3 DEC).",
    "RIYADH: HOUTHI MISSILE DEBRIS HITS AN OFFICE TOWER, 4 HURT (3 DEC). THE TOWER STORY IS YESTERDAY'S; TODAY'S SAUDI STORY IS THE NAVAL-BASE DEATHS.",
    "SPAIN: PP AND VOX OPEN COALITION TALKS, 134 + 52 = 186 OF 350 SEATS (3 DEC).",
]

NUMBERS = [
    "BITCOIN ~$50,700 (-6.5% IN 24H) | GOLD $3,694 (+1.0%) | BRENT $90.81 (-2.3%) | WTI $82.29 (-2.5%)",
    "S&P -1.0% | NASDAQ -2.4% | 10-YR TREASURY 5.10% | US JOBS: -6,000 PAYROLLS IN NOV (VS ABOUT +90,000 EXPECTED)",
    "UNEMPLOYMENT 4.0% | JOBLESS CLAIMS 181,000, LOWEST SINCE 1969 | SHIVELUCH ASH 10 KM (33,000 FT), RED AVIATION ALERT",
    "SAROV 5 DEAD | PAPUA 64 KILLED | RBI REPO 6.00% (+50BPS) | LAHORE AQI 520 | TEXAS: 4 DEPUTIES + 1 CHILD HURT, GUNMAN KILLED",
]

SOURCES = [
    "SOURCES: REUTERS | AP | AFP | BBC NEWS | AL JAZEERA | BLOOMBERG | THE HINDU | JUST SECURITY | STRAITS TIMES | TIMES NOW | WION | ECONODAY",
    "ALL STORIES VERIFIED 4 DECEMBER 2026.",
]

# ---------------------------------------------------------------- map
# Coarse equirectangular continents (lon, lat). Schematic, not survey-grade.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69), (-85, 66),
     (-80, 73), (-70, 62), (-65, 60), (-55, 52), (-60, 46), (-70, 42),
     (-75, 35), (-80, 32), (-85, 30), (-90, 29), (-97, 26), (-105, 20),
     (-95, 16), (-85, 12), (-80, 9), (-85, 15), (-95, 18), (-105, 22),
     (-115, 28), (-125, 40), (-125, 48), (-135, 58), (-150, 60),
     (-165, 60), (-168, 66)],
    [(-80, 9), (-75, 10), (-70, 12), (-60, 8), (-52, 5), (-50, 0),
     (-44, -3), (-35, -8), (-40, -20), (-48, -28), (-58, -35), (-65, -41),
     (-70, -50), (-73, -53), (-70, -40), (-73, -30), (-70, -20),
     (-77, -12), (-80, -5), (-81, 0), (-80, 9)],
    [(-17, 15), (-10, 30), (-5, 35), (10, 37), (20, 32), (32, 31),
     (35, 28), (40, 15), (43, 11), (48, 11), (51, 10), (44, 0),
     (40, -10), (35, -18), (32, -26), (26, -34), (18, -35), (15, -27),
     (12, -18), (9, -1), (9, 4), (-8, 4), (-13, 8), (-17, 15)],
    [(-10, 37), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (25, 65), (20, 68),
     (15, 70), (25, 71), (30, 70), (40, 68), (45, 66), (40, 60), (35, 55),
     (30, 50), (28, 45), (23, 40), (20, 40), (15, 38), (12, 44), (8, 44),
     (3, 42), (0, 40), (-2, 37), (-6, 36), (-10, 37)],
    [(30, 62), (40, 68), (50, 68), (60, 69), (70, 72), (80, 73), (90, 75),
     (100, 76), (110, 74), (120, 73), (130, 72), (140, 72), (150, 70),
     (158, 66), (162, 60), (158, 52), (150, 59), (142, 55), (140, 45),
     (135, 42), (130, 38), (127, 35), (122, 38), (120, 32), (118, 25),
     (110, 20), (105, 10), (103, 8), (100, 6), (98, 10), (95, 15),
     (92, 21), (88, 22), (85, 19), (80, 15), (77, 8), (74, 12), (72, 20),
     (68, 23), (65, 25), (60, 25), (57, 26), (54, 26), (52, 28), (50, 29),
     (48, 30), (44, 29), (40, 32), (38, 36), (36, 36), (32, 36), (30, 36),
     (28, 40), (30, 45), (32, 50), (35, 55), (32, 58), (30, 62)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32),
     (130, -32), (135, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -22), (146, -19), (142, -11),
     (137, -12), (135, -15), (132, -12), (129, -15), (126, -14),
     (122, -17), (118, -20), (113, -22)],
    [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (0, 53), (1, 51), (-5, 50)],
    [(130, 31), (132, 33), (135, 34), (138, 35), (140, 38), (141, 41),
     (143, 43), (141, 45), (139, 40), (136, 36), (132, 33)],
    [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -10),
     (125, -9), (130, -5), (135, -4), (138, -3), (135, 0), (130, 2),
     (125, 0), (120, -2), (115, 0), (110, 0), (105, 0), (100, 0)],
    [(167, -45), (170, -42), (174, -38), (176, -37), (174, -41),
     (170, -43), (167, -45)],
    [(44, -16), (47, -15), (50, -16), (50, -22), (47, -25), (44, -22),
     (43, -18), (44, -16)],
]

# (label, lon, lat, label dx, label dy) - offsets tuned so no two badges
# collide and every badge stays inside the map rect.
PINS = [
    ("SAUDI ARABIA", 39.0, 21.0, 8, 8),
    ("KAMCHATKA", 158.0, 53.0, -60, -14),
    ("SAROV", 43.3, 54.9, 8, -16),
    ("PAPUA", 140.0, -4.0, -40, 8),
    ("JERUSALEM", 35.2, 31.8, -60, -12),
    ("WASHINGTON", -77.0, 38.9, 8, 8),
    ("NEW YORK", -74.0, 40.7, 8, -16),
    ("MUMBAI", 72.8, 19.0, 8, -16),
    ("NEW DELHI", 77.2, 28.6, 8, 8),
    ("TEXAS", -99.0, 31.0, -40, -14),
    ("HAVANA", -82.4, 23.1, -44, 6),
    ("SEOUL", 127.0, 37.5, 8, -16),
    ("LAHORE", 74.3, 31.5, -44, -16),
]

MAP_RECT = (10, 728, 1004, 134)   # x, y, w, h
LAT_TOP, LAT_BOT = 85.0, -55.0


def map_xy(lon, lat):
    mx, my, mw, mh = MAP_RECT
    x = mx + (lon + 180.0) / 360.0 * mw
    y = my + (LAT_TOP - lat) / (LAT_TOP - LAT_BOT) * mh
    return int(x), int(y)


# ---------------------------------------------------------------- layout
COL_X = [9, 262, 515, 768]
COL_W = 247
ROW_Y = [96, 222, 348, 475]
ROW_H = [120, 120, 121, 121]
GAP = 6
# (col, row, colspan, rowspan) for each of the 13 panels, in story order.
PLACEMENTS = [(0, 0, 2, 2),
              (2, 0, 1, 1), (3, 0, 1, 1),
              (2, 1, 1, 1), (3, 1, 1, 1),
              (0, 2, 1, 1), (1, 2, 1, 1), (2, 2, 1, 1), (3, 2, 1, 1),
              (0, 3, 1, 1), (1, 3, 1, 1), (2, 3, 1, 1), (3, 3, 1, 1)]


def panel_rect(pc, pr, cs, rs):
    x = COL_X[pc]
    y = ROW_Y[pr]
    w = COL_W * cs + GAP * (cs - 1)
    h = sum(ROW_H[pr:pr + rs]) + GAP * (rs - 1)
    return x, y, w, h


def band_header(c, x, y, w, text):
    c.fill_rect(x, y, w, 14, INK)
    c.draw_text(x + 6, y + 4, text, 1, PAPER, "band:" + text[:18])


def draw_panel(c, idx, rect, checks, fit):
    kicker, headline, body = PANELS[idx]
    x, y, w, h = rect
    lead = (idx == 0)
    c.fill_rect(x, y, w, h, PAPER)
    c.rect(x, y, w, h, INK)
    pad = 5
    # kicker with red square
    c.fill_rect(x + pad, y + 6, 5, 5, RED)
    c.draw_text(x + pad + 8, y + 5, kicker, 1, RED, "kicker%d" % idx)
    if lead:
        # headline, scale 2, max 2 lines
        lines = c.wrap(headline, w - 2 * pad, 2)
        fit.append(("headline", "lead", len(lines), 2))
        yy = y + 16
        for ln in lines:
            c.draw_text(x + pad, yy, ln, 2, INK, "headline-lead")
            yy += 15
        # scene
        sx, sy, sw, sh = x + pad, y + 36, w - 2 * pad, 118
        c.rect(sx - 1, sy - 1, sw + 2, sh + 2, GRAY)
        c.clip = (sx, sy, sw, sh)
        SCENES[idx](c, sx, sy, sw, sh)
        c.clip = None
        checks["scenes"] += 1
        # body, max 4 lines
        lines = c.wrap(body, w - 2 * pad, 1)
        fit.append(("body", "lead", len(lines), 4))
        yy = y + 160
        for ln in lines:
            c.draw_text(x + pad, yy, ln, 1, INK, "body-lead")
            yy += 12
        c.hline(x + pad, y + 218, w - 2 * pad, GRAY)
        c.draw_text(x + pad, y + 224, "SOURCES: AP, REUTERS, AFP, DAWN, 4 DEC",
                    1, GRAY, "lead-sources")
    else:
        lines = c.wrap(headline, w - 2 * pad, 1)
        fit.append(("headline", kicker, len(lines), 2))
        yy = y + 14
        for ln in lines:
            c.draw_text(x + pad, yy, ln, 1, INK, "headline%d" % idx)
            yy += 9
        sx, sy, sw, sh = x + pad, y + 34, w - 2 * pad, 36
        c.rect(sx - 1, sy - 1, sw + 2, sh + 2, GRAY)
        c.clip = (sx, sy, sw, sh)
        SCENES[idx](c, sx, sy, sw, sh)
        c.clip = None
        checks["scenes"] += 1
        lines = c.wrap(body, w - 2 * pad, 1)
        fit.append(("body", kicker, len(lines), 4))
        yy = y + 74
        for ln in lines:
            c.draw_text(x + pad, yy, ln, 1, INK, "body%d" % idx)
            yy += 9


def build():
    c = Canvas(W, H, PAPER)
    checks = {"scenes": 0}
    fit = []          # (kind, label, lines, limit)
    badges = []       # (x, y, w, h, label) for map pin badges
    all_strings = []  # every rendered string, for glyph coverage

    def txt(x, y, s, scale, color, label=""):
        all_strings.append(s)
        return c.draw_text(x, y, s, scale, color, label)

    # ---- masthead
    title = "THE WORLD IN ONE DAY"
    txt((W - text_width(title, 4)) // 2, 6, title, 4, INK, "masthead")
    date = "FRIDAY 4 DECEMBER 2026"
    txt((W - text_width(date, 1)) // 2, 40, date, 1, RED, "date")
    c.hline(8, 50, 1008, INK)
    c.hline(8, 52, 1008, INK)

    # ---- numbers strip (4 centred lines)
    for i, line in enumerate(NUMBERS):
        txt((W - text_width(line, 1)) // 2, 58 + i * 9, line, 1, INK,
            "numbers%d" % i)
    c.hline(8, 94, 1008, INK)

    # ---- 13 panels
    for i, (pc, pr, cs, rs) in enumerate(PLACEMENTS):
        draw_panel(c, i, panel_rect(pc, pr, cs, rs), checks, fit)
    # record panel strings for glyph coverage
    for kicker, headline, body in PANELS:
        all_strings += [kicker, headline, body]
    all_strings.append("SOURCES: AP, REUTERS, AFP, DAWN, 4 DEC")

    # ---- ALSO band (23 one-liners, 2 columns)
    band_header(c, 8, 596, 1008, "ALSO IN THE NEWS TODAY")
    for i, line in enumerate(ALSO):
        col = 0 if i < 12 else 1
        row = i if i < 12 else i - 12
        bx = 12 + col * 504
        by = 613 + row * 8
        c.fill_rect(bx, by + 2, 3, 3, RED)
        lines = c.wrap(line, 488, 1)
        fit.append(("also", "also%d" % i, len(lines), 1))
        txt(bx + 8, by, lines[0], 1, INK, "also%d" % i)
        all_strings.append(line)

    # ---- world map band
    band_header(c, 8, 712, 1008, "THE WORLD IN ONE DAY - 13 STORIES, 13 PLACES")
    mx, my, mw, mh = MAP_RECT
    c.rect(mx, my, mw, mh, INK)
    # graticule
    for lon in range(-150, 181, 30):
        gx, _ = map_xy(lon, LAT_TOP)
        c.vline(gx, my, mh, (228, 222, 204))
    for lat in (60, 30, 0, -30):
        _, gy = map_xy(0, lat)
        c.hline(mx, gy, mw, (228, 222, 204))
    # continents
    for poly_lonlat in CONTINENTS:
        pts = [map_xy(lon, lat) for lon, lat in poly_lonlat]
        c.poly(pts, LAND)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            c.line(a[0], a[1], b[0], b[1], GRAY)
    # pins + badges
    for label, lon, lat, dx, dy in PINS:
        px, py = map_xy(lon, lat)
        bw = text_width(label, 1)
        bx, by = px + dx, py + dy
        badges.append((bx, by, bw + 6, 9, label))
        # leader line from pin to badge centre
        c.line(px, py, bx + (bw + 6) // 2, by + 4, RED)
        c.fill_rect(bx, by, bw + 6, 9, PAPER)
        c.rect(bx, by, bw + 6, 9, RED)
        txt(bx + 3, by + 1, label, 1, RED, "pin:" + label)
        all_strings.append(label)
        c.circle(px, py, 3, RED)
        c.circle(px, py, 1, PAPER)

    # ---- DATE CHECK band (12 items, clearly NOT 4 Dec news)
    band_header(c, 8, 868, 1008,
                "DATE CHECK - THESE STORIES ARE NOT FROM 4 DECEMBER 2026")
    for i, item in enumerate(DATE_CHECK):
        col = 0 if i < 6 else 1
        row = i if i < 6 else i - 6
        bx = 12 + col * 504
        by = 884 + row * 16
        c.fill_rect(bx, by + 2, 3, 3, RED)
        lines = c.wrap(item, 488, 1)
        fit.append(("datecheck", "dc%d" % i, len(lines), 2))
        for j, ln in enumerate(lines):
            txt(bx + 8, by + j * 8, ln, 1, INK, "dc%d-%d" % (i, j))
        all_strings.append(item)

    # ---- sources line
    c.hline(8, 986, 1008, INK)
    c.hline(8, 988, 1008, INK)
    for i, line in enumerate(SOURCES):
        txt((W - text_width(line, 1)) // 2, 992 + i * 10, line, 1, GRAY,
            "sources%d" % i)

    return c, checks, fit, badges, all_strings


# ---------------------------------------------------------------- checks
def boxes_overlap(a, b):
    ax, ay, aw, ah = a[:4]
    bx, by, bw, bh = b[:4]
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def check_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    pos = 8
    seen = []
    ihdr = None
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        cdata = data[pos + 8:pos + 8 + ln]
        crc_stored = struct.unpack(">I", data[pos + 8 + ln:pos + 12 + ln])[0]
        crc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
        assert crc == crc_stored, "CRC mismatch in %s chunk" % ctype
        if ctype == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", cdata)
        seen.append(ctype.decode())
        pos += 12 + ln
        if ctype == b"IEND":
            break
    assert pos == len(data), "trailing bytes after IEND"
    assert ihdr is not None and ihdr[0] == 1024 and ihdr[1] == 1024, \
        "IHDR not 1024x1024: %r" % (ihdr,)
    assert len(data) < 1024 * 1024, "PNG >= 1 MiB: %d bytes" % len(data)
    return seen, len(data)


def run_self_checks(c, checks, fit, badges, all_strings, path):
    results = []

    def ok(name, cond, detail=""):
        results.append((name, bool(cond), detail))
        if not cond:
            raise SystemExit("SELF-CHECK FAILED: %s %s" % (name, detail))

    ok("counts: 13 panels", len(PANELS) == 13, str(len(PANELS)))
    ok("counts: 23 ALSO lines", len(ALSO) == 23, str(len(ALSO)))
    ok("counts: 13 map pins", len(PINS) == 13, str(len(PINS)))
    ok("counts: 12 DATE CHECK items", len(DATE_CHECK) == 12,
       str(len(DATE_CHECK)))
    ok("counts: 13 scenes drawn", checks["scenes"] == 13,
       str(checks["scenes"]))

    missing = set()
    for s in all_strings:
        for ch in normalize(s):
            if ch not in FONT:
                missing.add(ch)
    ok("glyph coverage", not missing, "missing: %s" % sorted(missing))

    for kind, label, n, limit in fit:
        ok("fit %s %s" % (kind, label), n <= limit,
           "%d lines > %d" % (n, limit))

    boxes = c.text_boxes
    bad = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if boxes_overlap(boxes[i], boxes[j]):
                bad.append((boxes[i][4], boxes[j][4]))
    ok("text overlap", not bad, str(bad[:8]))

    bad = []
    for i in range(len(badges)):
        for j in range(i + 1, len(badges)):
            if boxes_overlap(badges[i], badges[j]):
                bad.append((badges[i][4], badges[j][4]))
    ok("pin badges: no pairwise overlap", not bad, str(bad[:8]))
    mx, my, mw, mh = MAP_RECT
    outside = [b[4] for b in badges
               if not (mx <= b[0] and b[0] + b[2] <= mx + mw
                       and my <= b[1] and b[1] + b[3] <= my + mh)]
    ok("pin badges: inside map rect", not outside, str(outside))

    ok("scene containment: 0 out-of-clip draws",
       c.clip_violations == 0, str(c.clip_violations))

    chunks, size = check_png(path)
    ok("PNG validity: %s" % "+".join(chunks), True,
       "IHDR 1024x1024, %d bytes" % size)
    return results, size


def main():
    out_dir = "/output" if os.path.isdir("/output") else os.path.dirname(
        os.path.abspath(__file__))
    out = os.path.join(out_dir, "entry.png")
    c, checks, fit, badges, all_strings = build()
    size = write_png(c, out)
    results, size = run_self_checks(c, checks, fit, badges, all_strings, out)
    sha = hashlib.sha256(open(out, "rb").read()).hexdigest()
    print("ENTRY: %s" % out)
    print("SIZE: %d bytes" % size)
    print("SHA256: %s" % sha)
    for name, passed, detail in results:
        print("CHECK %s: %s %s" % ("PASS" if passed else "FAIL", name, detail))
    print("ALL SELF-CHECKS PASSED (%d checks)" % len(results))


if __name__ == "__main__":
    main()
