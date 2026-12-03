#!/usr/bin/env python3
"""Sum up Thursday 3 December 2026's world news in one image.

Deterministic, offline, STANDARD LIBRARY ONLY: renders a 1024x1024 PNG
from the NEWS list embedded below (32 real stories from 3 Dec 2026, across
12 regions and 5 sections). No Pillow, no fonts on disk, no network: the
PNG encoder (zlib + struct CRCs) and the 5x7 bitmap font are implemented
here, so the program runs under a bare Python 3.13 stdlib.

Writes to /output/entry.png (or $OUTPUT_PATH / $MAKEFUN_OUTPUT_DIR,
falling back to ./output/).

Run:  python3 main.py
"""
import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024
MARGIN = 28

# ---------------------------------------------------------------- data
# (region code, headline) -- 32 stories, 12 regions, 5 sections.
SECTIONS = [
    ("WAR & SECURITY", "#B42318", [
        ("RU", "Russian strikes kill 24 across Ukraine; German embassy in Kyiv damaged"),
        ("WE", "NATO allies split over shooting down Russian missiles; Rubio warns of spillover"),
        ("ME", "UN General Assembly urges end to Israel's presence in Palestine"),
        ("ME", "Heavy rain floods tents of displaced people in Gaza"),
        ("ME", "Debris from intercepted Houthi missile hits Riyadh tower; four hurt"),
        ("EE", "Russian spy plane intercepted off Poland; 39 Ukrainian drones enter Estonian airspace"),
        ("ME", "Israeli troops demolish six settler outposts in rare West Bank crackdown"),
        ("AF", "Cape Town police find 112 bodies in warehouse in cremation-fraud probe"),
    ]),
    ("POLITICS & DIPLOMACY", "#1D4E89", [
        ("EA", "Xi and Kim agree to deepen China\u2013North Korea cooperation"),
        ("US", "Trump authorizes US military aid to Syria"),
        ("ME", "UAE withdraws from US-led Sudan peace group"),
        ("EE", "Putin tells Armenia: choose the EU or Moscow's Eurasian Union"),
        ("SA", "Indian lawmakers vote to expand parliament; women's quota bill debated"),
        ("OC", "Papua New Guinea parliament rejects Bougainville independence bid"),
        ("LA", "Paraguay ex-first lady charged with money laundering after bank collapse"),
        ("SEA", "Thai court upholds Thaksin's acquittal in l\u00e8se-majest\u00e9 case"),
    ]),
    ("ECONOMY & MARKETS", "#1E7A34", [
        ("GL", "Fed expected to raise rates 25bp on 9 Dec; markets price a 92% chance"),
        ("US", "Warren Buffett dies at 96, Berkshire Hathaway says"),
        ("US", "Nvidia's Huang admits under oath some chips were diverted to China"),
        ("GL", "Global stocks rally for a sixth day; dollar hits a 21-month high"),
        ("WE", "Euro-area unemployment rises to 6.6% in October"),
        ("RU", "Russia's petrol output falls 24% in November"),
    ]),
    ("CLIMATE & SCIENCE", "#0E7C7B", [
        ("GL", "World crossed 2\u00b0C warming in November \u2014 first month on record"),
        ("US", "Extreme rainfall slams Southern California: floods and mudslides"),
        ("GL", "Climate change made the 2026\u201327 El Ni\u00f1o ~6\u00d7 more likely, 0.61\u00b0C stronger"),
        ("EE", "Storm drives freighter ashore off Istanbul; rescue team dispatched"),
    ]),
    ("SPORT & CULTURE", "#6B3FA0", [
        ("SA", "Abhishek Sharma's 140 off 52 powers Punjab to record T20 total of 326"),
        ("GL", "Gukesh and Sindarov draw Game 7 of the World Chess Championship"),
        ("WE", "Newcastle beat Man Utd 2-1; Haaland nets 100th home goal for Man City"),
        ("OC", "Australia beat England by 33 runs; England take T20 series 3-2"),
        ("US", "Jamaica stun USA 1-0 in Concacaf W semi \u2014 first win over the USWNT"),
        ("WE", "Barcelona beat Atl\u00e9tico 2-1; Real Madrid rout Real Sociedad 4-0"),
    ]),
]

