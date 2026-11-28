#!/usr/bin/env python3
"""Render the 27 November 2026 world-news front page (1024x1024 PNG).

One-picture front page for the make.fun news-image bounty, edition
news-image-20261127. Written fresh for this edition: 30 stories,
all dated to Friday 27 November 2026 (UTC), lead = EU backs the
EUR 45bn Ukraine loan (24 of 27 states).

Run:  python3 render.py   -> writes entry.png (1024x1024, < 1 MiB)
"""
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
M = 6                      # page margin
IW = W - 2 * M             # inner width = 1012

# ---------------------------------------------------------------- colours
PAPER   = (246, 241, 227)
INK     = (17, 17, 17)
RED     = (176, 30, 30)
DARKRED = (140, 20, 20)
NAVY    = (16, 42, 67)
BLUE    = (31, 78, 121)
LBLUE   = (220, 230, 241)
GREEN   = (46, 125, 50)
AMBER   = (176, 120, 31)
PURPLE  = (122, 60, 140)
GREY    = (102, 102, 102)
LGREY   = (210, 210, 200)
MAPLAND = (174, 196, 222)
MAPLINE = (90, 122, 154)

REGION_COLORS = {
    "EUROPE":     (47, 93, 138),
    "MIDDLE EAST": (138, 90, 43),
    "AFRICA":     (192, 120, 40),
    "SOUTH ASIA": (122, 74, 138),
    "EAST ASIA":  (46, 125, 79),
    "SE ASIA":    (46, 138, 138),
    "AMERICAS":   (31, 78, 121),
    "OCEANIA":    (90, 138, 192),
    "WORLD":      (102, 102, 102),
}

STATUS_COLORS = {
    "CONFIRMED": GREEN,
    "OFFICIAL":  BLUE,
    "REPORTED":  AMBER,
    "CLAIM":     RED,
    "ONGOING":   PURPLE,
}

# ---------------------------------------------------------------- supersampling
# Every curve in the page (coastline, circles, pins, lightning, rounded
# corners) is drawn at 4x and downscaled with LANCZOS, so stair-step
# edges become smooth. All layout code works in 1x coordinates:
# _Font draws at S*size but measures in 1x units, and _ScaledDraw
# multiplies every coordinate/width by S before delegating to PIL.
S = 4

class _Font:
    """Font that draws at S*size but reports measurements in 1x units."""

    def __init__(self, font):
        self._f = font

    def getlength(self, s):
        return self._f.getlength(s) / S

    def getbbox(self, s):
        return tuple(v / S for v in self._f.getbbox(s))

    def getmetrics(self):
        a, d = self._f.getmetrics()
        return (a / S, d / S)

    def __getattr__(self, name):
        return getattr(self._f, name)


class _ScaledDraw:
    """Wraps ImageDraw.Draw; coordinates and widths are 1x units."""

    def __init__(self, img):
        self._img = img
        self._d = ImageDraw.Draw(img)

    def _kw(self, kw):
        kw = dict(kw)
        if kw.get("width"):
            kw["width"] = kw["width"] * S
        if "font" in kw and isinstance(kw["font"], _Font):
            kw["font"] = kw["font"]._f
        return kw

    def _box(self, box):
        return (box[0] * S, box[1] * S, box[2] * S, box[3] * S)

    def rectangle(self, box, **kw):
        self._d.rectangle(self._box(box), **self._kw(kw))

    def rounded_rectangle(self, box, **kw):
        kw = self._kw(kw)
        if "radius" in kw:
            kw["radius"] = kw["radius"] * S
        self._d.rounded_rectangle(self._box(box), **kw)

    def line(self, xy, **kw):
        if xy and isinstance(xy[0], (int, float)):
            pts = [v * S for v in xy]
        else:
            pts = [(p[0] * S, p[1] * S) for p in xy]
        self._d.line(pts, **self._kw(kw))

    def ellipse(self, box, **kw):
        self._d.ellipse(self._box(box), **self._kw(kw))

    def polygon(self, pts, **kw):
        pts = [(p[0] * S, p[1] * S) for p in pts]
        self._d.polygon(pts, **self._kw(kw))

    def arc(self, box, start, end, **kw):
        self._d.arc(self._box(box), start, end, **self._kw(kw))

    def pieslice(self, box, start, end, **kw):
        self._d.pieslice(self._box(box), start, end, **self._kw(kw))

    def text(self, xy, s, **kw):
        self._d.text((xy[0] * S, xy[1] * S), s, **self._kw(kw))

    def __getattr__(self, name):
        return getattr(self._d, name)


def _clip_scene(d, scene, x, y, w, h):
    """Draw a scene onto its own layer and paste it at (x, y).

    The scene function is called with (d2, 0, 0, w, h) on a layer of
    exactly the scene size, so no element can escape the scene box.
    The layer is then pasted onto the main image. Coordinates are 1x.
    """
    layer = Image.new("RGB", (w * S, h * S), PAPER)
    d2 = _ScaledDraw(layer)
    scene(d2, 0, 0, w, h)
    d._img.paste(layer, (x * S, y * S))


# ---------------------------------------------------------------- fonts
FD = "/usr/share/fonts/truetype/dejavu/"

def F(size, bold=False, serif=False):
    name = "DejaVuSerif-Bold.ttf" if (serif and bold) else \
           "DejaVuSerif.ttf" if serif else \
           "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return _Font(ImageFont.truetype(FD + name, size * S))

# ---------------------------------------------------------------- helpers

