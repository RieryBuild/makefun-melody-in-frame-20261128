#!/usr/bin/env python3
"""Melody in Frame - SYMPHONY Prelude Notes (make.fun entry).

Renders the SYMPHONY "Your Melody" card as a 1024x1024 PNG using pure
Python stdlib only. No Pillow, no numpy, no network, no timestamps, no
randomness - the output is byte-identical on every run.

The melody is derived from the garapan EVM wallet
0x288c7AedbA182246A04430d88470BeF37C40c312 by the site's public recipe
(keccak-256 of the 20 raw address bytes):
  keccak: 0xdce038c35c11ec831267b77c1685587ea7106a739d86374fb15e143e25952063
  notes:  C4 A4 D5 C5 E4 E5 D5 D4
  beats:  0.5 1 1 0.5 0.5 1 0.5 0.5  (5.5 beats, 2.475 s at 0.45 s/beat)
  pad chord (2nd half): C major [48, 52, 55]
  closing triad root 38 (D2): [38, 42, 45]

Variant: UNREGISTERED - the wallet has not registered for Prelude
(totalRegistered 306 at prep; 0x288c isRegistered false, BNB 0, and
registration is a mint blocked by MINTS ON HOLD). The card shows the
site's exact unregistered state: "Melody No." + "Your Melody number is
assigned when you register for Prelude." No number is fabricated.

This file was authored fresh in this session from the design spec.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# Site design tokens (style.css).
BG = (0x0A, 0x11, 0x28)
CARD = (0x11, 0x1C, 0x42)
LINE = (0x2A, 0x3A, 0x6E)
GOLD = (0xD4, 0xAF, 0x37)
GOLD2 = (0xF0, 0xD4, 0x7A)
TEXT = (0xEE, 0xF1, 0xFF)
MUTED = (0xA9, 0xB4, 0xD8)

WALLET_SHORT = "0x288c...c312"
NOTES = ["C4", "A4", "D5", "C5", "E4", "E5", "D5", "D4"]
BEATS = [0.5, 1.0, 1.0, 0.5, 0.5, 1.0, 0.5, 0.5]
# Diatonic pitch index, C4 = 0 (C4 D4 E4 F4 G4 A4 B4 C5 D5 E5 F5 G5 A5).
PITCH = [0, 5, 8, 7, 2, 9, 8, 1]
KECCAK = "0xdce038c35c11ec831267b77c1685587ea7106a739d86374fb15e143e25952063"

# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, bit 4 = leftmost pixel.
# Written from scratch in this session; one line per glyph.
FONT = {
    "A": (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    "D": (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    "E": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    "H": (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "J": (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    "K": (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b10101, 0b01010),
    "X": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "0": (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    "3": (0b11110, 0b00001, 0b00001, 0b01110, 0b00001, 0b00001, 0b11110),
    "4": (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    "8": (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
}

FONT.update({
    "a": (0b00000, 0b00000, 0b01110, 0b00001, 0b01111, 0b10001, 0b01111),
    "b": (0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b11110),
    "c": (0b00000, 0b00000, 0b01110, 0b10000, 0b10000, 0b10001, 0b01110),
    "d": (0b00001, 0b00001, 0b01111, 0b10001, 0b10001, 0b10001, 0b01111),
    "e": (0b00000, 0b00000, 0b01110, 0b10001, 0b11111, 0b10000, 0b01110),
    "f": (0b00110, 0b01001, 0b01000, 0b11110, 0b01000, 0b01000, 0b01000),
    "g": (0b00000, 0b01111, 0b10001, 0b10001, 0b01111, 0b00001, 0b01110),
    "h": (0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001),
    "i": (0b00100, 0b00000, 0b01100, 0b00100, 0b00100, 0b00100, 0b01110),
    "j": (0b00010, 0b00000, 0b00110, 0b00010, 0b00010, 0b10010, 0b01100),
    "k": (0b10000, 0b10000, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010),
    "l": (0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "m": (0b00000, 0b00000, 0b11010, 0b10101, 0b10101, 0b10101, 0b10101),
    "n": (0b00000, 0b00000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001),
    "o": (0b00000, 0b00000, 0b01110, 0b10001, 0b10001, 0b10001, 0b01110),
    "p": (0b00000, 0b00000, 0b11110, 0b10001, 0b11110, 0b10000, 0b10000),
    "q": (0b00000, 0b00000, 0b01111, 0b10001, 0b10001, 0b01111, 0b00001),
    "r": (0b00000, 0b00000, 0b10110, 0b11001, 0b10000, 0b10000, 0b10000),
    "s": (0b00000, 0b00000, 0b01111, 0b10000, 0b01110, 0b00001, 0b11110),
    "t": (0b01000, 0b01000, 0b11110, 0b01000, 0b01000, 0b01001, 0b00110),
    "u": (0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b10011, 0b01101),
    "v": (0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "w": (0b00000, 0b00000, 0b10001, 0b10101, 0b10101, 0b10101, 0b01010),
    "x": (0b00000, 0b00000, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001),
    "y": (0b00000, 0b00000, 0b10001, 0b10001, 0b01111, 0b00001, 0b01110),
    "z": (0b00000, 0b00000, 0b11111, 0b00010, 0b00100, 0b01000, 0b11111),
    " ": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
    ".": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100),
    ",": (0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b00100, 0b01000),
    "-": (0b00000, 0b00000, 0b00000, 0b01110, 0b00000, 0b00000, 0b00000),
    "/": (0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    ":": (0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b01100, 0b00000),
    "(": (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ")": (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    "$": (0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    "'": (0b00100, 0b00100, 0b01000, 0b00000, 0b00000, 0b00000, 0b00000),
    '"': (0b01010, 0b01010, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
    "!": (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100),
    "?": (0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0b00000, 0b00100),
    "&": (0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    "%": (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    "+": (0b00000, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0b00000),
    "=": (0b00000, 0b00000, 0b11111, 0b00000, 0b11111, 0b00000, 0b00000),
    "_": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b11111),
    "*": (0b00000, 0b00100, 0b10101, 0b01110, 0b10101, 0b00100, 0b00000),
})


class Frame:
    """An RGB framebuffer: 3 bytes per pixel, row-major."""

    def __init__(self, w, h, color):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill(color)

    def fill(self, color):
        r, g, b = color
        self.px[:] = bytes((r, g, b)) * (self.w * self.h)

    def put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        x0 = max(x, 0)
        y0 = max(y, 0)
        x1 = min(x + w, self.w)
        y1 = min(y + h, self.h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            self.px[base:base + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def hline(self, x0, x1, y, color, thick=1):
        for t in range(thick):
            self.rect(x0, y + t, x1 - x0, 1, color)

    def vline(self, x, y0, y1, color, thick=1):
        for t in range(thick):
            self.rect(x + t, y0, 1, y1 - y0, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        """Bresenham line; thickness by stamping a small square per step."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = thick // 2
        while True:
            self.rect(x0 - half, y0 - half, thick, thick, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, cx, cy, rx, ry, color):
        """Filled axis-aligned ellipse by scanlines."""
        for yy in range(cy - ry, cy + ry + 1):
            ny = (yy - cy) / ry
            if abs(ny) > 1.0:
                continue
            half = int(rx * math.sqrt(max(0.0, 1.0 - ny * ny)))
            self.rect(cx - half, yy, half * 2 + 1, 1, color)

    def ellipse_outline(self, cx, cy, rx, ry, color, thick=1):
        for yy in range(cy - ry, cy + ry + 1):
            ny = (yy - cy) / ry
            if abs(ny) > 1.0:
                continue
            half = int(rx * math.sqrt(max(0.0, 1.0 - ny * ny)))
            inner = int((rx - thick) * math.sqrt(max(0.0, 1.0 - ny * ny)))
            self.rect(cx - half, yy, half - inner, 1, color)
            self.rect(cx + inner + 1, yy, half - inner, 1, color)

    def rounded_outline(self, x, y, w, h, r, color, thick=1):
        """Rounded-rectangle outline: straight edges plus quarter arcs."""
        self.hline(x + r, x + w - r, y, color, thick)
        self.hline(x + r, x + w - r, y + h - thick, color, thick)
        self.vline(x, y + r, y + h - r, color, thick)
        self.vline(x + w - thick, y + r, y + h - r, color, thick)
        for corner_cx, corner_cy, sx, sy in (
            (x + r, y + r, -1, -1),
            (x + w - r - 1, y + r, 1, -1),
            (x + r, y + h - r - 1, -1, 1),
            (x + w - r - 1, y + h - r - 1, 1, 1),
        ):
            for a in range(0, 91, 3):
                rad = math.radians(a)
                px = corner_cx + int(sx * r * math.cos(rad))
                py = corner_cy + int(sy * r * math.sin(rad))
                self.rect(px - thick // 2, py - thick // 2, thick, thick, color)

    def fill_rounded(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for corner_cx, corner_cy, sx, sy in (
            (x + r, y + r, -1, -1),
            (x + w - r - 1, y + r, 1, -1),
            (x + r, y + h - r - 1, -1, 1),
            (x + w - r - 1, y + h - r - 1, 1, 1),
        ):
            for yy in range(corner_cy, corner_cy + sy * r + (1 if sy > 0 else -1), sy):
                ny = (yy - corner_cy) / r
                half = int(r * math.sqrt(max(0.0, 1.0 - ny * ny)))
                if sx < 0:
                    self.rect(corner_cx - half, yy, half + 1, 1, color)
                else:
                    self.rect(corner_cx, yy, half + 1, 1, color)


def glyph_rows(ch):
    return FONT.get(ch, FONT["?"])


def text_width(s, scale, spacing=1):
    if not s:
        return 0
    return len(s) * (5 * scale + spacing) - spacing


def draw_text(fb, s, x, y, scale, color, spacing=1):
    """Draw a string left-aligned at (x, y). Glyph cell is 5x7 times scale."""
    cx = x
    for ch in s:
        rows = glyph_rows(ch)
        for gy in range(7):
            bits = rows[gy]
            for gx in range(5):
                if bits & (1 << (4 - gx)):
                    fb.rect(cx + gx * scale, y + gy * scale, scale, scale, color)
        cx += 5 * scale + spacing
    return cx


def draw_text_centered(fb, s, cx, y, scale, color, spacing=1):
    w = text_width(s, scale, spacing)
    draw_text(fb, s, cx - w // 2, y, scale, color, spacing)


def chunk(bts, typ):
    out = struct.pack(">I", len(bts)) + typ + bts
    out += struct.pack(">I", zlib.crc32(typ + bts) & 0xFFFFFFFF)
    return out


def write_png(fb, path):
    raw = bytearray()
    for yy in range(fb.h):
        raw.append(0)
        raw += fb.px[yy * fb.w * 3:(yy + 1) * fb.w * 3]
    ihdr = struct.pack(">IIBBBBB", fb.w, fb.h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(ihdr, b"IHDR")
    data += chunk(zlib.compress(bytes(raw), 9), b"IDAT")
    data += chunk(b"", b"IEND")
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def fill_triangle(fb, ax, ay, bx, by, cx, cy, color):
    """Filled triangle by scanlines (vertices in any order)."""
    pts = sorted([(ax, ay), (bx, by), (cx, cy)], key=lambda p: p[1])
    (x0, y0), (x1, y1), (x2, y2) = pts
    if y0 == y2:
        return
    def edge_x(xa, ya, xb, yb, yy):
        if yb == ya:
            return xa
        return xa + (xb - xa) * (yy - ya) / (yb - ya)
    for yy in range(y0, y2 + 1):
        if yy < y1:
            xa = edge_x(x0, y0, x1, y1, yy)
            xb = edge_x(x0, y0, x2, y2, yy)
        else:
            xa = edge_x(x1, y1, x2, y2, yy)
            xb = edge_x(x0, y0, x2, y2, yy)
        lo = int(min(xa, xb))
        hi = int(max(xa, xb))
        fb.rect(lo, yy, hi - lo + 1, 1, color)


STAFF_TOP = 520
STAFF_GAP = 16
STAFF_LINES = [STAFF_TOP + i * STAFF_GAP for i in range(5)]
STAFF_BOTTOM = STAFF_LINES[-1]
STAFF_X0 = 120
STAFF_X1 = 904
NOTE_X = [180 + i * 92 for i in range(8)]


def note_y(pitch):
    # E4 (pitch 2) sits on the bottom staff line; each diatonic step is 8 px.
    return STAFF_BOTTOM - (pitch - 2) * 8


def draw_note(fb, x, pitch, beat):
    y = note_y(pitch)
    # Ledger line for C4, which sits below the staff.
    if pitch == 0:
        fb.hline(x - 22, x + 22, y, GOLD, 2)
    # Solid gold elliptical head.
    fb.ellipse(x, y, 12, 8, GOLD)
    stem_up = pitch < 6
    if stem_up:
        fb.vline(x + 10, y - 52, y - 2, GOLD, 3)
        if beat == 0.5:
            fill_triangle(fb, x + 10, y - 52, x + 10, y - 26, x + 30, y - 36, GOLD)
    else:
        fb.vline(x - 10, y + 2, y + 52, GOLD, 3)
        if beat == 0.5:
            fill_triangle(fb, x - 10, y + 52, x - 10, y + 26, x + 10, y + 40, GOLD)


def render():
    fb = Frame(W, H, BG)
    # Outer gold hairline frame.
    fb.rounded_outline(20, 20, W - 40, H - 40, 26, GOLD, 2)
    # Header.
    draw_text_centered(fb, "SYMPHONY", W // 2, 52, 9, GOLD, 8)
    draw_text_centered(fb, "Rhapsody No. 1 - Season 1", W // 2, 132, 4, GOLD2, 2)
    draw_text_centered(fb, "Binance Agent ID riery.ai - BNB Chain", W // 2, 168, 3, MUTED, 2)
    fb.hline(140, 884, 206, GOLD, 2)
    # Card.
    fb.fill_rounded(64, 236, 896, 700, 18, CARD)
    fb.rounded_outline(64, 236, 896, 700, 18, GOLD, 2)
    draw_text_centered(fb, "Your Melody", W // 2, 262, 6, GOLD2, 2)
    draw_text_centered(fb, "Melody No.", W // 2, 330, 4, GOLD2, 2)
    draw_text_centered(fb, "Your Melody number is assigned when you", W // 2, 366, 3, MUTED, 2)
    draw_text_centered(fb, "register for Prelude.", W // 2, 390, 3, MUTED, 2)
    draw_text_centered(fb, "Notes: C4 A4 D5 C5 E4 E5 D5 D4", W // 2, 430, 4, GOLD2, 4)
    # Treble staff.
    for ly in STAFF_LINES:
        fb.hline(STAFF_X0, STAFF_X1, ly, LINE, 2)
    # Mid bar line between the 4th and 5th notes.
    fb.vline((NOTE_X[3] + NOTE_X[4]) // 2, STAFF_TOP, STAFF_BOTTOM, MUTED, 2)
    # The eight notes.
    for i in range(8):
        draw_note(fb, NOTE_X[i], PITCH[i], BEATS[i])
    # Note names + beat labels beneath the staff.
    for i in range(8):
        draw_text_centered(fb, NOTES[i], NOTE_X[i], 622, 4, GOLD2, 2)
        label = "1/2" if BEATS[i] == 0.5 else "1"
        draw_text_centered(fb, label, NOTE_X[i], 654, 3, MUTED, 2)
    draw_text_centered(fb, "Rhythm 1/2 1 1 1/2 1/2 1 1/2 1/2 beats - 2.48 s", W // 2, 694, 3, MUTED, 2)
    draw_text_centered(fb, "Pad chord: C major (2nd half)  -  Closing triad: D2", W // 2, 734, 3, MUTED, 2)
    draw_text_centered(fb, "Wallet " + WALLET_SHORT + " - symphony-opus.pages.dev", W // 2, 786, 3, MUTED, 2)
    draw_text_centered(fb, "Prelude Pass - SYMPHONY ($OPUS) - Rhapsody No. 1", W // 2, 812, 3, MUTED, 2)
    draw_text_centered(fb, "Every wallet address carries its own melody,", W // 2, 856, 3, MUTED, 2)
    draw_text_centered(fb, "derived from the address itself by a public recipe.", W // 2, 880, 3, MUTED, 2)
    # Honesty lines under the card.
    draw_text_centered(fb, "Eight notes derived from the wallet address by the public recipe.", W // 2, 952, 2, MUTED, 1)
    draw_text_centered(fb, "Anyone can recompute them - nothing is stored or assigned in secret.", W // 2, 972, 2, MUTED, 1)
    return fb


def main():
    out = os.environ.get("MELODY_OUTPUT", "/output/entry.png")
    out_dir = os.path.dirname(out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    fb = render()
    n = write_png(fb, out)
    print("wrote %s (%d bytes)" % (out, n))


if __name__ == "__main__":
    main()