HERO = [
    ("TOP STORY", "THE 2\u00b0C LINE IS CROSSED",
     "November averaged +2.05\u00b0C above pre-industrial levels \u2014 the first month ever past the Paris limit."),
    ("TOP STORY", "KYIV UNDER FIRE",
     "Russian strikes kill at least 24 across Ukraine and damage the German embassy in the capital."),
]

LEGEND = [
    "Regions:  US North America  \u00b7  LA Latin America  \u00b7  WE W. Europe  \u00b7  EE E. Europe  \u00b7  "
    "RU Russia\u2013Ukraine  \u00b7  ME Middle East  \u00b7  AF Africa",
    "SA S. Asia  \u00b7  EA E. Asia  \u00b7  SEA SE Asia  \u00b7  OC Oceania  \u00b7  GL Global",
]
SOURCES = "Sources: Reuters \u00b7 AFP \u00b7 AP \u00b7 BBC \u00b7 Dawn \u00b7 Morningstar \u00b7 Copernicus \u00b7 NOAA \u2014 3 Dec 2026"

# ---------------------------------------------------------------- style
PAPER = (247, 243, 234)
INK = (26, 26, 26)
MUTED = (107, 101, 88)
HAIRLINE = (227, 220, 203)
NAVY = (20, 33, 61)
GOLD = (244, 201, 93)
RED = (180, 35, 24)
WHITE = (255, 255, 255)
NUMGREY = (185, 178, 160)


def hexcol(s):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))


