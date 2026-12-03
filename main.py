#!/usr/bin/env python3
"""Sum up Thursday 3 December 2026's world news in one image.

Deterministic, offline: renders a 1024x1024 PNG from the NEWS list embedded
below (32 real stories from 3 Dec 2026, across 12 regions and 5 sections).
Writes to /output/entry.png (or $OUTPUT_PATH, falling back to ./output/).

Run:  python3 main.py
Requires: Pillow (PIL)
"""
import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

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
PAPER = "#F7F3EA"
INK = "#1A1A1A"
MUTED = "#6B6558"
HAIRLINE = "#E3DCCB"
NAVY = "#14213D"
GOLD = "#F4C95D"
RED = "#B42318"

FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/truetype/noto",
]


def font(name, size):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    f_mast = font("DejaVuSerif-Bold.ttf", 40)
    f_date = font("DejaVuSans-Bold.ttf", 15)
    f_sub = font("DejaVuSans.ttf", 12)
    f_tag = font("DejaVuSans-Bold.ttf", 10)
    f_hero_h = font("DejaVuSans-Bold.ttf", 16)
    f_hero_s = font("DejaVuSans.ttf", 12)
    f_sec = font("DejaVuSans-Bold.ttf", 15)
    f_count = font("DejaVuSans.ttf", 12)
    f_num = font("DejaVuSans-Bold.ttf", 12)
    f_chip = font("DejaVuSans-Bold.ttf", 11)
    f_item = font("DejaVuSans.ttf", 14)
    f_foot = font("DejaVuSans.ttf", 11)

    # ---- masthead ------------------------------------------------------
    d.rectangle([0, 0, W, 100], fill=NAVY)
    d.rectangle([0, 100, W, 103], fill=GOLD)
    d.text((MARGIN, 24), "THE WORLD IN ONE DAY", font=f_mast, fill="white")
    d.text((W - MARGIN, 28), "THURSDAY \u00b7 3 DECEMBER 2026",
           font=f_date, fill="white", anchor="ra")
    d.text((W - MARGIN, 52), "32 STORIES  \u00b7  12 REGIONS  \u00b7  5 SECTIONS",
           font=f_sub, fill=GOLD, anchor="ra")

    # ---- hero: two top stories -----------------------------------------
    y = 114
    hero_h = 72
    card_w = (W - 2 * MARGIN - 16) // 2
    for i, (tag, head, sub) in enumerate(HERO):
        x0 = MARGIN + i * (card_w + 16)
        x1 = x0 + card_w
        d.rounded_rectangle([x0, y, x1, y + hero_h], radius=6,
                            fill="white", outline=HAIRLINE, width=1)
        d.rectangle([x0, y + 6, x0 + 5, y + hero_h - 6], fill=RED)
        tx = x0 + 16
        d.text((tx, y + 8), tag, font=f_tag, fill=RED)
        d.text((tx, y + 22), head, font=f_hero_h, fill=INK)
        for li, ln in enumerate(wrap(d, sub, f_hero_s, card_w - 32)[:2]):
            d.text((tx, y + 43 + li * 14), ln, font=f_hero_s, fill=MUTED)

    # ---- sections --------------------------------------------------------
    y = 192
    row_h = 37
    num = 0
    col_w = (W - 2 * MARGIN - 16) // 2
    for name, color, items in SECTIONS:
        # section header
        d.rectangle([MARGIN, y + 3, MARGIN + 10, y + 21], fill=color)
        d.text((MARGIN + 18, y + 2), name, font=f_sec, fill=color)
        d.text((W - MARGIN, y + 4), f"{len(items)} stories", font=f_count,
               fill=MUTED, anchor="ra")
        y += 26
        # items in two columns
        rows = (len(items) + 1) // 2
        for r in range(rows):
            for c in range(2):
                idx = r * 2 + c
                if idx >= len(items):
                    continue
                num += 1
                code, head = items[idx]
                cx = MARGIN + c * (col_w + 16)
                cy = y + r * row_h
                # hairline above each row (except first row of section)
                if r > 0:
                    d.line([cx, cy - 5, cx + col_w, cy - 5], fill=HAIRLINE)
                d.text((cx, cy + 2), f"{num:02d}", font=f_num, fill="#B9B2A0")
                chip_w = int(d.textlength(code, font=f_chip)) + 12
                chip_x = cx + 30
                d.rounded_rectangle([chip_x, cy + 1, chip_x + chip_w, cy + 19],
                                    radius=4, fill=INK)
                d.text((chip_x + 6, cy + 3), code, font=f_chip, fill="white")
                text_w = col_w - 30 - chip_w - 10
                lines = wrap(d, head, f_item, text_w)[:2]
                ly = cy if len(lines) == 1 else cy - 1
                for li, ln in enumerate(lines):
                    d.text((chip_x + chip_w + 10, ly + li * 17), ln,
                           font=f_item, fill=INK)
        y += rows * row_h + 10

    # ---- footer ----------------------------------------------------------
    d.line([MARGIN, y + 2, W - MARGIN, y + 2], fill=HAIRLINE)
    d.text((MARGIN, y + 10), LEGEND[0], font=f_foot, fill=MUTED)
    d.text((MARGIN, y + 26), LEGEND[1], font=f_foot, fill=MUTED)
    d.text((MARGIN, y + 42), SOURCES, font=f_foot, fill=MUTED)
    assert y + 60 <= H, f"layout overflow: footer ends at {y + 60}"

    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, "PNG")
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "output", "entry.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, "PNG")
    print(f"wrote {out} ({os.path.getsize(out)} bytes)")
    with open(out, "rb") as fh:
        print("sha256:", hashlib.sha256(fh.read()).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
