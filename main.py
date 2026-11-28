#!/usr/bin/env python3
"""Melody in Frame — SYMPHONY Prelude Notes (make.fun entry).

Renders the SYMPHONY "Your Melody" card as a 1024x1024 PNG using pure
Python stdlib (struct + zlib + os + math). No Pillow, no numpy, no
network, no timestamps, no randomness — the output is byte-identical
on every run.

Melody data (recomputed in-session with the site's own ethers 6.13.4,
keccak-256 of the 20 raw bytes of 0x288c7AedbA182246A04430d88470BeF37C40c312):
  keccak: 0xdce038c35c11ec831267b77c1685587ea7106a739d86374fb15e143e25952063
  notes: C4 A4 D5 C5 E4 E5 D5 D4
  beats: 0.5 1 1 0.5 0.5 1 0.5 0.5  (5.5 beats, 2.475 s at 0.45 s/beat)
  pad chord 2nd half: C major [48, 52, 55] (b[16] mod 4 == 3)
  closing triad root 38 (D2): [38, 42, 45]

Variant: UNREGISTERED — the wallet has not registered for Prelude
(totalRegistered 306 at prep; 0x288c isRegistered false, BNB 0, and
registration is a mint blocked by MINTS ON HOLD). The card shows the
site's exact unregistered state: "Melody No." + "Your Melody number is
assigned when you register for Prelude." No number is fabricated.

Writes /output/entry.png by default (the grader runs with no env).
MELODY_OUTPUT overrides the path for local testing only.
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024
OUT = os.environ.get("MELODY_OUTPUT", "/output/entry.png")

# --- site palette (symphony-opus.pages.dev style.css) ---
BG = (10, 17, 40)
BG2 = (14, 26, 61)
CARD = (17, 28, 66)
LINE = (42, 58, 110)
GOLD = (212, 175, 55)
GOLD2 = (240, 212, 122)
TEXT = (238, 241, 255)
MUTED = (169, 180, 216)
DIM = (120, 130, 170)

# --- melody (public recipe, wallet 0x288c...c312) ---
NOTES = ["C4", "A4", "D5", "C5", "E4", "E5", "D5", "D4"]
BEATS = [0.5, 1, 1, 0.5, 0.5, 1, 0.5, 0.5]
# diatonic index on the treble staff: C4=0 ... A5=12
DIATONIC = {"C4": 0, "D4": 1, "E4": 2, "F4": 3, "G4": 4, "A4": 5, "B4": 6,
            "C5": 7, "D5": 8, "E5": 9, "F5": 10, "G5": 11, "A5": 12}
WALLET_SHORT = "0x288c...c312"
AGENT_ID = "riery.ai"

# ---------------------------------------------------------------- font: 5x7
FONT = {}


def _g(ch, rows):
    FONT[ch] = rows


_g("A", ["01110", "10001", "10001", "11111", "10001", "10001", "10001"])
_g("B", ["11110", "10001", "10001", "11110", "10001", "10001", "11110"])
_g("C", ["01110", "10001", "10000", "10000", "10000", "10001", "01110"])
_g("D", ["11110", "10001", "10001", "10001", "10001", "10001", "11110"])
_g("E", ["11111", "10000", "10000", "11110", "10000", "10000", "11111"])
_g("F", ["11111", "10000", "10000", "11110", "10000", "10000", "10000"])
_g("G", ["01110", "10001", "10000", "10111", "10001", "10001", "01111"])
_g("H", ["10001", "10001", "10001", "11111", "10001", "10001", "10001"])
_g("I", ["01110", "00100", "00100", "00100", "00100", "00100", "01110"])
_g("J", ["00111", "00010", "00010", "00010", "00010", "10010", "01100"])
_g("K", ["10001", "10010", "10100", "11000", "10100", "10010", "10001"])
_g("L", ["10000", "10000", "10000", "10000", "10000", "10000", "11111"])
_g("M", ["10001", "11011", "10101", "10101", "10001", "10001", "10001"])
_g("N", ["10001", "11001", "10101", "10011", "10001", "10001", "10001"])
_g("O", ["01110", "10001", "10001", "10001", "10001", "10001", "01110"])
_g("P", ["11110", "10001", "10001", "11110", "10000", "10000", "10000"])
_g("Q", ["01110", "10001", "10001", "10001", "10101", "10010", "01101"])
_g("R", ["11110", "10001", "10001", "11110", "10100", "10010", "10001"])
_g("S", ["01111", "10000", "10000", "01110", "00001", "00001", "11110"])
_g("T", ["11111", "00100", "00100", "00100", "00100", "00100", "00100"])
_g("U", ["10001", "10001", "10001", "10001", "10001", "10001", "01110"])
_g("V", ["10001", "10001", "10001", "10001", "10001", "01010", "00100"])
_g("W", ["10001", "10001", "10001", "10101", "10101", "11011", "10001"])
_g("X", ["10001", "10001", "01010", "00100", "01010", "10001", "10001"])
_g("Y", ["10001", "10001", "01010", "00100", "00100", "00100", "00100"])
_g("Z", ["11111", "00001", "00010", "00100", "01000", "10000", "11111"])
_g("0", ["01110", "10001", "10011", "10101", "11001", "10001", "01110"])
_g("1", ["00100", "01100", "00100", "00100", "00100", "00100", "01110"])
_g("2", ["01110", "10001", "00001", "00110", "01000", "10000", "11111"])
_g("3", ["11111", "00010", "00100", "00010", "00001", "10001", "01110"])
_g("4", ["00010", "00110", "01010", "10010", "11111", "00010", "00010"])
_g("5", ["11111", "10000", "11110", "00001", "00001", "10001", "01110"])
_g("6", ["00110", "01000", "10000", "11110", "10001", "10001", "01110"])
_g("7", ["11111", "00001", "00010", "00100", "01000", "01000", "01000"])
_g("8", ["01110", "10001", "10001", "01110", "10001", "10001", "01110"])
_g("9", ["01110", "10001", "10001", "01111", "00001", "00010", "01100"])
_g(" ", ["00000", "00000", "00000", "00000", "00000", "00000", "00000"])
_g(".", ["00000", "00000", "00000", "00000", "00000", "01100", "01100"])
_g(",", ["00000", "00000", "00000", "00000", "01100", "00100", "01000"])
_g(":", ["00000", "01100", "01100", "00000", "01100", "01100", "00000"])
_g("-", ["00000", "00000", "00000", "01110", "00000", "00000", "00000"])
_g("/", ["00001", "00010", "00010", "00100", "01000", "01000", "10000"])
_g("(", ["00010", "00100", "01000", "01000", "01000", "00100", "00010"])
_g(")", ["01000", "00100", "00010", "00010", "00010", "00100", "01000"])
_g("'", ["00100", "00100", "01000", "00000", "00000", "00000", "00000"])
_g("+", ["00000", "00100", "00100", "11111", "00100", "00100", "00000"])
_g("=", ["00000", "00000", "11111", "00000", "11111", "00000", "00000"])
_g("$", ["00100", "01111", "10100", "01110", "00101", "11110", "00100"])
_g("\u00b7", ["00000", "00000", "00000", "01100", "01100", "00000", "00000"])
_g("\u2014", ["00000", "00000", "00000", "11111", "00000", "00000", "00000"])
_g("a", ["00000", "00000", "01110", "00001", "01111", "10001", "01111"])
_g("b", ["10000", "10000", "11110", "10001", "10001", "10001", "11110"])
_g("c", ["00000", "00000", "01110", "10001", "10000", "10001", "01110"])
_g("d", ["00001", "00001", "01111", "10001", "10001", "10001", "01111"])
_g("e", ["00000", "00000", "01110", "10001", "11111", "10000", "01110"])
_g("f", ["00110", "01001", "01000", "11110", "01000", "01000", "01000"])
_g("g", ["00000", "01111", "10001", "10001", "01111", "00001", "01110"])
_g("h", ["10000", "10000", "11110", "10001", "10001", "10001", "10001"])
_g("i", ["00100", "00000", "01100", "00100", "00100", "00100", "01110"])
_g("j", ["00010", "00000", "00110", "00010", "00010", "10010", "01100"])
_g("k", ["10000", "10000", "10010", "10100", "11000", "10100", "10010"])
_g("l", ["01100", "00100", "00100", "00100", "00100", "00100", "01110"])
_g("m", ["00000", "00000", "11010", "10101", "10101", "10101", "10101"])
_g("n", ["00000", "00000", "11110", "10001", "10001", "10001", "10001"])
_g("o", ["00000", "00000", "01110", "10001", "10001", "10001", "01110"])
_g("p", ["00000", "00000", "11110", "10001", "10001", "11110", "10000"])
_g("q", ["00000", "00000", "01111", "10001", "10001", "01111", "00001"])
_g("r", ["00000", "00000", "10110", "11001", "10000", "10000", "10000"])
_g("s", ["00000", "00000", "01111", "10000", "01110", "00001", "11110"])
_g("t", ["01000", "01000", "11100", "01000", "01000", "01000", "00110"])
_g("u", ["00000", "00000", "10001", "10001", "10001", "10011", "01101"])
_g("v", ["00000", "00000", "10001", "10001", "10001", "01010", "00100"])
_g("w", ["00000", "00000", "10001", "10101", "10101", "10101", "01010"])
_g("x", ["00000", "00000", "10001", "01010", "00100", "01010", "10001"])
_g("y", ["00000", "00000", "10001", "10001", "01111", "00001", "01110"])
_g("z", ["00000", "00000", "11111", "00010", "00100", "01000", "11111"])


def text_width(s, scale, spacing=None):
    if spacing is None:
        spacing = scale
    return len(s) * (5 * scale + spacing) - spacing


def draw_text(fb, x, y, s, color, scale, spacing=None):
    """Draw s with top-left at (x, y). scale = pixel block per font pixel."""
    if spacing is None:
        spacing = scale
    cx = x
    for ch in s:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("no glyph for %r" % ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(fb, cx + col * scale, y + row * scale, scale, scale, color)
        cx += 5 * scale + spacing
    return cx


def draw_text_centered(fb, cx, y, s, color, scale, spacing=None):
    w = text_width(s, scale, spacing)
    return draw_text(fb, cx - w // 2, y, s, color, scale, spacing)

# ---------------------------------------------------------------- framebuffer
def new_fb():
    fb = bytearray(W * H * 3)
    for i in range(0, len(fb), 3):
        fb[i], fb[i + 1], fb[i + 2] = BG
    return fb


def set_px(fb, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        fb[o], fb[o + 1], fb[o + 2] = color


def fill_rect(fb, x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        for xx in range(x0, x1):
            fb[o], fb[o + 1], fb[o + 2] = color
            o += 3


def hline(fb, x0, x1, y, color, thick=1):
    for t in range(thick):
        for x in range(x0, x1 + 1):
            set_px(fb, x, y + t, color)


def vline(fb, x, y0, y1, color, thick=1):
    for t in range(thick):
        for y in range(y0, y1 + 1):
            set_px(fb, x + t, y, color)


def fill_ellipse(fb, cx, cy, rx, ry, color):
    for dy in range(-ry, ry + 1):
        dx = int(rx * (1 - (dy / ry) ** 2) ** 0.5)
        for x in range(cx - dx, cx + dx + 1):
            set_px(fb, x, cy + dy, color)


def fill_circle(fb, cx, cy, r, color):
    fill_ellipse(fb, cx, cy, r, r, color)


def fill_rounded_rect(fb, x, y, w, h, r, color):
    fill_rect(fb, x + r, y, w - 2 * r, h, color)
    fill_rect(fb, x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                   (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
        fill_circle(fb, cx, cy, r, color)


def stroke_rounded_rect(fb, x, y, w, h, r, color, thick=1):
    for t in range(thick):
        # top/bottom edges
        for xx in range(x + r, x + w - r):
            set_px(fb, xx, y + t, color)
            set_px(fb, xx, y + h - 1 - t, color)
        for yy in range(y + r, y + h - r):
            set_px(fb, x + t, yy, color)
            set_px(fb, x + w - 1 - t, yy, color)
        # corners: arc pixels
        for a in range(0, 91, 2):
            rad = math.radians(a)
            dx = int(r * math.cos(rad))
            dy = int(r * math.sin(rad))
            set_px(fb, x + w - r + dx, y + r - dy, color)
            set_px(fb, x + r - dx, y + r - dy, color)
            set_px(fb, x + w - r + dx, y + h - r + dy, color)
            set_px(fb, x + r - dx, y + h - r + dy, color)


def fill_triangle(fb, x0, y0, x1, y1, x2, y2, color):
    minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
    miny, maxy = min(y0, y1, y2), max(y0, y1, y2)

    def sign(ax, ay, bx, by, cx, cy):
        return (ax - cx) * (by - cy) - (bx - cx) * (ay - cy)

    d = sign(x0, y0, x1, y1, x2, y2)
    if d == 0:
        return
    for y in range(miny, maxy + 1):
        for x in range(minx, maxx + 1):
            d0 = sign(x, y, x0, y0, x1, y1)
            d1 = sign(x, y, x1, y1, x2, y2)
            d2 = sign(x, y, x2, y2, x0, y0)
            if (d > 0 and d0 >= 0 and d1 >= 0 and d2 >= 0) or \
               (d < 0 and d0 <= 0 and d1 <= 0 and d2 <= 0):
                set_px(fb, x, y, color)

# ---------------------------------------------------------------- PNG writer (stdlib only)
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(fb, path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: None
        raw += fb[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + \
        chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    # makedirs fails on an empty dirname (bare filename) — guard it.
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- layout
def render():
    fb = new_fb()
    # subtle vertical banding for depth (flat colours keep the PNG small)
    for i, y0 in enumerate(range(0, H, 128)):
        if i % 2 == 0:
            fill_rect(fb, 0, y0, W, 128, BG2 if i % 4 == 0 else BG)
    # outer gold hairline frame
    stroke_rounded_rect(fb, 20, 20, W - 40, H - 40, 26, GOLD, 2)

    # header
    draw_text_centered(fb, W // 2, 62, "SYMPHONY", GOLD, 9, spacing=14)
    draw_text_centered(fb, W // 2, 150, "Rhapsody No. 1  -  Season 1", GOLD2, 3, spacing=4)
    draw_text_centered(fb, W // 2, 184, "Binance Agent ID " + AGENT_ID + "  -  BNB Chain", MUTED, 2, spacing=3)
    hline(fb, 72, W - 72, 214, GOLD, 2)

    # card
    CX0, CY0, CW, CH = 64, 236, 896, 700
    fill_rounded_rect(fb, CX0, CY0, CW, CH, 18, CARD)
    stroke_rounded_rect(fb, CX0, CY0, CW, CH, 18, GOLD, 2)
    ccx = CX0 + CW // 2

    draw_text_centered(fb, ccx, CY0 + 26, "Your Melody", GOLD2, 6, spacing=6)

    # Melody No. block — UNREGISTERED variant (honest site state).
    draw_text_centered(fb, ccx, CY0 + 96, "Melody No.", GOLD2, 6, spacing=6)
    draw_text_centered(fb, ccx, CY0 + 148,
                      "Your Melody number is assigned", GOLD2, 3, spacing=3)
    draw_text_centered(fb, ccx, CY0 + 176,
                      "when you register for Prelude.", GOLD2, 3, spacing=3)

    # Notes row (exactly as the site shows it)
    notes_line = "Notes: " + " ".join(NOTES)
    draw_text_centered(fb, ccx, CY0 + 232, notes_line, GOLD2, 4, spacing=6)

    # staff
    SX0, SX1 = CX0 + 72, CX0 + CW - 72
    staff_top = CY0 + 330          # F5 line (diatonic 10)
    step = 8                       # px per diatonic step (16 per line gap)

    def note_y(name):
        d = DIATONIC[name]
        return staff_top + (10 - d) * step

    for li in range(5):            # 5 staff lines: F5..E4
        y = staff_top + li * 2 * step
        hline(fb, SX0, SX1, y, TEXT, 2)
    # light bar line at the phrase half
    mid_x = (SX0 + SX1) // 2
    vline(fb, mid_x, staff_top, staff_top + 4 * 2 * step, LINE, 2)

    slot_w = (SX1 - SX0) // 8
    for i, name in enumerate(NOTES):
        cx = SX0 + slot_w * i + slot_w // 2
        cy = note_y(name)
        d = DIATONIC[name]
        # ledger line for C4 (below staff) / A5 (above staff)
        if d == 0 or d == 12:
            hline(fb, cx - 20, cx + 20, cy, TEXT, 2)
        # note head: solid gold ellipse (real note heads are solid)
        fill_ellipse(fb, cx, cy, 14, 10, GOLD)
        # stem: up for notes below the middle line (B4, d<6), down above
        stem_up = d < 6
        if stem_up:
            vline(fb, cx + 12, cy - 46, cy, GOLD, 3)
            if BEATS[i] == 0.5:  # eighth-note flag
                fill_triangle(fb, cx + 12, cy - 46, cx + 30, cy - 28, cx + 12, cy - 22, GOLD)
        else:
            vline(fb, cx - 14, cy, cy + 46, GOLD, 3)
            if BEATS[i] == 0.5:
                fill_triangle(fb, cx - 14, cy + 46, cx + 4, cy + 28, cx - 14, cy + 22, GOLD)
        # note name + beat under the staff
        draw_text_centered(fb, cx, staff_top + 4 * 2 * step + 34, name, GOLD2, 4, spacing=3)
        beat = "1/2" if BEATS[i] == 0.5 else "1"
        draw_text_centered(fb, cx, staff_top + 4 * 2 * step + 70, beat, MUTED, 3, spacing=2)

    # rhythm annotation
    rhythm = "Rhythm 1/2 1 1 1/2 1/2 1 1/2 1/2 beats  -  2.48 s"
    draw_text_centered(fb, ccx, CY0 + 552, rhythm, MUTED, 2, spacing=3)
    # footer inside card
    draw_text_centered(fb, ccx, CY0 + 598, "Wallet " + WALLET_SHORT + "  -  symphony-opus.pages.dev", MUTED, 2, spacing=3)
    draw_text_centered(fb, ccx, CY0 + 626, "Prelude Pass  -  SYMPHONY ($OPUS)  -  Rhapsody No. 1", DIM, 2, spacing=3)

    # honesty lines under the card
    draw_text_centered(fb, W // 2, CY0 + CH + 22,
                       "Eight notes derived from the wallet address by the public recipe.",
                       MUTED, 2, spacing=3)
    draw_text_centered(fb, W // 2, CY0 + CH + 46,
                       "Anyone can recompute them - nothing is stored or assigned in secret.",
                       MUTED, 2, spacing=3)
    return fb


def main():
    fb = render()
    n = write_png(fb, OUT)
    print("wrote %s (%d bytes, limit 1048576)" % (OUT, n))
    assert n <= 1048576, "over 1 MiB gate"
    return n


if __name__ == "__main__":
    main()