# ------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 cells, '#' = on. Covers printable ASCII 32-126.
FONT = {
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '$': ("..#..", ".####.", "#.#.#.", ".###..", "..#.#", ".####.", "..#.."),
    '%': ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    '&': (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    ',': (".....", ".....", ".....", ".....", "..##.", "..##.", ".#..."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    '/': ("....#", "...#.", "...#.", "..#..", "..#..", ".#...", "#...."),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '<': ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '>': (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.#..", "#....", ".###."),
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '[': (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    '\\': ("#....", "#....", ".#...", ".#...", "..#..", "..#..", "...#."),
    ']': (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    '^': ("..#..", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '`': ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    'a': (".....", ".....", ".###.", "....#", ".####", "#...#", ".###."),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    'c': (".....", ".....", ".###.", "#...#", "#....", "#...#", ".###."),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    'f': ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    'g': (".....", ".###.", "#...#", "#...#", ".###.", "....#", ".##.."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'i': ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    'j': ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    'l': (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    'p': ("#....", "#....", "####.", "#...#", "#...#", "####.", "#...."),
    'q': ("....#", "....#", ".####", "#...#", "#...#", ".####", "....#"),
    'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    's': (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    't': (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'w': (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    'y': (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    '{': ("...##", "..#..", "..#..", ".##..", "..#..", "..#..", "...##"),
    '|': ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    '}': ("##...", "..#..", "..#..", "..##.", "..#..", "..#..", "##..."),
    '~': (".....", ".....", ".##.#", "#.#..", ".....", ".....", "....."),
}

# Non-ASCII characters in the news text, mapped to the ASCII font.
NORM = {
    "\u2014": "-", "\u2013": "-", "\u00b7": ".", "\u00b0": "o",
    "\u00d7": "x", "\u00e8": "e", "\u00e9": "e", "\u2019": "'",
    "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2026": "...",
}


def norm(text):
    out = []
    for ch in text:
        ch = NORM.get(ch, ch)
        out.append(ch if ch in FONT else "?")
    return "".join(out)


def advance(scale):
    return 5 * scale + 1


def text_width(text, scale):
    return len(norm(text)) * advance(scale)


# ------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w, x1)
        y1 = min(self.h, y1)
        row = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x0, x1, y, color):
        self.rect(x0, y, x1, y + 1, color)

    def outline(self, x0, y0, x1, y1, color):
        self.hline(x0, x1, y0, color)
        self.hline(x0, x1, y1 - 1, color)
        self.rect(x0, y0, x0 + 1, y1, color)
        self.rect(x1 - 1, y0, x1, y1, color)

    def text(self, x, y, s, scale, color):
        s = norm(s)
        adv = advance(scale)
        for ci, ch in enumerate(s):
            glyph = FONT[ch]
            gx = x + ci * adv
            for gy, row in enumerate(glyph):
                for gx2, cell in enumerate(row):
                    if cell == "#":
                        for dy in range(scale):
                            for dx in range(scale):
                                self.set(gx + gx2 * scale + dx,
                                         y + gy * scale + dy, color)
        return x + len(s) * adv

    def text_right(self, right, y, s, scale, color):
        self.text(right - text_width(s, scale), y, s, scale, color)


# --------------------------------------------------------- PNG encoder
def png_chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def encode_png(canvas):
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", idat)
            + png_chunk(b"IEND", b""))


# ---------------------------------------------------------------- layout
def wrap(text, scale, max_w):
    words = norm(text).split(" ")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def output_path():
    if os.environ.get("OUTPUT_PATH"):
        return os.environ["OUTPUT_PATH"]
    d = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if d:
        return os.path.join(d, "entry.png")
    return "/output/entry.png"


def main():
    img = Canvas(W, H, PAPER)
    col_w = (W - 2 * MARGIN - 16) // 2

    # ---- masthead ------------------------------------------------------
    img.rect(0, 0, W, 100, NAVY)
    img.rect(0, 100, W, 103, GOLD)
    img.text(MARGIN, 24, "THE WORLD IN ONE DAY", 4, WHITE)
    img.text_right(W - MARGIN, 26, "THURSDAY . 3 DECEMBER 2026", 2, WHITE)
    img.text_right(W - MARGIN, 50, "32 STORIES  .  12 REGIONS  .  5 SECTIONS", 2, GOLD)

    # ---- hero: two top stories -----------------------------------------
    y = 112
    hero_h = 60
    card_w = col_w
    for i, (tag, head, sub) in enumerate(HERO):
        x0 = MARGIN + i * (card_w + 16)
        img.rect(x0, y, x0 + card_w, y + hero_h, WHITE)
        img.outline(x0, y, x0 + card_w, y + hero_h, HAIRLINE)
        img.rect(x0, y + 6, x0 + 5, y + hero_h - 6, RED)
        tx = x0 + 16
        img.text(tx, y + 6, tag, 1, RED)
        img.text(tx, y + 18, head, 2, INK)
        for li, ln in enumerate(wrap(sub, 1, card_w - 32)[:2]):
            img.text(tx, y + 38 + li * 9, ln, 1, MUTED)

    # ---- sections --------------------------------------------------------
    y = 180
    row_h, tall_h = 36, 52
    num = 0
    for name, color, items in SECTIONS:
        rgb = hexcol(color)
        img.rect(MARGIN, y + 3, MARGIN + 10, y + 21, rgb)
        img.text(MARGIN + 18, y + 2, name, 2, rgb)
        img.text_right(W - MARGIN, y + 5, "%d stories" % len(items), 1, MUTED)
        y += 26
        rows = (len(items) + 1) // 2
        for r in range(rows):
            pair = []
            for c in range(2):
                idx = r * 2 + c
                if idx >= len(items):
                    continue
                code, head = items[idx]
                pair.append((code, wrap(head, 2, col_w - 50)[:3]))
            rh = tall_h if any(len(lines) == 3 for _, lines in pair) else row_h
            for c, (code, lines) in enumerate(pair):
                num += 1
                cx = MARGIN + c * (col_w + 16)
                cy = y
                if r > 0:
                    img.hline(cx, cx + col_w, cy - 5, HAIRLINE)
                img.text(cx, cy + 4, "%02d" % num, 1, NUMGREY)
                chip_x = cx + 18
                img.rect(chip_x, cy + 1, chip_x + 24, cy + 12, INK)
                img.text(chip_x + 6, cy + 3, code, 1, WHITE)
                tx = chip_x + 24 + 8
                ly = cy if len(lines) == 1 else cy - 1
                for li, ln in enumerate(lines):
                    img.text(tx, ly + li * 16, ln, 2, INK)
            y += rh
        y += 8

    # ---- footer ----------------------------------------------------------
    img.hline(MARGIN, W - MARGIN, y + 2, HAIRLINE)
    img.text(MARGIN, y + 8, LEGEND[0], 1, MUTED)
    img.text(MARGIN, y + 19, LEGEND[1], 1, MUTED)
    img.text(MARGIN, y + 30, SOURCES, 1, MUTED)
    assert y + 38 <= H, "layout overflow: footer ends at %d" % (y + 38)

    data = encode_png(img)
    out = output_path()
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "wb") as fh:
            fh.write(data)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "output", "entry.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "wb") as fh:
            fh.write(data)
    print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))
    with open(out, "rb") as fh:
        print("sha256:", hashlib.sha256(fh.read()).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
