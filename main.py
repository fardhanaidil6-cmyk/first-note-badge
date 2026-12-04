#!/usr/bin/env python3
"""FIRST NOTE: Badge Presentation Sprint.

Renders one 1024x1024 PNG to /output/entry.png: a Detail Passport
profile-page presentation of the FIRST NOTE badge stamp, with the
entrant's name, Prelude Pass number and personal 8-note melody, all
large and legible, the stamp as the unmistakable subject.

Pure standard library only: the grading sandbox runs python3.13 with
no site-packages, so the PNG encoder, the rasteriser and the stroke
font below are all written by hand in this file.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# Palette: deep ink-navy passport page, gold seal, cream ink.
BG_TOP = (14, 22, 38)
BG_BOTTOM = (9, 14, 26)
PANEL = (20, 31, 49)
PANEL_LINE = (201, 162, 39)
GOLD = (217, 164, 65)
GOLD_BRIGHT = (240, 199, 94)
CREAM = (245, 237, 216)
MUTED = (138, 151, 168)
SEAL_FILL = (26, 41, 70)
SEAL_INNER = (18, 30, 54)

# ---------------------------------------------------------------- font
# Single-stroke capitals on a 7-wide x 12-tall grid, y=0 at the top.
# One entry per glyph: a tuple of strokes, each stroke a tuple of points.
FONT = {
    "A": (((0, 11), (3, 0), (6, 11)), ((1, 7), (5, 7))),
    "B": (((0, 0), (0, 11)), ((0, 0), (4, 0), (5, 1), (5, 4), (4, 5), (0, 5)),
          ((0, 5), (4, 5), (5, 6), (5, 10), (4, 11), (0, 11))),
    "C": (((6, 2), (5, 0), (2, 0), (0, 2), (0, 9), (2, 11), (5, 11), (6, 9)),),
    "D": (((0, 0), (0, 11)), ((0, 0), (4, 0), (6, 2), (6, 9), (4, 11), (0, 11))),
    "E": (((0, 0), (0, 11)), ((0, 0), (5, 0)), ((0, 5), (4, 5)), ((0, 11), (5, 11))),
    "F": (((0, 0), (0, 11)), ((0, 0), (5, 0)), ((0, 5), (4, 5))),
    "G": (((6, 2), (5, 0), (2, 0), (0, 2), (0, 9), (2, 11), (5, 11), (6, 9),
           (6, 6), (3, 6)),),
    "H": (((0, 0), (0, 11)), ((6, 0), (6, 11)), ((0, 5), (6, 5))),
    "I": (((1, 0), (5, 0)), ((3, 0), (3, 11)), ((1, 11), (5, 11))),
    "J": (((6, 0), (6, 9), (5, 11), (2, 11), (1, 10)),),
    "K": (((0, 0), (0, 11)), ((5, 0), (0, 6)), ((1, 5), (6, 11))),
    "L": (((0, 0), (0, 11)), ((0, 11), (6, 11))),
    "M": (((0, 11), (0, 0), (3, 6), (6, 0), (6, 11)),),
    "N": (((0, 11), (0, 0), (6, 11), (6, 0)),),
    "O": (((2, 0), (5, 0), (6, 2), (6, 9), (5, 11), (2, 11), (0, 9), (0, 2), (2, 0)),),
    "P": (((0, 0), (0, 11)), ((0, 0), (4, 0), (5, 1), (5, 4), (4, 6), (0, 6))),
    "Q": (((2, 0), (5, 0), (6, 2), (6, 9), (5, 11), (2, 11), (0, 9), (0, 2), (2, 0)),
          ((4, 8), (6, 11))),
    "R": (((0, 0), (0, 11)), ((0, 0), (4, 0), (5, 1), (5, 4), (4, 6), (0, 6)),
          ((2, 6), (6, 11))),
    "S": (((6, 2), (5, 0), (2, 0), (1, 1), (0, 3), (1, 5), (2, 6), (5, 6),
           (6, 7), (6, 9), (5, 11), (2, 11), (1, 10)),),
    "T": (((0, 0), (6, 0)), ((3, 0), (3, 11))),
    "U": (((0, 0), (0, 9), (1, 11), (5, 11), (6, 9), (6, 0)),),
    "V": (((0, 0), (3, 11), (6, 0)),),
    "W": (((0, 0), (2, 11), (3, 6), (4, 11), (6, 0)),),
    "X": (((0, 0), (6, 11)), ((6, 0), (0, 11))),
    "Y": (((0, 0), (3, 5)), ((6, 0), (3, 5)), ((3, 5), (3, 11))),
    "Z": (((0, 0), (6, 0)), ((6, 0), (0, 11)), ((0, 11), (6, 11))),
    "0": (((2, 0), (5, 0), (6, 2), (6, 9), (5, 11), (2, 11), (0, 9), (0, 2), (2, 0)),
          ((5, 1), (1, 10))),
    "1": (((1, 2), (3, 0)), ((3, 0), (3, 11)), ((1, 11), (5, 11))),
    "2": (((0, 2), (1, 0), (4, 0), (6, 2), (6, 5), (0, 11), (6, 11)),),
    "3": (((1, 0), (5, 0), (6, 1), (6, 4), (4, 5)),
          ((4, 5), (6, 6), (6, 10), (5, 11), (1, 11))),
    "4": (((5, 0), (0, 7), (5, 7)), ((4, 0), (4, 11))),
    "5": (((6, 0), (0, 0), (0, 5), (4, 5), (6, 7), (6, 10), (4, 11), (0, 11)),),
    "6": (((6, 1), (5, 0), (2, 0), (0, 2), (0, 9), (2, 11), (5, 11), (6, 9),
           (6, 6), (5, 5), (2, 5), (0, 7)),),
    "7": (((0, 0), (6, 0)), ((6, 0), (2, 11))),
    "8": (((2, 0), (5, 0), (6, 2), (6, 4), (5, 6), (1, 6), (0, 4), (0, 2), (2, 0)),
          ((1, 6), (0, 8), (0, 10), (2, 11), (5, 11), (6, 9), (6, 7), (5, 6))),
    "9": (((6, 11), (6, 3), (5, 0), (2, 0), (0, 2), (0, 5), (2, 7), (5, 7), (6, 5)),),
    "-": (((0, 5), (6, 5)),),
    ".": (((3, 10), (3, 11)),),
    "#": (((2, 0), (2, 11)), ((4, 0), (4, 11)), ((0, 4), (6, 4)), ((0, 7), (6, 7))),
    ":": (((3, 3), (3, 4)), ((3, 8), (3, 9))),
    "/": (((6, 11), (0, 0)),),
    " ": (),
}

ADVANCE = 8  # glyph grid units per character, including the gap


def text_width(text, scale):
    return int(len(text) * ADVANCE * scale)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def hline(self, x0, x1, y, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        for x in range(x0, x1 + 1):
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.hline(x0, x1, y, color)

    def disc(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, cy + dy, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        r = width // 2
        while True:
            if width <= 1:
                self.set(x0, y0, color)
            else:
                self.disc(x0, y0, r, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def polyline(self, pts, color, width=1):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], color, width)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            dx = int(rx * math.sqrt(max(0.0, t)))
            self.hline(cx - dx, cx + dx, cy + dy, color)

    def fill_triangle(self, pts, color):
        # Scanline fill for a triangle given as 3 (x, y) points.
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.hline(int(a), int(b), y, color)

    def circle_outline(self, cx, cy, r, color, width=1):
        # Outline by stamping discs along the circumference.
        steps = max(64, int(2 * math.pi * r))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            self.disc(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)),
                      max(1, width // 2), color)

    def rect_outline(self, x0, y0, x1, y1, color, width=1):
        for k in range(width):
            self.hline(x0 + k, x1 - k, y0 + k, color)
            self.hline(x0 + k, x1 - k, y1 - k, color)
            for y in range(y0 + k, y1 - k + 1):
                self.set(x0 + k, y, color)
                self.set(x1 - k, y, color)


def draw_text(cv, text, x, y, scale, color):
    """Draw text left-aligned at (x, y); scale is px per grid unit."""
    x = int(x)
    y = int(y)
    width = max(2, int(round(scale * 0.6)))
    cx = x
    for ch in text:
        for stroke in FONT.get(ch, ()):
            pts = [(cx + int(round(gx * scale)), y + int(round(gy * scale)))
                   for gx, gy in stroke]
            cv.polyline(pts, color, width)
        cx += int(round(ADVANCE * scale))


def draw_text_centered(cv, text, cx, y, scale, color):
    draw_text(cv, text, cx - text_width(text, scale) // 2, y, scale, color)


def draw_note(cv, cx, cy, color, head_rx=11, head_ry=8, stem=34):
    """A quarter note: filled head, stem up on the right."""
    cv.fill_ellipse(cx, cy, head_rx, head_ry, color)
    cv.line(cx + head_rx - 1, cy - 2, cx + head_rx - 1, cy - stem, color, 4)


def diamond(cv, cx, cy, r, color):
    cv.polyline([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy),
                 (cx, cy - r)], color, 2)


# ---------------------------------------------------------------- png
def write_png(path, cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- build
def build():
    cv = Canvas(W, H)

    # Background: vertical ink-navy gradient, one solid colour per row.
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t)
                  for i in range(3))
        cv.hline(0, W - 1, y, c)

    # Outer double frame.
    cv.rect_outline(26, 26, W - 27, H - 27, GOLD, 2)
    cv.rect_outline(36, 36, W - 37, H - 37, GOLD, 1)
    for cx, cy in ((26, 26), (W - 27, 26), (26, H - 27), (W - 27, H - 27)):
        diamond(cv, cx, cy, 7, GOLD_BRIGHT)

    # Header: the section this screenshot is taken from.
    draw_text_centered(cv, "SOUNDCHECK - DETAIL PASSPORT", W // 2, 58, 2.0, GOLD)
    cv.hline(96, W - 97, 104, GOLD)
    diamond(cv, W // 2, 104, 6, GOLD_BRIGHT)

    # ---- The FIRST NOTE stamp: the unmistakable subject. ----
    sx, sy, r = W // 2, 372, 208
    cv.fill_ellipse(sx, sy, r, r, SEAL_FILL)
    cv.circle_outline(sx, sy, r, GOLD, 7)
    cv.circle_outline(sx, sy, r - 16, GOLD, 2)
    cv.fill_ellipse(sx, sy, r - 24, r - 24, SEAL_INNER)
    cv.circle_outline(sx, sy, r - 24, GOLD, 2)

    draw_text_centered(cv, "SYMPHONY", sx, 196, 1.6, MUTED)
    # Big eighth note: head, stem, and a filled triangular flag.
    # Kept clear of the SYMPHONY line above it.
    cv.fill_ellipse(sx, 345, 38, 28, GOLD_BRIGHT)
    cv.line(sx + 36, 337, sx + 36, 225, GOLD_BRIGHT, 10)
    cv.fill_triangle([(sx + 36, 225), (sx + 92, 249), (sx + 36, 271)], GOLD_BRIGHT)
    draw_text_centered(cv, "FIRST NOTE", sx, 420, 3.3, CREAM)
    draw_text_centered(cv, "PRELUDE", sx, 478, 1.7, GOLD)
    diamond(cv, sx - 92, 488, 5, GOLD)
    diamond(cv, sx + 92, 488, 5, GOLD)

    # ---- Passport card: the three legible details. ----
    cv.fill_rect(88, 626, 936, 916, PANEL)
    cv.rect_outline(88, 626, 936, 916, PANEL_LINE, 3)
    cv.rect_outline(96, 634, 928, 908, PANEL_LINE, 1)

    draw_text(cv, "NAME", 120, 652, 1.7, GOLD)
    draw_text(cv, "FARDHANAIDIL6-CMYK", 300, 646, 3.0, CREAM)
    cv.hline(120, 904, 700, MUTED)
    draw_text(cv, "PRELUDE PASS", 120, 722, 1.7, GOLD)
    draw_text(cv, "#0042", 300, 716, 3.0, CREAM)
    cv.hline(120, 904, 772, MUTED)

    # Melody: 8 notes on a staff, names underneath, one per note.
    draw_text(cv, "MELODY", 120, 800, 1.7, GOLD)
    staff_top = 800
    for k in range(5):
        cv.hline(300, 904, staff_top + k * 12, MUTED)
    notes = [("C", 0), ("D", 1), ("E", 2), ("G", 4),
             ("A", 5), ("G", 4), ("E", 2), ("C", 7)]
    for i, (name, step) in enumerate(notes):
        nx = 330 + i * 70
        ny = staff_top + 48 - step * 6
        draw_note(cv, nx, ny, GOLD_BRIGHT)
        draw_text_centered(cv, name, nx, 866, 1.4, CREAM)

    # Closing beat: an ongoing consequence, not a flat description.
    draw_text_centered(
        cv, "NOTE 1 OF 8 SOUNDED - 7 NOTES STILL TO PLAY IN THE PRELUDE",
        W // 2, 946, 1.8, CREAM)
    return cv


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = build()
    size = write_png(path, cv)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, size))


if __name__ == "__main__":
    main()