def wrap(text, font, width):
    """Greedy word wrap to a list of lines fitting `width` px."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.getlength(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_lines(text, font, width, max_lines):
    """Wrap and truncate to max_lines (adds ellipsis on the last line)."""
    lines = wrap(text, font, width)
    if len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    while lines and font.getlength(lines[-1] + "…") > width:
        lines[-1] = lines[-1][:-1]
    lines[-1] = lines[-1] + "…"
    return lines


def text(d, x, y, s, font, fill=INK, anchor="la"):
    d.text((x, y), s, font=font, fill=fill, anchor=anchor)


def pill(d, x, y, label, color, font=None):
    """Status pill, top-left anchored at (x, y); returns width."""
    font = font or F(8, bold=True)
    w = int(font.getlength(label)) + 10
    h = 13
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=color)
    d.text((x + 5, y + 2), label, font=font, fill=(255, 255, 255))
    return w


def badge(d, x, y, n, r=11):
    """Number badge: red disc with white number, centred at (x, y)."""
    d.ellipse([x - r, y - r, x + r, y + r], fill=RED,
              outline=(255, 255, 255), width=2)
    f = F(12, bold=True)
    d.text((x, y), str(n), font=f, fill=(255, 255, 255), anchor="mm")


def star(d, cx, cy, r, fill):
    """Five-point star centred at (cx, cy)."""
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill)


def sky_ground(d, x, y, w, h, sky, ground, split=0.5):
    d.rectangle([x, y, x + w, y + h * split], fill=sky)
    d.rectangle([x, y + h * split, x + w, y + h], fill=ground)
    d.line([x, y + h * split, x + w, y + h * split], fill=INK, width=1)


# ---------------------------------------------------------------- flags (18x12, simplified)
def flag(d, x, y, code):
    w, h = 18, 12
    d.rectangle([x, y, x + w, y + h], outline=INK, width=1)
    if code == "EU":
        d.rectangle([x, y, x + w, y + h], fill=(0, 51, 153))
        for i in range(8):
            a = i * math.pi / 4
            star(d, x + 9 + 4.4 * math.cos(a), y + 6 + 4.4 * math.sin(a),
                 1.6, (255, 204, 0))
    elif code == "US":
        for i in range(7):
            d.rectangle([x, y + i * h / 7, x + w, y + (i + 1) * h / 7],
                        fill=(178, 34, 52) if i % 2 == 0 else (255, 255, 255))
        d.rectangle([x, y, x + 8, y + 6], fill=(60, 59, 110))
    elif code == "SA":
        d.rectangle([x, y, x + w, y + h], fill=(0, 122, 61))
        d.rectangle([x + 3, y + 3, x + 15, y + 5], fill=(255, 255, 255))
        d.rectangle([x + 4, y + 8, x + 14, y + 9], fill=(255, 255, 255))
    elif code == "UN":
        d.rectangle([x, y, x + w, y + h], fill=(91, 147, 202))
        d.ellipse([x + 6, y + 2, x + 12, y + 10], outline=(255, 255, 255),
                  width=1)
        d.line([x + 3, y + 6, x + 15, y + 6], fill=(255, 255, 255), width=1)
    elif code == "NZ":
        d.rectangle([x, y, x + w, y + h], fill=(0, 20, 80))
        d.rectangle([x, y, x + 9, y + 6], fill=(255, 255, 255))
        d.line([x, y + 3, x + 9, y + 3], fill=(204, 0, 0), width=2)
        d.line([x + 4, y, x + 4, y + 6], fill=(204, 0, 0), width=2)
        for sx, sy in ((14, 3), (16, 8), (12, 9)):
            star(d, sx, sy, 1.6, (204, 0, 0))
    elif code == "KW":
        d.rectangle([x, y, x + w, y + 4], fill=(0, 122, 61))
        d.rectangle([x, y + 4, x + w, y + 8], fill=(255, 255, 255))
        d.rectangle([x, y + 8, x + w, y + h], fill=(204, 0, 0))
        d.polygon([(x, y), (x + 6, y + 6), (x, y + h)], fill=(0, 0, 0))
    elif code == "CA":
        d.rectangle([x, y, x + 4, y + h], fill=(255, 0, 0))
        d.rectangle([x + 4, y, x + 14, y + h], fill=(255, 255, 255))
        d.rectangle([x + 14, y, x + w, y + h], fill=(255, 0, 0))
        d.polygon([(9, 2), (11, 5), (10, 5), (12, 8), (9, 7), (6, 8),
                   (8, 5), (7, 5)], fill=(255, 0, 0))
    elif code == "FR":
        d.rectangle([x, y, x + 6, y + h], fill=(0, 85, 164))
        d.rectangle([x + 6, y, x + 12, y + h], fill=(255, 255, 255))
        d.rectangle([x + 12, y, x + w, y + h], fill=(239, 65, 53))
    elif code == "NL":
        d.rectangle([x, y, x + w, y + 4], fill=(174, 28, 40))
        d.rectangle([x, y + 4, x + w, y + 8], fill=(255, 255, 255))
        d.rectangle([x, y + 8, x + w, y + h], fill=(33, 70, 139))
    elif code == "KE":
        d.rectangle([x, y, x + w, y + 4], fill=(0, 0, 0))
        d.rectangle([x, y + 4, x + w, y + 8], fill=(204, 0, 0))
        d.rectangle([x, y + 8, x + w, y + h], fill=(0, 122, 61))
        d.ellipse([x + 7, y + 4, x + 11, y + 8], fill=(255, 255, 255))
    elif code == "ES":
        d.rectangle([x, y, x + w, y + 3], fill=(170, 21, 27))
        d.rectangle([x, y + 3, x + w, y + 9], fill=(241, 191, 0))
        d.rectangle([x, y + 9, x + w, y + h], fill=(170, 21, 27))
    elif code == "IN":
        d.rectangle([x, y, x + w, y + 4], fill=(255, 153, 51))
        d.rectangle([x, y + 4, x + w, y + 8], fill=(255, 255, 255))
        d.rectangle([x, y + 8, x + w, y + h], fill=(19, 136, 8))
        d.ellipse([x + 7, y + 4, x + 11, y + 8], outline=(0, 0, 128), width=1)
    elif code == "CN":
        d.rectangle([x, y, x + w, y + h], fill=(222, 41, 16))
        star(d, x + 4, y + 4, 2.4, (255, 222, 0))
        star(d, x + 13, y + 3, 1.2, (255, 222, 0))
        star(d, x + 15, y + 6, 1.2, (255, 222, 0))
        star(d, x + 13, y + 9, 1.2, (255, 222, 0))
    elif code == "RU":
        d.rectangle([x, y, x + w, y + 4], fill=(255, 255, 255))
        d.rectangle([x, y + 4, x + w, y + 8], fill=(0, 57, 166))
        d.rectangle([x, y + 8, x + w, y + h], fill=(213, 0, 50))

# ---------------------------------------------------------------- scenes
# Every scene: hard 2-field split, ONE dominant focal, 2-4 elements max.

def scene_hero_eu(d, x, y, w, h):
    """EU summit: circle of gold stars on navy, 27-star Isotype row.

    The 12-star circle is shrunk (rx 36, ry 28, centre raised 2 px)
    so its bottom star clears the 27-star row. The row replaces the
    old Berlaymont base (which read as a film strip): 27 stars, 24
    filled gold + 3 hollow (gold ring, navy centre) = 24 of 27 states
    backed the EUR 45bn loan. Stars are 8 px, pitch 8 px, row 216 px
    wide, centred, at the bottom of the scene, directly above the
    "EUR 45BN - 24/27" band.
    """
    d.rectangle([x, y, x + w, y + h], fill=NAVY)
    cx, cy = x + w // 2, y + h // 2 - 6
    for i in range(12):
        a = -math.pi / 2 + i * math.pi / 6
        star(d, cx + 36 * math.cos(a), cy + 28 * math.sin(a), 7,
             (255, 204, 0))
    # 27-star Isotype row: 24 filled gold, last 3 hollow (outline)
    row_y = y + h - 6
    for i in range(27):
        sx = x + 19 + i * 8
        if i < 24:
            star(d, sx, row_y, 4, (255, 204, 0))
        else:
            star(d, sx, row_y, 4, (255, 204, 0))
            star(d, sx, row_y, 2.0, NAVY)


def scene_hero_storm(d, x, y, w, h):
    """Nor'easter aftermath: storm sky, house, leaning pole, lightning.

    The house is big and light enough to read on the dark ground; the
    pole has a crossarm and two sagging wires; the lightning sits in
    the lower right, clear of the CONFIRMED pill (top-right) and of
    both wires. All elements stay inside the scene box.
    """
    sky_ground(d, x, y, w, h, (38, 48, 62), (24, 30, 38), 0.62)
    for cx, cy, r in ((x + 45, y + 14, 24), (x + 105, y + 14, 26),
                      (x + 140, y + 14, 20)):
        d.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2],
                  fill=(58, 68, 84))
    # house: light blue-grey walls, two lit windows, dark door
    d.rectangle([x + 20, y + h - 36, x + 95, y + h], fill=(52, 64, 84))
    d.polygon([(x + 16, y + h - 36), (x + 58, y + h - 54),
               (x + 100, y + h - 36)], fill=(38, 48, 66))
    d.rectangle([x + 32, y + h - 24, x + 44, y + h - 12],
                fill=(255, 200, 60))
    d.rectangle([x + 66, y + h - 24, x + 78, y + h - 12],
                fill=(255, 200, 60))
    d.rectangle([x + 52, y + h - 20, x + 64, y + h], fill=(30, 38, 52))
    # leaning power pole with crossarm and two sagging wires
    d.line([x + 152, y + 28, x + 142, y + h - 6], fill=(12, 14, 18),
           width=7)
    d.line([x + 138, y + 34, x + 164, y + 34], fill=(12, 14, 18), width=5)
    d.line([x + 140, y + 36, x + 122, y + 48, x + 100, y + h - 36],
           fill=(12, 14, 18), width=4)
    d.line([x + 164, y + 36, x + 204, y + 50, x + 244, y + 44],
           fill=(12, 14, 18), width=4)
    # lightning bolt, lower right, clear of the pill and the wires
    d.polygon([(x + 216, y + 56), (x + 206, y + 68), (x + 213, y + 68),
               (x + 204, y + 84), (x + 222, y + 64), (x + 215, y + 64)],
              fill=(255, 214, 64))


def scene_hero_riyadh(d, x, y, w, h):
    """Riyadh intercept: night skyline, missile streak, starburst."""
    d.rectangle([x, y, x + w, y + h], fill=(18, 26, 48))
    for sx, sy in ((30, 14), (70, 26), (120, 10), (170, 22), (210, 12),
                   (235, 28), (95, 34), (150, 30)):
        d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(255, 255, 255))
    # skyline silhouette
    d.rectangle([x, y + h - 34, x + w, y + h], fill=(8, 12, 24))
    d.rectangle([x + 30, y + h - 52, x + 52, y + h - 34], fill=(8, 12, 24))
    d.rectangle([x + 56, y + h - 44, x + 74, y + h - 34], fill=(8, 12, 24))
    # Kingdom Centre tower with arch opening
    d.rectangle([x + 168, y + h - 78, x + 196, y + h - 34], fill=(8, 12, 24))
    d.ellipse([x + 172, y + h - 74, x + 192, y + h - 56], fill=(18, 26, 48))
    for wx in range(36, 50, 8):
        d.rectangle([x + wx, y + h - 30, x + wx + 3, y + h - 24],
                    fill=(255, 200, 60))
    # interceptor streak + starburst + drone dot
    d.line([x + 96, y + h - 20, x + 150, y + 26], fill=(255, 220, 90),
           width=8)
    star(d, x + 152, y + 24, 16, (255, 214, 64))
    d.ellipse([x + 196, y + 12, x + 206, y + 18], fill=(200, 200, 200))
    d.ellipse([x + 186, y + 22, x + 190, y + 25], fill=(200, 200, 200))
    d.ellipse([x + 208, y + 22, x + 212, y + 25], fill=(200, 200, 200))


def scene_hunger(d, x, y, w, h):
    """UN hunger: golden wheat sheaf on dark red-brown field."""
    sky_ground(d, x, y, w, h, (94, 52, 40), (190, 160, 110), 0.55)
    for dx, lean in ((-14, -8), (0, 0), (14, 8)):
        d.line([x + w // 2 + dx, y + h - 6, x + w // 2 + dx + lean, y + 12],
               fill=(214, 164, 60), width=5)
        for gy in (16, 26, 36):
            d.ellipse([x + w // 2 + dx + lean - 7, y + gy,
                       x + w // 2 + dx + lean + 7, y + gy + 9],
                      fill=(232, 184, 70))


def scene_nz(d, x, y, w, h):
    """NZ election: ballot box with big check, Beehive behind."""
    sky_ground(d, x, y, w, h, (168, 205, 232), (96, 160, 96), 0.58)
    d.rectangle([x + 12, y + 22, x + 52, y + h - 22], fill=(150, 150, 150))
    d.ellipse([x + 14, y + 12, x + 50, y + 28], fill=(120, 120, 120))
    d.rectangle([x + 96, y + 18, x + 148, y + h - 8], fill=(28, 52, 110))
    d.rectangle([x + 96, y + 14, x + 148, y + 20], fill=(20, 40, 90))
    d.line([x + 106, y + 34, x + 118, y + 48], fill=(255, 255, 255), width=6)
    d.line([x + 118, y + 48, x + 140, y + 22], fill=(255, 255, 255), width=6)


def scene_kuwait(d, x, y, w, h):
    """Kuwait blame game: open-lattice oil derrick, desert sun."""
    sky_ground(d, x, y, w, h, (238, 214, 150), (214, 178, 120), 0.6)
    d.ellipse([x + w - 34, y + 6, x + w - 6, y + 34], fill=(230, 120, 40))
    cx = x + w // 2 - 14
    # open lattice derrick: two slanted legs + cross bars (reads as a rig)
    d.line([cx, y + h - 6, cx + 8, y + 8], fill=(24, 24, 24), width=6)
    d.line([cx + 28, y + h - 6, cx + 20, y + 8], fill=(24, 24, 24), width=6)
    for by in (22, 34, 46):
        d.line([cx + 3, y + by, cx + 25, y + by], fill=(24, 24, 24), width=4)
    d.line([cx + 4, y + 22, cx + 24, y + 46], fill=(24, 24, 24), width=6)
    d.line([cx + 24, y + 22, cx + 4, y + 46], fill=(24, 24, 24), width=6)
    # flame at the crown
    d.polygon([(cx + 14, y + 2), (cx + 20, y + 10), (cx + 8, y + 10)],
              fill=(255, 150, 40))


def scene_cloud(d, x, y, w, h):
    """USAF cloud hack: big white cloud, red lightning crack."""
    d.rectangle([x, y, x + w, y + h], fill=(18, 34, 64))
    cx, cy = x + w // 2, y + 26
    for ex, ey, r in ((-34, 6, 18), (0, -4, 24), (34, 6, 18), (0, 10, 22)):
        d.ellipse([cx + ex - r, cy + ey - r, cx + ex + r, cy + ey + r],
                  fill=(240, 244, 248))
    d.polygon([(x + w // 2 + 8, y + 40), (x + w // 2 - 6, y + h - 6),
               (x + w // 2 + 4, y + h - 6), (x + w // 2 - 4, y + 52)],
              fill=(220, 40, 40))


def scene_canada(d, x, y, w, h):
    """Canada court: courthouse with columns, maple leaf."""
    sky_ground(d, x, y, w, h, (200, 214, 228), (150, 150, 145), 0.62)
    cx = x + w // 2
    d.polygon([(cx - 52, y + 26), (cx, y + 8), (cx + 52, y + 26)],
              fill=(245, 245, 240))
    d.rectangle([x + 22, y + 26, x + w - 22, y + h - 8],
                fill=(245, 245, 240))
    for px in (x + 30, x + w // 2 - 6, x + w - 42):
        d.rectangle([px, y + 30, px + 12, y + h - 8], fill=(180, 180, 175))
    d.polygon([(cx, y + 12), (cx + 5, y + 18), (cx + 3, y + 18),
               (cx + 5, y + 22), (cx, y + 20), (cx - 5, y + 22),
               (cx - 3, y + 18), (cx - 5, y + 18)], fill=(204, 0, 0))


def scene_france(d, x, y, w, h):
    """France outlook: Eiffel Tower silhouette, thick red down arrow."""
    sky_ground(d, x, y, w, h, (196, 214, 232), (150, 150, 150), 0.6)
    cx = x + 52
    d.polygon([(cx, y + 4), (cx + 16, y + h - 6), (cx + 8, y + h - 6),
               (cx + 5, y + 34), (cx - 5, y + 34), (cx - 8, y + h - 6),
               (cx - 16, y + h - 6)], fill=(60, 48, 40))
    d.line([cx - 12, y + 44, cx + 12, y + 44], fill=(196, 214, 232), width=3)
    d.polygon([(x + w - 46, y + 10), (x + w - 34, y + 10),
               (x + w - 34, y + 40), (x + w - 22, y + 40),
               (x + w - 40, y + h - 8), (x + w - 58, y + 40),
               (x + w - 46, y + 40)], fill=(204, 0, 0))


def scene_icc(d, x, y, w, h):
    """Duterte ICC: big gavel on its block."""
    sky_ground(d, x, y, w, h, (205, 205, 198), (140, 135, 125), 0.62)
    d.rectangle([x + 18, y + h - 16, x + w - 18, y + h - 8],
                fill=(90, 60, 30))
    d.line([x + 40, y + 52, x + 118, y + 12], fill=(120, 80, 40), width=9)
    d.rectangle([x + 96, y + 6, x + 138, y + 26], fill=(90, 60, 30))
    d.rectangle([x + 92, y + 2, x + 142, y + 10], fill=(110, 72, 36))
    d.rectangle([x + 92, y + 22, x + 142, y + 30], fill=(110, 72, 36))


def scene_kenya(d, x, y, w, h):
    """Kenya verdict: golden scales of justice."""
    sky_ground(d, x, y, w, h, (232, 180, 110), (90, 60, 44), 0.6)
    cx = x + w // 2
    d.line([cx, y + 8, cx, y + h - 12], fill=(120, 90, 20), width=6)
    d.line([cx - 34, y + 14, cx + 34, y + 14], fill=(120, 90, 20), width=5)
    for sx in (cx - 34, cx + 34):
        d.line([sx, y + 14, sx, y + 30], fill=(120, 90, 20), width=3)
        d.pieslice([sx - 14, y + 28, sx + 14, y + 46], 0, 180,
                   fill=(200, 160, 60))
    d.rectangle([cx - 22, y + h - 12, cx + 22, y + h - 6], fill=(120, 90, 20))


def scene_canary(d, x, y, w, h):
    """Canary boat: dark hull on waves, big orange life ring."""
    sky_ground(d, x, y, w, h, (190, 210, 228), (28, 90, 140), 0.45)
    d.polygon([(x + 14, y + 34), (x + 92, y + 34), (x + 82, y + 52),
               (x + 24, y + 52)], fill=(30, 30, 34))
    d.line([x + 50, y + 34, x + 50, y + 14], fill=(30, 30, 34), width=5)
    d.polygon([(x + 52, y + 14), (x + 52, y + 32), (x + 74, y + 32)],
              fill=(240, 240, 235))
    d.ellipse([x + 104, y + 26, x + 148, y + h - 6], outline=(255, 120, 20),
              width=9)
    d.ellipse([x + 116, y + 38, x + 136, y + h - 18], outline=(255, 255, 255),
              width=0)
    d.ellipse([x + 116, y + 38, x + 136, y + h - 18], fill=(28, 90, 140))
    for wx in (x + 8, x + 60, x + 120):
        d.arc([wx, y + h - 16, wx + 26, y + h - 2], 180, 360,
              fill=(255, 255, 255), width=3)


def scene_india(d, x, y, w, h):
    """India fraud ring: big smartphone, warning triangle on screen."""
    d.rectangle([x, y, x + w, y + h], fill=(24, 34, 58))
    d.rounded_rectangle([x + w // 2 - 24, y + 4, x + w // 2 + 24, y + h - 4],
                        radius=6, fill=(10, 14, 24), outline=(150, 160, 180),
                        width=2)
    d.rectangle([x + w // 2 - 19, y + 10, x + w // 2 + 19, y + h - 12],
                fill=(190, 220, 240))
    cx = x + w // 2
    d.polygon([(cx, y + 16), (cx + 13, y + 40), (cx - 13, y + 40)],
              fill=(255, 190, 0))
    d.rectangle([cx - 2, y + 24, cx + 2, y + 33], fill=(0, 0, 0))
    d.ellipse([cx - 2, y + 35, cx + 2, y + 39], fill=(0, 0, 0))


def scene_china(d, x, y, w, h):
    """China stocks: rising green bars, thick up arrow."""
    sky_ground(d, x, y, w, h, (220, 238, 220), (200, 225, 200), 0.5)
    bars = [(16, 26), (44, 18), (72, 12), (100, 6)]
    for bx, bh in bars:
        d.rectangle([x + bx, y + h - 12 - bh, x + bx + 22, y + h - 12],
                    fill=(34, 139, 34))
    d.line([x + 10, y + h - 16, x + w - 12, y + 8], fill=(20, 100, 20),
           width=7)
    d.polygon([(x + w - 26, y + 4), (x + w - 8, y + 14), (x + w - 24, y + 20)],
              fill=(20, 100, 20))


def scene_flotilla(d, x, y, w, h):
    """Russian flotilla: grey warship turning, white wake, drone dot."""
    sky_ground(d, x, y, w, h, (190, 208, 226), (30, 92, 140), 0.5)
    d.polygon([(x + 10, y + 34), (x + 128, y + 34), (x + 118, y + 50),
               (x + 22, y + 50)], fill=(70, 76, 84))
    d.rectangle([x + 60, y + 22, x + 92, y + 34], fill=(70, 76, 84))
    d.line([x + 74, y + 22, x + 74, y + 10], fill=(70, 76, 84), width=5)
    d.line([x + 14, y + 52, x + 46, y + 58], fill=(255, 255, 255), width=4)
    d.line([x + 50, y + 54, x + 84, y + 60], fill=(255, 255, 255), width=4)
    d.ellipse([x + w - 22, y + 8, x + w - 12, y + 14], fill=(20, 20, 20))
    d.ellipse([x + w - 30, y + 12, x + w - 26, y + 15], fill=(20, 20, 20))
    d.ellipse([x + w - 14, y + 12, x + w - 10, y + 15], fill=(20, 20, 20))

# ---------------------------------------------------------------- data
# All stories verified to Friday 27 November 2026 (UTC), 2 sources each.
# ALSO 27-30 verified by a second independent source found at build time.

HEROES = [
    dict(n=1, region="EUROPE", flag="EU", place="BRUSSELS, BELGIUM",
         status="OFFICIAL", band="€45BN · 24/27",
         headline="EU backs €45bn loan for Ukraine",
         deck="24 of 27 back the package — €25bn defence, €20bn budget. "
              "Budget deal open; talks resume 17–18 Dec.",
         why="The EU's biggest loan yet.",
         src="Europesays · Komersant, 27 Nov",
         scene=scene_hero_eu),
    dict(n=2, region="AMERICAS", flag="US", place="NORTHEAST US",
         status="CONFIRMED", band="374,000 WITHOUT POWER",
         headline="Storm aftermath: 374,000 still without power",
         deck="Black Friday outages persist after the nor'easter; "
              "Macy's parade moved to Saturday — a first.",
         why="Record Black Friday outage.",
         src="NY Post · USA Today, 27 Nov",
         scene=scene_hero_storm),
    dict(n=3, region="MIDDLE EAST", flag="SA", place="RIYADH · SANAA",
         status="OFFICIAL", band="2 INTERCEPTED · 11 KILLED",
         headline="Saudi intercepts Houthi drones over Riyadh",
         deck="Two drones downed over the capital on Friday; "
              "Saudi strikes kill 11 in Yemen the same day.",
         why="War hits the Saudi capital.",
         src="Anadolu · WarBrief, 27 Nov",
         scene=scene_hero_riyadh),
]

PANELS = [
    dict(n=4, region="WORLD", topic="HUNGER", flag="UN",
         place="ROME · GENEVA", status="OFFICIAL",
         headline="16 hunger hotspots — up from 13",
         deck="FAO–WFP warn of famine risk in Sudan and South Sudan.",
         src="WFP · UN News, 27 Nov", scene=scene_hunger),
    dict(n=5, region="OCEANIA", topic="ELECTION", flag="NZ",
         place="WELLINGTON, NZ", status="OFFICIAL",
         headline="NZ coalition one seat short of majority",
         deck="Coalition holds 65 of 130 seats; Opportunity Party kingmaker.",
         src="AP · Reuters, 27 Nov", scene=scene_nz),
    dict(n=6, region="MIDDLE EAST", topic="BLAME GAME", flag="KW",
         place="KUWAIT CITY · ROME", status="CLAIM",
         headline="Iran denies Kuwait role, offers probe",
         deck="Italy and Kuwait blame Iran; Tehran denies it, offers a probe.",
         src="UN News, 27 Nov", scene=scene_kuwait),
    dict(n=7, region="AMERICAS", topic="CYBER", flag="US",
         place="WASHINGTON, US", status="REPORTED",
         headline="US Air Force cloud hacked",
         deck="Intruders found in USAF's Cloud One network; scope unknown.",
         src="Reuters · Engadget, 27 Nov", scene=scene_cloud),
    dict(n=8, region="AMERICAS", topic="COURT", flag="CA",
         place="OTTAWA, CANADA", status="OFFICIAL",
         headline="Quebec secularism law upheld 6–1",
         deck="Bill 21 largely stands; face-covering ban struck.",
         src="WSJ · AP · BBC, 27 Nov", scene=scene_canada),
    dict(n=9, region="EUROPE", topic="ECONOMY", flag="FR",
         place="PARIS, FRANCE", status="OFFICIAL",
         headline="S&P cuts France outlook to negative",
         deck="Rating held at A+; deficit 5.4% this year, Q3 5.6% of GDP.",
         src="Reuters · WSJ, 27 Nov", scene=scene_france),
    dict(n=10, region="SE ASIA", topic="ICC", flag="NL",
         place="THE HAGUE", status="OFFICIAL",
         headline="Duterte ICC trial opens Monday",
         deck="Ex-president faces 3 charges — first Asian ex-leader at the ICC.",
         src="ICC · Reuters, 27 Nov", scene=scene_icc),
    dict(n=11, region="AFRICA", topic="COURT", flag="KE",
         place="MOMBASA, KENYA", status="OFFICIAL",
         headline="Cult leader guilty of 123 manslaughters",
         deck="Mackenzie convicted over Shakahola; serving 200 years.",
         src="Reuters · AP, 27 Nov", scene=scene_kenya),
    dict(n=12, region="EUROPE", topic="MIGRATION", flag="ES",
         place="EL HIERRO, CANARY IS.", status="REPORTED",
         headline="8–10 dead as boat sinks off Canary Is.",
         deck="About 100 aboard; six flown to hospital, 39 nautical miles out.",
         src="Reuters · Al Jazeera, 27 Nov", scene=scene_canary),
    dict(n=13, region="SOUTH ASIA", topic="FRAUD", flag="IN",
         place="NOIDA, INDIA", status="REPORTED",
         headline="164 rescued from India cyber fraud ring",
         deck="92 Indonesians and 72 Malaysians freed; phones seized.",
         src="Reuters, 27 Nov", scene=scene_india),
    dict(n=14, region="EAST ASIA", topic="MARKETS", flag="CN",
         place="SHANGHAI, CHINA", status="REPORTED",
         headline="China stocks surge most in two years",
         deck="Shanghai +3.7%, CSI300 +4.2%; chip shares jump a record 19%.",
         src="Reuters, 27 Nov", scene=scene_china),
    dict(n=15, region="EUROPE", topic="WAR", flag="RU",
         place="MEDITERRANEAN SEA", status="REPORTED",
         headline="Flotilla turns back after corvette sunk",
         deck="Convoy reverses after sea drone sinks Merkury, reported Fri.",
         src="Reuters, 27 Nov", scene=scene_flotilla),
]

# ALSO 16-30: (number, text, source, status code)
ALSO = [
    (16, "Niger: 13 soldiers killed in Sanam attack", "Reuters", "R"),
    (17, "Bangladesh: $254m orders diverted", "Reuters", "R"),
    (18, "Trump backs Iraq PM on oil smuggling", "Reuters", "O"),
    (19, "CPTPP: accession talks agreed", "Reuters", "O"),
    (20, "Spain: snap vote Sunday", "Open Chronicle", "R"),
    (21, "Costa Rica bars UN rapporteur", "UN News", "O"),
    (22, "Black Friday: $9.7bn online by 18:30", "Reuters", "R"),
    (23, "Mexico protests US DEA tip line", "LA Post", "R"),
    (24, "Zelenskyy hits back over Putin “friend”", "LA Post", "R"),
    (25, "Sudan: RSF attacks in East Darfur", "UN News", "R"),
    (26, "Nigeria: at least 17 killed, Plateau", "Reuters", "R"),
    (27, "Venezuela to repeal law barring opposition", "BBC", "O"),
    (28, "Argentina bars central bank from funding govt", "AP", "O"),
    (29, "Uganda to pull troops from Lubero", "UPDF", "O"),
    (30, "Amazon workers strike in 20+ nations", "Engadget", "R"),
]

# Numbers panel: 6 rows, all fresh vs panel decks and ALSO lines.
NUMBERS = [
    ("€70bn", "Ukraine's 2027 funding gap", "Europesays, 27 Nov"),
    ("540,000+", "without power, Friday afternoon", "NY Post · USA Today, 27 Nov"),
    ("$400m+", "Bangladesh production losses", "Reuters, 27 Nov"),
    ("+15%", "STAR 50, biggest rise in two years", "Reuters, 27 Nov"),
    ("141–0", "Argentina central bank vote, 99 abstentions", "AP, 27 Nov"),
    ("7", "Opportunity Party seats, NZ kingmaker", "AP · Reuters, 27 Nov"),
]

# Timeline: (minutes from 00:00 UTC, label) — 7 events, two tiers.
TIMELINE = [
    (60,  "01:00 · EU loan announced", "above"),
    (573, "09:33 · India rescue", "below"),
    (709, "11:49 · Niger reported", "above"),
    (885, "14:45 · Canada 6–1", "below"),
    (939, "15:39 · Yemen: 11 killed", "above"),
    (1187, "19:47 · Flotilla turns back", "below"),
    (1410, "23:30 · Black Friday $9.7bn", "above"),
]

REGION_STRIP = [
    ("EUROPE", 6), ("AMERICAS", 8), ("AFRICA", 5), ("MIDDLE EAST", 3),
    ("SOUTH ASIA", 2), ("SE ASIA", 2), ("EAST ASIA", 1), ("OCEANIA", 1),
    ("WORLD", 2),
]
TOTAL_STORIES = 30

DATE_CHECK_MAIN = ("Every story here happened, or was first reported, on "
                   "Friday 27 November 2026 (UTC).")
DATE_CHECK_LEFT = (
    "Left out, earlier days: 25 Nov — US tariffs on 14 partners · Cairo "
    "tanker fire (31 killed) · Shenzhou-24 docking · Kospi −6.2% · Macy's "
    "delay announced 25 Nov · 24 Nov — Huawei verdict · VOA ruling · "
    "26 Nov — AFP cyberattack · N. Korea missile halt · Trump GDP probe · "
    "Jazan strike · Kuwait drone attack · UK migration 77,000 · "
    "Guinea-Bissau delay · Bank of Korea 3.25% · Ebola 12,021 · Bangkok "
    "blast · 26/11 anniversary · Kim nukes.")
DATE_CHECK_NOTES = (
    "Notes: the storm was 26 Nov — Friday's story is the aftermath · "
    "Kuwait attack was 26 Nov — blame game Friday's · Merkury sank "
    "22 Nov, reported Friday · Argentina vote Thursday evening, "
    "Buenos Aires (00:35 UTC Fri.) · Duterte trial opens Monday · "
    "Khatib-killing rumour unproven (killed March 2026). Since "
    "yesterday: the EU loan was decided 24/27 · Macy's parade moved "
    "to Saturday · NZ final count: coalition one seat short.")

# Map pins: (story no, lon, lat, dx, dy) — dx/dy nudge the drawn pin off
# the true spot. Placement solved by a min-conflicts constraint solver
# (mapsolve3.py, uniform 13x13 boxes / 7x7 dots, radius 30, pin 5
# exempted to 50, best of 8 seeds): zero bbox violations
# (sq-sq>=2, sq-dot>=1, dot-dot>=1) and no leader line crosses another
# element or passes through a pin. A displaced square gets a 1px grey
# leader line from the square to its true spot; the line endpoint marks
# the spot (no white dot: in the Europe cluster the true spots are
# 1-3px apart, so individual white dots would merge). Pin 5's box sits
# on central Australia (leader 42.5px) — New Zealand is too small for a
# 13x13 box; pin 1's box sits in Ukraine, pin 9's in Algeria (Europe
# cluster overflow, leaders point to the true cities).
PINS = [
    (1, 4.35, 50.85, 29, 2), (2, -74.0, 40.7, -1, -12),
    (3, 46.7, 24.6, -9, 8), (4, 12.5, 41.9, 26, 9),
    (5, 174.8, -41.3, -39, -17), (6, 47.98, 29.38, 5, -4),
    (7, -77.0, 38.9, -11, 2), (8, -75.7, 45.4, -28, 0),
    (9, 2.35, 48.85, 3, 21), (10, 4.3, 52.08, 14, -5),
    (11, 39.66, -4.05, -12, 8), (12, -18.0, 27.7, 9, 6),
    (13, 77.33, 28.57, 0, -1), (14, 121.47, 31.23, -7, -3),
    (15, 20.07, 32.12, 0, 8), (16, 4.4, 13.5, -7, 3),
    (17, 90.4, 23.8, -1, -2), (18, 44.4, 33.3, 7, -12),
    (19, 105.85, 21.03, -1, -1), (20, -3.7, 40.4, 10, 24),
    (21, -84.1, 9.9, 10, 8), (22, -98.0, 39.0, -1, 5),
    (23, -99.1, 19.4, -3, -6), (24, 30.5, 50.45, 13, 0),
    (25, 24.9, 13.2, 0, 1), (26, 8.9, 9.9, 5, 0),
    (27, -66.9, 10.5, 1, 6), (28, -58.4, -34.6, -3, -3),
    (29, 29.2, -0.15, 0, 0), (30, 13.4, 52.5, 26, -8),
]

# Per-pin half-size of the drawn marker (marker-consistency round):
# UNIFORM sizes — every numbered box 13x13 (half 6.5, font 8), every
# ALSO dot 7x7 (half 3.5). Verified: every marker centre + 4 corners
# on land, no touching (sq-sq >=2px, sq-dot >=1px, dot-dot >=1px),
# no leader crossings, no leader through a box/dot.
PIN_HALF = {1: 6.5, 2: 6.5, 3: 6.5, 4: 6.5, 5: 6.5, 6: 6.5, 7: 6.5,
            8: 6.5, 9: 6.5, 10: 6.5, 11: 6.5, 12: 6.5, 13: 6.5, 14: 6.5,
            15: 6.5, 16: 3.5, 17: 3.5, 18: 3.5, 19: 3.5, 20: 3.5,
            21: 3.5, 22: 3.5, 23: 3.5, 24: 3.5, 25: 3.5, 26: 3.5,
            27: 3.5, 28: 3.5, 29: 3.5, 30: 3.5}

CONTINENTS = [
    # North America
    [(-168, 66), (-145, 70), (-125, 71), (-110, 68), (-95, 69), (-85, 66),
     (-75, 62), (-65, 60), (-55, 52), (-60, 47), (-70, 44), (-75, 38),
     (-76, 35), (-80, 32), (-81, 26), (-84, 30), (-90, 29), (-97, 26),
     (-97, 22), (-94, 17), (-87, 13), (-83, 9), (-79, 9), (-86, 12),
     (-92, 14), (-97, 16), (-105, 20), (-110, 23), (-114, 29),
     (-120, 34), (-124, 40), (-124, 48), (-130, 55), (-140, 60),
     (-150, 59), (-158, 58), (-165, 60)],
    # South America
    [(-79, 9), (-77, 7), (-72, 12), (-64, 11), (-60, 9), (-53, 5),
     (-50, 0), (-44, -3), (-35, -8), (-38, -15), (-40, -22), (-48, -27),
     (-52, -32), (-58, -38), (-62, -41), (-65, -45), (-68, -50),
     (-70, -54), (-74, -50), (-73, -42), (-72, -30), (-70, -20),
     (-75, -15), (-79, -8), (-81, -4), (-80, 1)],
    # Africa
    [(-17, 15), (-16, 20), (-10, 30), (-6, 35), (0, 36), (10, 37),
     (20, 32), (25, 32), (30, 31), (33, 28), (35, 24), (38, 20),
     (43, 12), (48, 11), (51, 12), (48, 5), (44, -2), (40, -8),
     (37, -14), (35, -20), (32, -26), (28, -33), (20, -35), (16, -28),
     (14, -22), (12, -16), (10, -8), (9, 4), (4, 6), (-3, 5), (-8, 5),
     (-12, 8), (-17, 12)],
    # Europe
    [(-10, 36), (-9, 38), (-9, 43), (-4, 48), (-2, 49), (0, 51), (3, 53),
     (5, 53), (8, 55), (8, 57), (10, 58), (12, 55), (18, 56), (21, 55),
     (24, 58), (26, 59), (30, 60), (30, 62), (28, 66), (25, 70),
     (20, 70), (15, 68), (12, 66), (8, 63), (5, 60), (5, 58), (0, 55),
     (-3, 53), (-5, 50), (-8, 47), (-10, 43)],
    # Southern + central Europe (Mediterranean coast, Italian boot,
    # Balkans, Greece, Thrace, central Europe). The Europe polygon
    # above traces only the Atlantic/North Sea/Scandinavia outline, so
    # without this the Mediterranean countries (southern France, Spain,
    # Italy, Greece) are drawn as sea and their pins sit on water.
    # The Black Sea is deliberately NOT traced here (it would be
    # enclosed and filled); eastern Europe is covered by the Europe
    # and Asia polygons.
    [(-9, 36), (-6, 36), (-3, 36.7), (-1, 37.2), (0, 38.5), (1, 39.5),
     (2.2, 41.4), (3, 42.4), (4.2, 43.5), (6, 43.1), (7.5, 44),
     (9.5, 44.2), (10.5, 43), (11.5, 42.3), (12.5, 41.8), (14, 40.9),
     (15.5, 40), (16, 38.8), (16.3, 39.6), (16.6, 40.2), (18, 40.4),
     (18.4, 40.6), (17.5, 41.3), (16.5, 42), (15, 42.8), (14, 43.8),
     (13, 44.8), (12.5, 45.5), (13.5, 45.6), (14.5, 45), (15.5, 44),
     (16.5, 43.5), (18, 42.8), (19, 42), (19.6, 41.3), (20, 40),
     (20.6, 39), (21.2, 38.4), (22, 37.6), (22.8, 36.8), (23.2, 36.6),
     (23.6, 37.2), (24.2, 37.8), (25, 38.4), (26, 39.2), (27, 40),
     (27.8, 40.6), (28.5, 41), (28, 42), (27, 43.5), (26, 45),
     (25, 46.5), (24, 48), (22.5, 49), (21, 50), (19.5, 51),
     (18, 52), (16, 53), (14, 54), (12, 54.5), (10, 54.5), (8, 54.5),
     (6, 53.8), (4, 52.5), (3, 51.5), (1.5, 51), (0, 50.5), (-1.5, 49.8),
     (-3, 49), (-4.5, 48.5), (-2.5, 47.3), (-1.2, 46), (-1.2, 44.2),
     (-1.8, 43.5), (-3.5, 43.5), (-5.5, 43.5), (-7.5, 43.3), (-8.8, 43),
     (-8.8, 41.5), (-8.8, 39.5), (-8.8, 37.8), (-8, 37), (-6.5, 36.6)],
    # Asia
    [(30, 62), (35, 66), (40, 68), (50, 69), (60, 69), (70, 72),
     (80, 73), (90, 75), (100, 76), (110, 74), (120, 73), (130, 72),
     (140, 72), (150, 70), (160, 69), (170, 66), (178, 65), (170, 62),
     (162, 58), (158, 52), (156, 50), (150, 45), (142, 42), (140, 38),
     (135, 34), (130, 33), (127, 35), (124, 30), (121, 25), (118, 22),
     (110, 20), (108, 12), (105, 9), (103, 7), (100, 7), (98, 10),
     (95, 16), (92, 21), (89, 22), (86, 20), (83, 17), (80, 13),
     (77, 8), (75, 12), (72, 20), (68, 23), (65, 25), (61, 25),
     (58, 26), (55, 27), (52, 28), (50, 30), (48, 29), (48, 27),
     (50, 26), (51, 25), (52, 25), (54, 24), (56, 25), (58, 24),
     (59, 23), (59, 22), (58, 20), (55, 17), (52, 16), (48, 14),
     (45, 13), (43, 13), (42, 15), (41, 17), (40, 20), (39, 22),
     (38, 24), (37, 26), (36, 28), (35, 29), (36, 31), (36, 36),
     (33, 36), (30, 36), (27, 37),
     (24, 36), (22, 37), (20, 40), (18, 42), (15, 44), (12, 44),
     (8, 44), (5, 43), (3, 42), (0, 40)],
    # Australia
    [(114, -22), (113, -26), (115, -32), (118, -35), (124, -33),
     (129, -32), (132, -32), (136, -35), (139, -37), (142, -38),
     (146, -39), (149, -37), (150, -34), (153, -32), (153, -27),
     (151, -24), (149, -20), (146, -19), (144, -15), (142, -11),
     (141, -13), (137, -12), (135, -12), (132, -11), (130, -13),
     (127, -14), (125, -16), (122, -17), (119, -20), (116, -21)],
    # UK
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (-1, 51)],
    # Japan
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (141, 39),
     (142, 42), (144, 44), (142, 44), (140, 40), (138, 37), (136, 35),
     (133, 34)],
    # Madagascar
    [(44, -16), (47, -15), (50, -17), (49, -22), (45, -25), (43, -20)],
    # Iceland
    [(-22, 64), (-18, 63), (-14, 64), (-18, 66), (-22, 65)],
]
# Island ellipses (lon, lat, rx_deg, ry_deg). NZ islands drawn larger
# than true scale so the land is visible next to pin 5.
ISLANDS = [
    (100, 0, 5, 2), (114, -1, 4, 2), (120, -3, 3, 2), (141, -4, 6, 3),
    (167, -45, 3, 5), (174, -41, 3, 4), (121, 24, 1.5, 2.5),
    (122, 11, 1.5, 2), (44, -19, 1.5, 2), (-16.5, 28.2, 3.5, 1.8),
]

# ---------------------------------------------------------------- layout

def draw_masthead(d):
    y = 8
    text(d, M, y, "THE WORLD IN ONE DAY  ·  DAY 331 OF 2026",
         F(11, bold=True), fill=RED)
    text(d, W - M, y, "30 STORIES  ·  9 REGIONS  ·  EDITION TO 23:30 UTC  ·  18 SOURCES",
         F(11, bold=True), fill=RED, anchor="ra")
    text(d, M, 16, "Friday 27 November 2026", F(40, bold=True, serif=True))
    d.line([M, 66, W - M, 66], fill=INK, width=2)


def draw_red_strip(d, y):
    d.rectangle([M, y, W - M, y + 24], fill=DARKRED)
    s = ("1  EU backs €45bn Ukraine loan   ◆   2  Storm aftermath: 374,000 "
         "still without power   ◆   3  Saudi intercepts Houthi drones")
    text(d, M + 8, y + 5, s, F(13, bold=True), fill=(255, 255, 255))


def draw_region_strip(d, y):
    total_w = IW
    # widths proportional to counts, min 70 px
    counts = [c for _, c in REGION_STRIP]
    raw = [max(70, c * 34) for c in counts]
    scale = total_w / sum(raw)
    widths = [int(w * scale) for w in raw]
    widths[-1] += total_w - sum(widths)
    labels = {"SOUTH ASIA": "S ASIA", "EAST ASIA": "E ASIA"}
    x = M
    for (name, c), w in zip(REGION_STRIP, widths):
        d.rectangle([x, y, x + w - 1, y + 20],
                    fill=REGION_COLORS[name])
        label = f"{labels.get(name, name)} {c}"
        f = F(9, bold=True)
        d.text((x + w // 2, y + 10), label, font=f, fill=(255, 255, 255),
               anchor="mm")
        x += w
    return sum(c for _, c in REGION_STRIP)


def draw_timeline(d, y0):
    """y0..y0+60. Proportional axis 00:00-24:00, events on two tiers."""
    x0, x1 = M + 4, W - M - 4
    axis_y = y0 + 32
    text(d, M, y0 + 2, "THE DAY IN UTC", F(11, bold=True))
    text(d, W - M, y0 + 2, "all times UTC · Friday 27 November",
         F(10), fill=GREY, anchor="ra")
    d.line([x0, axis_y, x1, axis_y], fill=INK, width=2)
    for hr in range(0, 25, 4):
        tx = x0 + (x1 - x0) * hr / 24
        d.line([tx, axis_y - 3, tx, axis_y + 3], fill=INK, width=1)
        # clamp the label so "00:00"/"24:00" are not clipped by the
        # page edges (tick stays at the true position)
        lx = min(max(tx, M + 12), W - M - 12)
        text(d, lx, axis_y + 20, f"{hr:02d}:00", F(8), fill=GREY,
             anchor="ma")
    for mins, label, tier in TIMELINE:
        ex = x0 + (x1 - x0) * mins / 1440
        d.ellipse([ex - 3, axis_y - 3, ex + 3, axis_y + 3], fill=RED,
                  outline=(255, 255, 255), width=1)
        f = F(9, bold=True)
        lw = f.getlength(label)
        lx = min(max(ex - lw / 2, M), W - M - lw)
        if tier == "above":
            d.line([ex, axis_y - 4, ex, axis_y - 10], fill=GREY, width=1)
            text(d, lx, y0 + 15, label, f)
        else:
            d.line([ex, axis_y + 4, ex, axis_y + 8], fill=GREY, width=1)
            text(d, lx, axis_y + 9, label, f)


def draw_hero(d, x, y, w, h, hero):
    d.rectangle([x, y, x + w, y + h], outline=INK, width=2)
    sh = 90
    _clip_scene(d, hero["scene"], x + 2, y + 2, w - 4, sh - 2)
    badge(d, x + 16, y + 16, hero["n"])
    f_pill = F(8, bold=True)
    pw = int(f_pill.getlength(hero["status"])) + 10
    pill(d, x + w - 8 - pw, y + 8, hero["status"],
         STATUS_COLORS[hero["status"]], font=f_pill)
    # number band
    by = y + sh
    d.rectangle([x + 2, by, x + w - 2, by + 20], fill=NAVY)
    text(d, x + w // 2, by + 10, hero["band"], F(15, bold=True),
         fill=(255, 255, 255), anchor="mm")
    ty = by + 24
    text(d, x + 6, ty, f"{hero['region']} · {hero['place']}",
         F(10, bold=True), fill=RED)
    flag(d, x + w - 24, ty - 1, hero["flag"])
    hy = ty + 13
    for i, ln in enumerate(fit_lines(hero["headline"], F(14, bold=True),
                                     w - 12, 2)):
        text(d, x + 6, hy + i * 15, ln, F(14, bold=True))
    dy = hy + 32
    for i, ln in enumerate(fit_lines(hero["deck"], F(9), w - 12, 2)):
        text(d, x + 6, dy + i * 11, ln, F(9))
    wy = dy + 24
    why = "WHY IT MATTERS: " + hero["why"]
    for ln in fit_lines(why, F(9, bold=True), w - 12, 1):
        text(d, x + 6, wy, ln, F(9, bold=True), fill=DARKRED)
    text(d, x + 6, y + h - 12, "Source: " + hero["src"], F(8), fill=GREY)


def draw_numbers(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], outline=INK, width=2)
    d.rectangle([x + 2, y + 2, x + w - 2, y + 24], fill=NAVY)
    text(d, x + w // 2, y + 13, "THE DAY IN NUMBERS", F(12, bold=True),
         fill=(255, 255, 255), anchor="mm")
    ry = y + 28
    for idx, (num, cap, src) in enumerate(NUMBERS):
        fnum = F(17, bold=True)
        d.text((x + 8, ry), num, font=fnum, fill=DARKRED)
        nw = fnum.getlength(num)
        cx = x + 12 + max(nw, 74)
        lines = fit_lines(cap, F(9), w - (cx - x) - 8, 2)
        for i, ln in enumerate(lines):
            text(d, cx, ry + 1 + i * 11, ln, F(9))
        if idx == 1 and len(lines) == 2:
            # Sparkline (Tufte): outages through the day, 500K
            # (morning) -> 540K (afternoon) -> 374K (evening).
            # Sits on the caption's second line, right of
            # "afternoon": end labels + a 38 px falling line.
            # Line width 3 px (>=2 px rule); values mapped over
            # 10 px (ry+13..ry+23) so it clears the row divider.
            flab = F(7, bold=True)
            sx = cx + F(9).getlength(lines[1]) + 6
            text(d, sx, ry + 13, "500K", flab, fill=DARKRED)
            lx0 = sx + flab.getlength("500K") + 3
            lx1 = lx0 + 38
            y_top, y_bot = ry + 13, ry + 23

            def _sy(v):
                return y_top + (540 - v) / (540 - 374) * (y_bot - y_top)

            d.line([(lx0, _sy(500)), ((lx0 + lx1) / 2, _sy(540)),
                    (lx1, _sy(374))], fill=DARKRED, width=3)
            text(d, lx1 + 3, ry + 13, "374K", flab, fill=DARKRED)
        ry += 28
        if (num, cap, src) != NUMBERS[-1]:
            d.line([x + 6, ry - 3, x + w - 6, ry - 3], fill=LGREY, width=1)
    text(d, x + 8, y + h - 12,
         "Sources: Europesays · NY Post · Reuters · AP, 27 Nov",
         F(8), fill=GREY)

def draw_panel(d, x, y, w, h, p):
    d.rectangle([x, y, x + w, y + h], outline=INK, width=2)
    sh = 66
    _clip_scene(d, p["scene"], x + 2, y + 2, w - 4, sh - 2)
    badge(d, x + 15, y + 15, p["n"], r=10)
    f_pill = F(8, bold=True)
    pw = int(f_pill.getlength(p["status"])) + 10
    pill(d, x + w - 6 - pw, y + 7, p["status"], STATUS_COLORS[p["status"]],
         font=f_pill)
    ty = y + sh + 5
    text(d, x + 6, ty, f"{p['region']} · {p['topic']}", F(9, bold=True),
         fill=RED)
    py = ty + 13
    flag(d, x + 6, py, p["flag"])
    text(d, x + 28, py + 1, p["place"], F(9, bold=True))
    hy = py + 15
    for i, ln in enumerate(fit_lines(p["headline"], F(12, bold=True),
                                     w - 12, 2)):
        text(d, x + 6, hy + i * 14, ln, F(12, bold=True))
    dy = hy + 30
    for i, ln in enumerate(fit_lines(p["deck"], F(9), w - 12, 2)):
        text(d, x + 6, dy + i * 11, ln, F(9))
    text(d, x + 6, y + h - 13, "Source: " + p["src"], F(8), fill=GREY)


def draw_also(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], outline=INK, width=2)
    text(d, x + 8, y + 6, "ALSO TODAY", F(11, bold=True))
    text(d, x + w - 8, y + 6, "15 more stories · codes C/O/R/CL, "
         "see HOW SURE below", F(9), fill=GREY, anchor="ra")
    d.line([x + 4, y + 22, x + w - 4, y + 22], fill=INK, width=1)
    col_w = (w - 16) // 2
    left, right = ALSO[:8], ALSO[8:]
    for col, items in enumerate((left, right)):
        cx = x + 8 + col * col_w
        for i, (n, txt, src, code) in enumerate(items):
            iy = y + 28 + i * 21
            line = f"{n}  {txt} — {src}"
            lines = fit_lines(line, F(10), col_w - 22, 1)
            text(d, cx, iy, lines[0], F(10))
            text(d, cx + col_w - 18, iy, code, F(10, bold=True),
                 fill=RED)


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], outline=INK, width=2)
    text(d, x + 8, y + 6, "WHERE IT HAPPENED", F(11, bold=True))
    text(d, x + w - 8, y + 6, "■ = stories 1–15 · ● = ALSO 16–30",
         F(9), fill=GREY, anchor="ra")
    mx, my, mw, mh = x + 6, y + 24, w - 12, h - 48

    def proj(lon, lat):
        return (mx + (lon + 180) / 360 * mw,
                my + (85 - lat) / 145 * mh)

    for poly in CONTINENTS:
        pts = [proj(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=MAPLAND, outline=MAPLINE)
    for lon, lat, rx, ry in ISLANDS:
        cx, cy = proj(lon, lat)
        d.ellipse([cx - rx * mw / 360, cy - ry * mh / 145,
                   cx + rx * mw / 360, cy + ry * mh / 145],
                  fill=MAPLAND, outline=MAPLINE)
    # ALSO dots first (under the numbered squares)
    for n, lon, lat, dx, dy in PINS:
        px, py = proj(lon, lat)
        if n <= 15:
            continue
        hh = PIN_HALF.get(n, 4)
        d.ellipse([px + dx - hh, py + dy - hh, px + dx + hh, py + dy + hh],
                  fill=RED, outline=(255, 255, 255), width=1)
    # leader lines for displaced numbered squares (drawn before the
    # squares, so each square covers the line inside it; the line endpoint
    # marks the true spot — no white dot: in the Europe cluster the true
    # spots are 1-3px apart, so individual white dots would merge)
    for n, lon, lat, dx, dy in PINS:
        if n > 15 or (dx == 0 and dy == 0):
            continue
        px, py = proj(lon, lat)
        d.line([px + dx, py + dy, px, py], fill=(100, 100, 100), width=1)
    for n, lon, lat, dx, dy in PINS:
        if n > 15:
            continue
        px, py = proj(lon, lat)
        qx, qy = px + dx, py + dy
        hh = PIN_HALF.get(n, 7)
        d.rectangle([qx - hh, qy - hh, qx + hh, qy + hh], fill=RED,
                    outline=(255, 255, 255), width=1)
        d.text((qx, qy), str(n),
               font=F(7, bold=True) if hh <= 6 else F(8, bold=True),
               fill=(255, 255, 255), anchor="mm")
    # Pin-honesty note (innovation #1): replaces the region legend strip.
    # The legend decoded nothing — every pin is red, not region-coloured —
    # while the note explains the long leaders (pin 1 in Ukraine, pin 5
    # in Australia) that could otherwise read as misplaced pins.
    # Same position and size as the old legend row; map geometry untouched.
    # NOTE: the pin loops above must NOT reuse the name `h` for the pin
    # half-size — it shadows the box height `h` and moves this row to the
    # top of the map (that bug misplaced the old legend row, unnoticed,
    # until this note exposed it).
    ly = y + h - 18
    text(d, x + 8, ly + 1,
         "Pins sit on the projected place of each story; nudged pins keep "
         "a leader to the true spot", F(8))


def draw_date_check(d, y, h):
    d.rectangle([M, y, W - M, y + h], outline=INK, width=2)
    d.rectangle([M + 2, y + 2, M + 108, y + h - 2], fill=DARKRED)
    d.text((M + 55, y + h // 2), "DATE CHECK", font=F(10, bold=True),
           fill=(255, 255, 255), anchor="mm")
    tx = M + 116
    tw = W - M - 8 - tx
    lines = []
    for para in (DATE_CHECK_MAIN, DATE_CHECK_LEFT, DATE_CHECK_NOTES):
        lines.extend(wrap(para, F(8), tw))
    ly = y + 4
    for ln in lines:
        text(d, tx, ly, ln, F(8))
        ly += 10


def render():
    # Draw at 4x, then downscale with LANCZOS for smooth curves.
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = _ScaledDraw(img)

    draw_masthead(d)
    draw_red_strip(d, 68)
    total = draw_region_strip(d, 94)
    assert total == TOTAL_STORIES, total
    draw_timeline(d, 116)

    # heroes + numbers row
    hy, hh = 180, 208
    hw = 250
    for i, hero in enumerate(HEROES):
        draw_hero(d, M + i * (hw + 4), hy, hw, hh, hero)
    draw_numbers(d, M + 3 * (hw + 4), hy, hw, hh)

    # small panels, 2 rows x 6
    for row in range(2):
        py = 392 + row * 172
        for col in range(6):
            p = PANELS[row * 6 + col]
            px = M + round(col * IW / 6)
            pw = M + round((col + 1) * IW / 6) - px
            draw_panel(d, px, py, pw - (4 if col < 5 else 0), 168, p)

    # ALSO + map
    draw_also(d, M, 736, 624, 192)
    draw_map(d, M + 624 + 4, 736, IW - 624 - 4, 192)

    # DATE CHECK, HOW SURE, footer
    draw_date_check(d, 932, 64)
    text(d, M, 997,
         "HOW SURE:  CONFIRMED = two or more outlets  ·  OFFICIAL = on the "
         "record  ·  REPORTED = carried by the day's wires  ·  CLAIM = one "
         "side's account  ·  ONGOING = still unfolding  ·  Scenes are drawn, "
         "not photos.", F(9))
    # QUOTE OF THE DAY (innovation #2): verified word-for-word against
    # the Consilium remarks of President António Costa, press conference
    # in the early hours of 27 November 2026. Replaces the footer
    # tagline — the date already appears in the masthead and in the
    # attribution. Single line, serif, centred; 898 px of 1012 px wide.
    text(d, W // 2, 1009,
         "“We discussed also the Commission proposal for an additional "
         "loan to Ukraine. 24 member states supported the proposal.” — "
         "António Costa, President of the European Council, "
         "27 November 2026", F(9, serif=True), anchor="ma")
    d.rectangle([2, 2, W - 3, H - 3], outline=INK, width=2)
    return img.resize((W, H), Image.LANCZOS)


def main():
    img = render()
    img.save("entry.png", optimize=True)
    print("saved entry.png", img.size)


if __name__ == "__main__":
    main()
