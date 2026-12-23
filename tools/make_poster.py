# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools", "uharfbuzz"]
# ///
"""Draw the organization profile as one continuous animated poster.

Run from the repository root:

    uv run tools/make_poster.py

GitHub removes page styles, so a README cannot have a background. This script
draws the page as SVG slices that touch each other. Each slice is one link.
Every slice has a wide version and a phone version, and the script writes both
into profile/ together with profile/README.md. Text becomes outlines, so it
looks the same on every device. The chart shapes are decoration, not market data.
"""
import io
import math
import random
import re
import tempfile
import urllib.request
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

OUT = Path(__file__).resolve().parent.parent / "profile"
RAW = "https://raw.githubusercontent.com/thedailyprofiler/.github/main/profile/"
SITE = "https://www.thedailyprofiler.com"
BG, PANEL, GOLD, PALE, WHITE, GREY, DIM = "#070705", "#0e0d09", "#f7d000", "#fff07a", "#f4f6f7", "#a9adab", "#5d5a48"

# ---------------------------------------------------------------- type

FONTS = {
    "sora": ("ofl/sora/Sora%5Bwght%5D.ttf", {"wght": 800}),
    "semi": ("ofl/sora/Sora%5Bwght%5D.ttf", {"wght": 600}),
    "inter": ("ofl/inter/Inter%5Bopsz,wght%5D.ttf", {"wght": 500, "opsz": 18}),
    "mono": ("ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf", {"wght": 600}),
}


class Face:
    def __init__(self, path, axes):
        cached = Path(tempfile.gettempdir()) / ("tdp-" + re.sub(r"\W+", "-", path) + ".ttf")
        if not cached.exists():
            cached.write_bytes(urllib.request.urlopen("https://raw.githubusercontent.com/google/fonts/main/" + path, timeout=60).read())
        font = instancer.instantiateVariableFont(TTFont(cached), axes)
        data = io.BytesIO()
        font.save(data)
        self.font, self.glyphs, self.order = font, font.getGlyphSet(), font.getGlyphOrder()
        self.hb, self.upem = hb.Font(hb.Face(data.getvalue())), font["head"].unitsPerEm

    def shape(self, string):
        buf = hb.Buffer()
        buf.add_str(string)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": False, "calt": False})
        return [(self.order[i.codepoint], p.x_advance, p.x_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


FACES = {name: Face(*spec) for name, spec in FONTS.items()}


def num(value):
    return f"{value:.1f}".rstrip("0").rstrip(".") if "." in f"{value:.1f}" else f"{value:.1f}"


def width(string, size, face="inter", track=0):
    f = FACES[face]
    return sum(a for _, a, _ in f.shape(string)) * size / f.upem + track * max(len(string) - 1, 0)


def text(string, x, y, size, face="inter", fill=WHITE, anchor="start", track=0, attrs=""):
    f, k = FACES[face], size / FACES[face].upem
    x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * width(string, size, face, track)
    pen = SVGPathPen(f.glyphs, ntos=num)
    for glyph, advance, offset in f.shape(string):
        f.glyphs[glyph].draw(TransformPen(pen, (k, 0, 0, -k, x + offset * k, y)))
        x += advance * k + track
    return f'<path d="{pen.getCommands()}" fill="{fill}" {attrs}/>'


def lines(strings, x, y, size, leading, **kw):
    return "".join(text(s, x, y + i * leading, size, **kw) for i, s in enumerate(strings))


def wrap(string, size, room, face="inter"):
    out = [""]
    for word in string.split():
        trial = (out[-1] + " " + word).strip()
        if out[-1] and width(trial, size, face) > room:
            out.append(word)
        else:
            out[-1] = trial
    return out


# ---------------------------------------------------------------- parts

PATHS = re.findall(r'<path\s+d="([^"]+)"', (OUT / "logo.svg").read_text(encoding="utf8"))
_, PEAK, WORDS, MOTTO, ARROW = PATHS

DEFS = f"""<linearGradient id="g" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#e8a900"/><stop offset=".55" stop-color="{GOLD}"/><stop offset="1" stop-color="{PALE}"/></linearGradient>
<linearGradient id="s" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#9fb0b8"/><stop offset="1" stop-color="#fff"/></linearGradient>
<linearGradient id="v" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{GOLD}" stop-opacity=".5"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>
<radialGradient id="r"><stop stop-color="{GOLD}"/><stop offset=".35" stop-color="{GOLD}" stop-opacity=".42"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>"""

CSS = """@keyframes pulse{0%,100%{opacity:.45}50%{opacity:1}}
@keyframes run{to{stroke-dashoffset:0}}
.pulse{animation:pulse 3.6s ease-in-out infinite}
.edge{stroke-dasharray:70 930;stroke-dashoffset:1000;animation:run 5s linear infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""


def mark(cx, cy, scale):
    halo = "".join(
        f'<path d="{ARROW}" fill="none" stroke="{GOLD}" stroke-opacity="{o:.3f}" stroke-width="{w}" stroke-linejoin="round"/>'
        for w, o in [(4 + 5 * i, 0.075 - 0.0052 * i) for i in range(13)]
    )
    return (
        f'<g transform="translate({cx} {cy}) scale({scale}) translate(-212 -149.5)"><g class="pulse">{halo}</g>'
        f'<path d="{ARROW}" fill="url(#g)"/><path d="{PEAK}" fill="url(#s)"/>'
        f'<path class="edge" d="{ARROW}" fill="none" stroke="#fffbe0" stroke-width="3" stroke-linecap="round" pathLength="1000"/></g>'
    )


def wordmark(x, y, scale):
    return f'<g transform="translate({x} {y}) scale({scale}) translate(-433 -46)"><path d="{WORDS}" fill="#fff"/><path d="{MOTTO}" fill="{GOLD}"/></g>'


def label(string, x, y, size=20, anchor="start", fill=GOLD):
    return text(string, x, y, size, "mono", fill, anchor, track=size * 0.14)


def button(string, x, y, size=20):
    w = width(string, size, "mono", size * 0.08) + size * 3.9
    h = size * 2.5
    ax, ay = x + w - size * 1.75, y + h / 2
    return (
        f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h:.0f}" rx="{h / 2:.0f}" fill="{GOLD}"/>'
        + text(string, x + size * 1.2, ay + size * 0.36, size, "mono", BG, track=size * 0.08)
        + f'<path d="M{ax:.1f} {ay - size * 0.4:.1f}l{size * 0.42:.1f} {size * 0.4:.1f}l{-size * 0.42:.1f} {size * 0.4:.1f}" fill="none" stroke="{BG}" '
        f'stroke-width="{size * 0.16:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def chart(x0, x1, x2, top, bottom, count, seed, paths=26):
    """Candles from x0 to x1, then a fan of possible paths from x1 to x2."""
    mid, half, step = (top + bottom) / 2, (bottom - top) / 2, (x1 - x0) / count
    body = step * 0.58
    while True:
        rng, closes = random.Random(seed), [0.0]
        for i in range(count):
            closes.append(closes[-1] + rng.gauss(0, 1) + 0.95 * math.sin(i / 3.1 + seed))
        lo, hi = min(closes), max(closes)
        ys = [bottom - half * 0.3 - (c - lo) / (hi - lo) * half * 1.35 for c in closes]
        if abs(ys[-1] - mid) < half * 0.14:
            break
        seed += 1
    out = [f'<path d="M{x0} {y:.0f}H{x2}" stroke="#fff" stroke-opacity=".06" stroke-dasharray="3 9"/>' for y in (mid - half * 0.6, mid, mid + half * 0.6)]
    for i in range(count):
        a, b, x = ys[i], ys[i + 1], x0 + step * (i + 0.5)
        high, low = min(a, b) - rng.uniform(4, half * 0.14), max(a, b) + rng.uniform(4, half * 0.14)
        up = b < a
        color = GOLD if up else "#dfe5e8"
        fill = f'fill="{GOLD}"' if up else f'fill="{BG}" stroke="{color}" stroke-width="2"'
        out.append(
            f'<g class="k" style="animation-delay:{i * 0.045:.2f}s"><path d="M{x:.1f} {high:.1f}V{low:.1f}" stroke="{color}" stroke-width="2"/>'
            f'<rect x="{x - body / 2:.1f}" y="{min(a, b):.1f}" width="{body:.1f}" height="{max(abs(a - b), 3):.1f}" rx="1.5" {fill}/></g>'
        )
    y, span = ys[-1], x2 - x1
    for spread in (0.95, 0.62, 0.3):
        pts = [(x1 + span * t / 30, half * spread * math.sqrt(t / 30)) for t in range(31)]
        out.append(
            f'<polygon points="{" ".join(f"{px:.0f},{y - d:.1f}" for px, d in pts)} {" ".join(f"{px:.0f},{y + d:.1f}" for px, d in reversed(pts))}" '
            f'fill="{GOLD}" fill-opacity=".075"/>'
        )
    ends = []
    for i in range(600):
        value, pts = 0.0, []
        for t in range(1, 25):
            value += rng.gauss(0, half * 0.098)
            pts.append(f"{x1 + span * t / 24:.0f} {y + value:.1f}")
        ends.append(value)
        if i < paths:
            out.append(
                f'<path class="m" style="animation-delay:-{i * 9 / paths:.2f}s" d="M{x1:.0f} {y:.1f}L{"L".join(pts)}" fill="none" stroke="{PALE if i % 5 == 0 else GOLD}" '
                f'stroke-width="{2.2 if i % 5 == 0 else 1.4}" stroke-linejoin="round" pathLength="1"/>'
            )
    size = half / 11
    for b in range(-11, 11):
        share = sum(b * size <= e < (b + 1) * size for e in ends) / len(ends)
        if share:
            out.append(f'<rect x="{x2 - share * 620:.1f}" y="{y + b * size + 1:.1f}" width="{share * 620:.1f}" height="{size - 2:.1f}" fill="{GOLD}" fill-opacity=".55"/>')
    out.append(
        f'<path d="M{x1:.0f} {top}V{bottom}" stroke="{GOLD}" stroke-opacity=".55" stroke-width="2" stroke-dasharray="5 7"/>'
        f'<circle class="ping" cx="{x1:.0f}" cy="{y:.1f}" r="22" fill="none" stroke="{PALE}" stroke-width="2.5"/><circle cx="{x1:.0f}" cy="{y:.1f}" r="7" fill="#fff"/>'
    )
    return "".join(out)


CHART_CSS = """@keyframes grow{from{transform:scaleY(0);opacity:0}}
@keyframes mc{0%{stroke-dashoffset:1;opacity:0}4%{opacity:.75}42%{stroke-dashoffset:0;opacity:.75}75%{opacity:.3}100%{stroke-dashoffset:0;opacity:0}}
@keyframes ping{0%{transform:scale(.3);opacity:1}100%{transform:scale(1.7);opacity:0}}
.k{transform-box:fill-box;transform-origin:center;animation:grow .5s ease-out both}
.m{stroke-dasharray:1 1;opacity:.35;animation:mc 9s linear infinite}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 2s ease-out infinite}"""


def dust(w, h, count, seed):
    rng = random.Random(seed)
    return "".join(
        f'<circle class="d" cx="{rng.uniform(0, w):.0f}" cy="{rng.uniform(h * 0.1, h):.0f}" r="{rng.uniform(1, 2.6):.1f}" fill="{PALE}" '
        f'style="animation-duration:{rng.uniform(5, 11):.1f}s;animation-delay:-{rng.uniform(0, 11):.1f}s"/>'
        for _ in range(count)
    )


DUST_CSS = "@keyframes d{0%{transform:translateY(30px);opacity:0}30%{opacity:.7}100%{transform:translateY(-70px);opacity:0}}.d{opacity:.3;animation:d 8s linear infinite}"

# ---------------------------------------------------------------- slices
# Each function takes phone=True or False and returns width, height, body, css.


def hero(phone):
    if phone:
        w, h = 640, 896
        body = (
            dust(w, h, 14, 5) + mark(320, 205, 1.15) + wordmark(140, 372, 0.265)
            + text("Price doesn’t lie.", 320, 516, 56, "sora", anchor="middle") + text("Learn to read it.", 320, 584, 56, "sora", "url(#g)", "middle")
            + chart(24, 380, 640, 640, 872, 16, 3, 18) + label("THEN", 28, 876, 17, fill=GREY) + label("NOW", 392, 660, 17)
        )
    else:
        w, h = 1280, 704
        body = (
            dust(w, h, 26, 5) + mark(1038, 205, 1.28) + wordmark(56, 56, 0.3)
            + label("FUTURES TRADING EDUCATION", 56, 190, 19) + text("Price doesn’t lie.", 53, 272, 78, "sora") + text("Learn to read it.", 53, 362, 78, "sora", "url(#g)")
            + chart(36, 800, 1280, 408, 684, 32, 3) + label("THEN", 40, 684, 17, fill=GREY) + label("NOW", 814, 430, 17)
        )
    return w, h, body, CHART_CSS + DUST_CSS


def ticker(phone):
    w, h, size = (640, 64, 22) if phone else (1280, 64, 23)
    words = ("NO SIGNALS", "NO HYPE", "20+ YEARS OF FUTURES DATA", "FOUNDED BY VETERANS", "WARGAMING LIVE 08:30 ET", "LEARN TO DECIDE FOR YOURSELF")
    x, once = 0, ""
    for word in words:
        once += text(word, x + 34, 40, size, "sora", BG, track=1.2) + f'<path d="M{x + 8} 32l7-7 7 7-7 7Z" fill="{BG}"/>'
        x += width(word, size, "sora", 1.2) + 62
    copies = "".join(f'<use href="#t" x="{x * i:.1f}"/>' for i in range(math.ceil(w / x) + 1))
    css = f"@keyframes slide{{to{{transform:translateX(-{x:.1f}px)}}}}.slide{{animation:slide {x / 62:.0f}s linear infinite}}"
    return w, h, f'<defs><g id="t">{once}</g></defs><rect x="-2" width="{w + 4}" height="{h}" fill="{GOLD}"/><g class="slide">{copies}</g>', css


ICONS = {
    "website": '<path d="M12 1.5a10.500 10.500 0 1 0 0 21a10.500 10.500 0 1 0 0-21M1.500 12H22.500M12 1.500c-7 6-7 15 0 21c7-6 7-15 0-21" fill="none" stroke="#f7d000" stroke-width="1.8"/>',
    "articles": '<path d="M4 2H20V22H4ZM8 7H16M8 12H16M8 17H13" fill="none" stroke="#f7d000" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>',
    "bootcamp": '<path d="M1.500 22V16H7V11.500H12.500V7H18V2.500H22.500V22Z" fill="none" stroke="#f7d000" stroke-width="1.8" stroke-linejoin="round"/>',
    "tools": '<path d="M4 2H20V22H4ZM8 6H16V9.500H8Z" fill="none" stroke="#f7d000" stroke-width="1.8" stroke-linejoin="round"/><path d="M8 13.500h.1M12 13.500h.1M16 13.500h.1M8 17.800h.1M12 17.800h.1M16 17.800h.1" stroke="#f7d000" stroke-width="2.400" stroke-linecap="round"/>',
}
BRANDS = ("youtube", "discord", "x", "instagram")


def icon(name):
    if name not in ICONS:
        cached = Path(tempfile.gettempdir()) / f"tdp-icon-{name}.svg"
        if not cached.exists():
            cached.write_bytes(urllib.request.urlopen(f"https://cdn.jsdelivr.net/npm/simple-icons@13/icons/{name}.svg", timeout=30).read())
        ICONS[name] = f'<path d="{re.search(r"<path d=.([^>]+?).[/>]", cached.read_text(encoding="utf8"))[1].rstrip(chr(34))}" fill="{GOLD}"/>'
    return ICONS[name]


def nav(name, title, index):
    def draw(phone):
        w, h = (80, 96) if phone else (160, 128)
        size = 34 if phone else 38
        y = (h - size) / 2 if phone else 28
        body = (
            f'<rect class="lit" style="animation-delay:{index * 0.35 - 5.6:.2f}s" x="0" y="0" width="{w}" height="{h}" fill="{GOLD}" fill-opacity=".16"/>'
            f'<path d="M0 0.500H{w}M0 {h - 0.5}H{w}{f"M0.500 0V{h}" if index else ""}" stroke="{GOLD}" stroke-opacity=".22"/>'
            f'<g transform="translate({(w - size) / 2} {y}) scale({size / 24:.4f})">{icon(name)}</g>'
        )
        if not phone:
            body += text(title, w / 2, 98, 18, "semi", WHITE, "middle")
        return w, h, body, "@keyframes lit{0%,16%,100%{opacity:0}5%{opacity:1}}.lit{opacity:0;animation:lit 5.6s linear infinite}"

    return draw


PHASES = (
    "Live Price Reading", "The Daily Canvas", "The Daily Profiler System", "Higher Time Frame Context",
    "Risk Engineering", "The Math of Edge", "Stress Testing & Application", "Live Application & Trade Structures",
)


def bootcamp(phone):
    css = """@keyframes climb{0%,30%,100%{opacity:.28}8%{opacity:1}}.c{opacity:.6;animation:climb 7.2s linear infinite}
.trace{stroke-dasharray:90 910;stroke-dashoffset:1000;animation:run 7.2s linear infinite}"""
    out = []
    if phone:
        w, h = 640, 896
        out += [label("THE BOOTCAMP", 40, 84, 21), text("Eight phases.", 38, 150, 50, "sora"), text("One daily process.", 38, 210, 50, "sora", "url(#g)")]
        for i, name in enumerate(PHASES):
            y, bar = 252 + i * 64, 404 + i * 28
            out.append(
                f'<g class="c" style="animation-delay:{i * 0.9 - 7.2:.1f}s"><rect x="0" y="{y}" width="{bar}" height="56" fill="{GOLD}" fill-opacity=".2"/></g>'
                f'<path d="M{bar} {y}v56" stroke="{GOLD}" stroke-width="4"/>' + text(f"{i + 1}", 40, y + 38, 28, "sora", GOLD) + text(name, 78, y + 37, 23, "semi")
            )
        out.append(button("SEE THE CURRICULUM", 40, 800, 22))
        return w, h, "".join(out), css
    w, h, step, left = 1280, 640, 149, 44
    trace = f"M{left} 478"
    for i, name in enumerate(PHASES):
        x, y = left + i * step, 478 - i * 44
        trace += f"V{y}H{x + step}"
        out.append(
            f'<g class="c" style="animation-delay:{i * 0.9 - 7.2:.1f}s"><rect x="{x + 2}" y="{y}" width="{step - 4}" height="{h - y}" fill="url(#v)"/></g>'
            + text(f"{i + 1}", x + 16, y + 56, 46, "sora", GOLD) + lines(wrap(name, 18, step - 26, "semi"), x + 16, y + 90, 18, 23, face="semi")
        )
    out.append(
        f'<path d="{trace}" fill="none" stroke="{GOLD}" stroke-width="3"/><path class="trace" d="{trace}" fill="none" stroke="#fff" stroke-width="5" pathLength="1000" stroke-linecap="round"/>'
        + label("THE BOOTCAMP", 56, 88, 20) + text("Eight phases.", 53, 156, 58, "sora") + text("One repeatable daily process.", 54, 214, 38, "sora", "url(#g)")
        + button("SEE THE CURRICULUM", 56, 254, 19)
    )
    return w, h, "".join(out), css


def wargaming(phone):
    w, h, cx, cy, r = (320, 448, 170, 156, 120) if phone else (640, 512, 440, 226, 178)
    period, rng, out = 5, random.Random(12), []
    for k in (1, 0.68, 0.36):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r * k:.0f}" fill="none" stroke="{GOLD}" stroke-opacity=".34" stroke-width="1.500"/>')
    out.append(f'<path d="M{cx - r} {cy}H{cx + r}M{cx} {cy - r}V{cy + r}" stroke="{GOLD}" stroke-opacity=".22"/>')
    for i in range(72):
        a = math.radians(i * 5)
        a0, a1 = r * (0.95 if i % 6 else 0.9), r
        out.append(f'<path d="M{cx + a0 * math.cos(a):.1f} {cy + a0 * math.sin(a):.1f}L{cx + a1 * math.cos(a):.1f} {cy + a1 * math.sin(a):.1f}" stroke="{GOLD}" stroke-opacity=".5"/>')
    wedge = ""
    for i in range(26):
        a, b = math.radians(-i * 3), math.radians(-(i + 1) * 3 - 0.3)
        wedge += f'<path d="M{cx} {cy}L{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}A{r} {r} 0 0 0 {cx + r * math.cos(b):.1f} {cy + r * math.sin(b):.1f}Z" fill="{GOLD}" fill-opacity="{0.42 * (1 - i / 26) ** 1.6:.3f}"/>'
    out.append(f'<g class="spin">{wedge}<path d="M{cx} {cy}H{cx + r}" stroke="{PALE}" stroke-width="3"/></g>')
    for i in range(7):
        a, d = i * 51 + rng.uniform(-14, 14), r * rng.uniform(0.3, 0.84)
        x, y, tall = cx + d * math.cos(math.radians(a)), cy + d * math.sin(math.radians(a)), r * rng.uniform(0.09, 0.15)
        out.append(
            f'<g class="b" style="animation-delay:{a % 360 / 360 * period - period:.2f}s"><path d="M{x:.0f} {y - tall * 1.7:.0f}V{y + tall * 1.7:.0f}" stroke="{PALE}" stroke-width="2"/>'
            f'<rect x="{x - r * 0.035:.1f}" y="{y - tall:.1f}" width="{r * 0.07:.1f}" height="{tall * 2:.1f}" rx="1.500" fill="{PALE if i % 2 else GOLD}"/></g>'
        )
    if phone:
        out.append(text("Wargaming", 38, 340, 36, "sora") + text("Mon to Fri", 40, 376, 23, "semi", GOLD) + text("08:30 ET, free", 40, 408, 23, "semi", GOLD))
    else:
        out.append(
            label("LIVE AND FREE", 56, 76, 19) + text("08:30", 54, 214, 62, "sora", "url(#g)") + text("ET, Mon to Fri", 56, 250, 23, "semi", GOLD)
            + text("Wargaming", 54, 446, 44, "sora") + text("Plan the session with us on YouTube.", 56, 482, 21, "inter", GREY)
        )
    css = f"@keyframes spin{{to{{transform:rotate(360deg)}}}}.spin{{transform-origin:{cx}px {cy}px;animation:spin {period}s linear infinite}}@keyframes b{{0%{{opacity:1}}70%,100%{{opacity:.14}}}}.b{{opacity:.6;animation:b {period}s linear infinite}}"
    return w, h, "".join(out), css


def tools(phone):
    w, h, cx, top, gap, rows = (320, 448, 160, 40, 27, 7) if phone else (640, 512, 462, 44, 38, 7)
    base, out, css, rng = top + gap * rows + (62 if phone else 88), [], "", random.Random(8)
    for row in range(rows):
        for k in range(row + 1):
            out.append(f'<circle cx="{cx + (k - row / 2) * gap:.1f}" cy="{top + 18 + row * gap}" r="{gap * 0.1:.1f}" fill="{GOLD}" fill-opacity=".62"/>')
    tallest = 56 if phone else 84
    for k in range(rows + 1):
        height = max(math.comb(rows, k) / 35 * tallest, 5)
        out.append(f'<rect x="{cx + (k - rows / 2) * gap - gap * 0.4:.1f}" y="{base - height:.1f}" width="{gap * 0.8:.1f}" height="{height:.1f}" rx="2" fill="{GOLD}" fill-opacity="{0.35 + 0.65 * height / tallest:.2f}"/>')
    for ball in range(11):
        x, frames = 0.0, f"0%{{transform:translate(0,-{gap * 0.7:.0f}px);opacity:0}}5%{{opacity:1}}"
        for row in range(rows):
            y = row * gap + 18 - gap * 0.3
            frames += f"{8 + row * 11}%{{transform:translate({x:.1f}px,{y:.1f}px)}}"
            x += rng.choice((-0.5, 0.5)) * gap
        frames += f"{8 + rows * 11}%{{transform:translate({x:.1f}px,{rows * gap + 4:.1f}px);opacity:1}}93%,100%{{transform:translate({x:.1f}px,{base - top - 8:.1f}px);opacity:0}}"
        css += f"@keyframes f{ball}{{{frames}}}"
        out.append(f'<circle cx="{cx}" cy="{top}" r="{gap * 0.17:.1f}" fill="#fff" opacity="0" style="animation:f{ball} 5.5s linear -{ball * 0.5:.1f}s infinite"/>')
    if phone:
        out.append(text("Free tools", 20, 340, 36, "sora") + text("Plan your risk.", 20, 376, 23, "semi", GOLD) + text("No card needed.", 20, 408, 23, "semi", GOLD))
    else:
        out.append(
            label("NO CARD NEEDED", 56, 76, 19) + text("$0", 53, 214, 62, "sora", "url(#g)") + text("with a free account", 56, 250, 23, "semi", GOLD) + text("Free tools", 54, 446, 44, "sora")
            + text("Calculators and simulators for planning risk.", 56, 482, 21, "inter", GREY)
        )
    return w, h, "".join(out), css


def glyph(kind):
    """Small animated pictures, 104 by 72."""
    if kind == "cloud":
        band = lambda s: "0,40 " + " ".join(f"{x},{40 - 10 * math.sin(x / 24) - s * math.sqrt(x / 104):.0f}" for x in range(8, 105, 8)) + " " + " ".join(f"{x},{40 - 10 * math.sin(x / 24) + s * math.sqrt(x / 104):.0f}" for x in range(104, 7, -8))
        return f'<polygon class="pulse" points="{band(30)}" fill="{GOLD}" fill-opacity=".25"/><polygon points="{band(14)}" fill="{GOLD}" fill-opacity=".45"/><path d="M0 40{"".join(f"L{x} {40 - 10 * math.sin(x / 24):.0f}" for x in range(8, 105, 8))}" stroke="{PALE}" stroke-width="2.500" fill="none"/>'
    if kind == "candle":
        solid = "".join(f'<path d="M{x} {a}V{b}" stroke="{GOLD}" stroke-width="2"/><rect x="{x - 7}" y="{c}" width="14" height="{d}" rx="2" fill="{GOLD}"/>' for x, a, b, c, d in ((9, 30, 70, 38, 24), (35, 18, 60, 25, 27)))
        ghost = "".join(f'<g class="g" style="animation-delay:-{i * 1.2}s"><path d="M{x} {y - 9}V{y + 33}" stroke="{PALE}" stroke-width="2"/><rect x="{x - 7}" y="{y}" width="14" height="24" rx="2" fill="none" stroke="{PALE}" stroke-width="2" stroke-dasharray="4 3"/></g>' for i, (x, y) in enumerate(((64, 11), (82, 25), (100, 37))))
        return solid + ghost
    if kind == "bars":
        return f'<path d="M52 0V72" stroke="{WHITE}" stroke-opacity=".5"/>' + "".join(
            f'<rect x="{52 - a}" y="{i * 15}" width="{a}" height="10" rx="2" fill="#dfe5e8" fill-opacity=".7"/><rect class="g" style="animation-delay:-{i * 0.7}s" x="53" y="{i * 15}" width="{b}" height="10" rx="2" fill="{GOLD}"/>'
            for i, (a, b) in enumerate(((14, 30), (26, 46), (9, 50), (32, 24), (18, 38)))
        )
    if kind == "check":
        return "".join(
            f'<rect x="0" y="{i * 26}" width="19" height="19" rx="4" fill="none" stroke="{GOLD}" stroke-width="2"/><path d="M31 {i * 26 + 10}H{(100, 82, 94)[i]}" stroke="#dfe5e8" stroke-opacity=".6" stroke-width="5" stroke-linecap="round"/>'
            f'<path class="g" style="animation-delay:-{3.6 - i * 0.9}s" d="M4 {i * 26 + 10}l5 5 9-11" fill="none" stroke="{PALE}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
            for i in range(3)
        )
    if kind == "replay":
        return f'<path d="M0 60L14 48 26 54 40 34 52 42 66 22 78 30 104 6" fill="none" stroke="{GOLD}" stroke-width="3" stroke-linejoin="round"/><g class="play"><path d="M0 0V72" stroke="#fff" stroke-width="2"/><path d="M-6 0H6L0 8Z" fill="#fff"/></g>'
    return "".join(f'<path d="M0 {y}H104" stroke="{GOLD}" stroke-width="2" stroke-dasharray="{d}" stroke-opacity=".75"/>' for y, d in ((8, "none"), (38, "6 6"), (66, "none"))) + f'<path class="g" d="M0 52L18 30 34 44 54 14 72 34 104 20" fill="none" stroke="#fff" stroke-width="2.500" stroke-linejoin="round"/>'


APPS = (
    ("cloud", "Daily Profiler", "Twenty years of sessions on one statistical map."),
    ("candle", "Candle Science", "Where has a candle like this one closed?"),
    ("bars", "MAE/MFE Lab", "How far moves run against you, and for you."),
    ("check", "Trading journal", "Checks every trade against your own plan."),
    ("replay", "Backtesting engine", "Replay market days before you risk money."),
    ("levels", "Our indicators", "Built by our team for TradingView charts."),
)


def software(phone):
    css = "@keyframes g{0%,100%{opacity:.25}50%{opacity:1}}.g{animation:g 3.6s ease-in-out infinite}@keyframes play{from{transform:translateX(0)}to{transform:translateX(104px)}}.play{animation:play 4s linear infinite}"
    if phone:
        w, h = 640, 1024
        out = [label("INCLUDED WITH THE BOOTCAMP", 40, 76, 20), text("Software we", 38, 140, 50, "sora"), text("write ourselves.", 38, 200, 50, "sora", "url(#g)")]
        place, tile_w, tile_h = lambda i: (28, 236 + i * 126), 584, 114
    else:
        w, h = 1280, 576
        out = [label("INCLUDED WITH THE BOOTCAMP", 56, 72, 19), text("Software we write ourselves.", 53, 134, 50, "sora")]
        place, tile_w, tile_h = lambda i: (56 + i % 3 * 396, 172 + i // 3 * 192), 376, 172
    for i, (kind, name, line) in enumerate(APPS):
        x, y = place(i)
        out.append(f'<rect x="{x}" y="{y}" width="{tile_w}" height="{tile_h}" rx="14" fill="{PANEL}" stroke="{GOLD}" stroke-opacity=".28" stroke-width="1.500"/>')
        if phone:
            out.append(f'<g transform="translate({x + 24} {y + 21})">{glyph(kind)}</g>' + text(name, x + 156, y + 42, 26, "semi") + lines(wrap(line, 20, 400), x + 156, y + 70, 20, 25, fill=GREY))
        else:
            out.append(f'<g transform="translate({x + 24} {y + 24})">{glyph(kind)}</g>' + lines(name.split(" ", 1), x + 152, y + 52, 26, 32, face="semi") + lines(wrap(line, 18.5, 330), x + 24, y + 126, 18.5, 24, fill=GREY))
    return w, h, "".join(out), css


def code(phone):
    w, h = (640, 512) if phone else (1280, 384)
    x, y, tw, th, size = (28, 232, 584, 160, 22) if phone else (600, 56, 624, 272, 19)
    parts = ("$ git clone https://github.com/", "  thedailyprofiler/mae-mfe-class") if phone else ("$ git clone \\", "  https://github.com/thedailyprofiler/mae-mfe-class")
    char, steps = width("M", size, "mono"), max(map(len, parts))
    out = [
        f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="14" fill="{PANEL}" stroke="{GOLD}" stroke-opacity=".4" stroke-width="1.500"/><path d="M{x} {y + 40}H{x + tw}" stroke="{GOLD}" stroke-opacity=".22"/>'
        + "".join(f'<circle cx="{x + 24 + i * 22}" cy="{y + 20}" r="6" fill="{c}"/>' for i, c in enumerate((GOLD, "#8c7a1c", "#4a4220")))
    ]
    css = ""
    for i, part in enumerate(parts):
        ty, n = y + 82 + i * 34, len(part)
        a, b = (3, 14) if i == 0 else (14, 44)
        out.append(
            text(part, x + 24, ty, size, "mono", GOLD if i == 0 else WHITE)
            + f'<clipPath id="k{i}"><rect x="{x + 22}" y="{ty - size}" width="{n * char + char + 6:.0f}" height="{size * 1.5:.0f}"/></clipPath><g clip-path="url(#k{i})"><g class="t{i}"><rect x="{x + 23}" y="{ty - size}" width="{n * char + 4:.0f}" height="{size * 1.4:.0f}" fill="{PANEL}"/><rect class="u{i}" x="{x + 24}" y="{ty - size * 0.85:.0f}" width="{char:.0f}" height="{size * 1.1:.0f}" fill="{PALE}"/></g></g>'
        )
        css += f"@keyframes t{i}{{0%,{a}%{{transform:translateX(0);opacity:1;animation-timing-function:steps({n})}}{b}%{{transform:translateX({n * char:.1f}px);opacity:1}}{b + 0.1}%,100%{{transform:translateX({n * char:.1f}px);opacity:0}}}}.t{i}{{opacity:0;animation:t{i} 11s infinite}}@keyframes u{i}{{0%,{a if i else 0}%{{opacity:0}}{a if i else 0}.01%,100%{{opacity:1}}}}.u{i}{{animation:u{i} 11s step-end infinite}}"
    if phone:
        out.append(label("CODE YOU CAN USE", 40, 76, 20) + text("Build one yourself.", 38, 138, 46, "sora") + lines(("A class with full code. Make your own", "MAE/MFE dashboard with Claude Code."), 40, 178, 22, 29, fill=GREY) + button("GET THE CODE", 40, 420, 22))
    else:
        for k, (a, b) in enumerate(((60, 210), (96, 300), (40, 250), (120, 170))):
            by = y + 156 + k * 26
            out.append(f'<rect x="{x + 172 - a}" y="{by}" width="{a}" height="16" rx="3" fill="#dfe5e8" fill-opacity=".55"/><rect class="pulse" style="animation-delay:-{k * 0.8}s" x="{x + 176}" y="{by}" width="{b}" height="16" rx="3" fill="{GOLD}"/>')
        out.append(label("CODE YOU CAN USE", 56, 98, 19) + text("Build one yourself.", 53, 162, 48, "sora") + lines(("A class with full code. Make your own MAE/MFE", "dashboard with Claude Code and your own data."), 56, 206, 21, 30, fill=GREY) + button("GET THE CODE", 56, 266, 19))
    return w, h, "".join(out), css


def closing(phone):
    if phone:
        w, h = 640, 448
        body = dust(w, h, 14, 9) + mark(320, 128, 0.62) + text("No signals. No hype.", 320, 282, 50, "sora", anchor="middle") + text("You learn to decide", 320, 340, 34, "semi", GOLD, "middle") + text("for yourself.", 320, 384, 34, "semi", GOLD, "middle")
    else:
        w, h = 1280, 384
        body = dust(w, h, 26, 9) + mark(640, 112, 0.6) + text("No signals. No hype.", 640, 268, 70, "sora", anchor="middle") + text("You learn to decide for yourself.", 640, 324, 34, "semi", GOLD, "middle")
    return w, h, body, DUST_CSS


def door(title, side):
    def draw(phone):
        w, h, size = (320, 112, 25) if phone else (640, 128, 28)
        tw = width(title, size, "semi")
        x = (w - tw - size * 1.3) / 2
        ax, ay = x + tw + size * 0.75, h / 2
        body = (
            f'<path d="M0 .75H{w}{"" if side == "left" else f"M.75 0V{h}"}" stroke="{GOLD}" stroke-opacity=".35" stroke-width="1.500"/>' + text(title, x, ay + size * 0.36, size, "semi")
            + f'<path class="pulse" d="M{ax:.1f} {ay - size * 0.32:.1f}l{size * 0.34:.1f} {size * 0.32:.1f}l-{size * 0.34:.1f} {size * 0.32:.1f}" fill="none" stroke="{GOLD}" stroke-width="3.500" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        return w, h, body, ""

    return draw


def members(phone):
    if phone:
        w, h = 640, 640
        body = dust(w, h, 12, 5) + mark(320, 140, 0.8) + wordmark(140, 262, 0.265) + text("Member guide", 320, 400, 56, "sora", anchor="middle") + chart(24, 380, 640, 428, 624, 16, 3, 14)
    else:
        w, h = 1280, 448
        body = (
            dust(w, h, 20, 5) + mark(1060, 132, 0.8) + wordmark(56, 48, 0.3) + text("Member guide", 53, 200, 66, "sora")
            + text("What we build, where it lives, and who to ask.", 56, 240, 23, "inter", GREY) + chart(36, 800, 1280, 262, 436, 32, 3, 20)
        )
    return w, h, body, CHART_CSS + DUST_CSS


# ---------------------------------------------------------------- page

LINKS = (
    ("website", "Website", SITE), ("bootcamp", "Bootcamp", f"{SITE}/bootcamp"), ("tools", "Free tools", f"{SITE}/resources/"), ("articles", "Articles", f"{SITE}/blog"),
    ("youtube", "YouTube", "https://www.youtube.com/@DailyProfiler"), ("discord", "Discord", "https://discord.gg/packtradegroup"),
    ("x", "X", "https://x.com/dailyprofilerco"), ("instagram", "Instagram", "https://www.instagram.com/the_daily_profiler"),
)
# Rows of (file name, draw function, link, text for screen readers).
ROWS = [
    [("hero", hero, SITE, "The Daily Profiler. Futures trading education. Price doesn't lie. Learn to read it.")],
    [("ticker", ticker, SITE, "No signals. No hype. 20+ years of futures data. Founded by veterans. Wargaming live at 08:30 ET.")],
    [(f"nav-{n}", nav(n, t, i), u, t) for i, (n, t, u) in enumerate(LINKS)],
    [("bootcamp", bootcamp, f"{SITE}/bootcamp", "The Bootcamp. Eight phases, one repeatable daily process: " + ", ".join(PHASES) + ". See the curriculum.")],
    [
        ("wargaming", wargaming, "https://www.youtube.com/@ACTrades/streams", "Wargaming. Live and free on YouTube at 08:30 ET, Monday to Friday."),
        ("tools", tools, f"{SITE}/resources/", "Free tools. Calculators and simulators for planning risk. You need a free account, and no card."),
    ],
    [("software", software, f"{SITE}/bootcamp", "Software we write ourselves, included with the Bootcamp: " + " ".join(f"{n}. {d}" for _, n, d in APPS))],
    [("code", code, "https://github.com/thedailyprofiler/mae-mfe-class", "Build one yourself. mae-mfe-class is a class with full code. Make your own MAE/MFE dashboard with Claude Code and your own data.")],
    [("closing", closing, SITE, "No signals. No hype. You learn to decide for yourself.")],
    [("contact", door("Talk to us", "left"), f"{SITE}/contact", "Talk to us"), ("sign-in", door("Member sign in", "right"), "https://auth.thedailyprofiler.com/hub", "Member sign in")],
]
# Light behind the artwork, in page coordinates: x, y, radius, strength.
GLOWS = {
    False: ((1040, 200, 560, 0.30), (60, 640, 480, 0.12), (1240, 1180, 640, 0.17), (420, 1770, 420, 0.16), (1064, 1790, 420, 0.13), (160, 2330, 560, 0.12), (900, 2750, 520, 0.12), (640, 2990, 520, 0.24)),
    True: ((320, 210, 460, 0.32), (560, 800, 380, 0.16), (640, 1500, 480, 0.15), (160, 2110, 280, 0.16), (480, 2110, 280, 0.13), (60, 2700, 480, 0.12), (520, 3560, 440, 0.13), (320, 4000, 420, 0.24)),
}


def frame(w, h, corners):
    """Shape of a slice with some of its corners rounded."""
    r = 26
    tl, tr, br, bl = ("tl" in corners) * r, ("tr" in corners) * r, ("br" in corners) * r, ("bl" in corners) * r
    return f"M{tl} 0H{w - tr}{f'A{r} {r} 0 0 1 {w} {r}' if tr else ''}V{h - br}{f'A{r} {r} 0 0 1 {w - r} {h}' if br else ''}H{bl}{f'A{r} {r} 0 0 1 0 {h - r}' if bl else ''}V{tl}{f'A{r} {r} 0 0 1 {r} 0' if tl else ''}Z"


def write(name, phone, drawn, x0, y0, page, corners, glows):
    w, h, body, css = drawn
    left, right = x0 == 0, x0 + w == page
    grid = "".join(f"M{x - x0} 0V{h}" for x in range(32, page, 64) if 0 <= x - x0 <= w) + "".join(f"M0 {y - y0}H{w}" for y in range(32, y0 + h, 64) if y >= y0)
    light = "".join(f'<circle cx="{x - x0}" cy="{y - y0}" r="{r}" fill="url(#r)" opacity="{o}"/>' for x, y, r, o in glows if -r < x - x0 < w + r and -r < y - y0 < h + r)
    clip, attr = "", ""
    if corners:
        shape = frame(w, h, corners)
        clip, attr = f'<clipPath id="p"><path d="{shape}"/></clipPath>', ' clip-path="url(#p)"'
        edge = f'<path d="{shape}" fill="none" stroke="{GOLD}" stroke-opacity=".45" stroke-width="3"/>'
        if len(corners) == 4:
            edge = edge.replace('stroke-width="3"', 'stroke-width="2"')
        elif "t" in corners[0]:  # open at the bottom, where the next slice continues
            edge = f'<path d="M1.500 {h}V26A24.500 24.500 0 0 1 26 1.500H{w - 26}A24.500 24.500 0 0 1 {w - 1.5} 26V{h}" fill="none" stroke="{GOLD}" stroke-opacity=".45" stroke-width="1.500"/>'
        else:
            edge = (
                f'<path d="M1 0V{h - 26}A25 25 0 0 0 26 {h - 1}H{w}" ' if left else f'<path d="M0 {h - 1}H{w - 26}A25 25 0 0 0 {w - 1} {h - 26}V0" '
            ) + f'fill="none" stroke="{GOLD}" stroke-opacity=".45" stroke-width="1.500"/>'
    else:
        edge = f'<path d="{"M1 0V%s" % h if left else ""}{"M%s 0V%s" % (w - 1, h) if right else ""}" stroke="{GOLD}" stroke-opacity=".45" stroke-width="1.500"/>'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" preserveAspectRatio="none"{"" if corners else f' style="background:{BG}"'}><style>{CSS}{css}</style><defs>{DEFS}{clip}</defs>'
        f'<g{attr}><rect x="-2" y="-2" width="{w + 4}" height="{h + 4}" fill="{BG}"/>{light}<path d="{grid}" stroke="#fff" stroke-opacity=".035"/>{body}{edge}</g></svg>'
    )
    svg = re.sub(r"(\.\d*?[1-9])0+(?=[^\d])|\.0+(?=[^\d])", lambda m: m[1] or "", svg)
    (OUT / f"{name}{'-phone' if phone else ''}.svg").write_text(svg, encoding="utf8", newline="\n")
    return len(svg)


def main():
    total = {}
    for phone in (False, True):
        page, y0 = (640 if phone else 1280), 0
        for r, row in enumerate(ROWS):
            x0 = 0
            for c, (name, draw, _, _) in enumerate(row):
                corners = ("tl", "tr") if r == 0 else (("bl",) if c == 0 else ("br",)) if r == len(ROWS) - 1 else ()
                drawn = draw(phone)
                total[name, phone] = write(name, phone, drawn, x0, y0, page, corners, GLOWS[phone])
                x0 += drawn[0]
            assert x0 == page, (name, x0)
            y0 += drawn[1]
        print("phone" if phone else "wide", "page height", y0)
        drawn = members(phone)
        write("members", phone, drawn, 0, 0, page, ("tl", "tr", "bl", "br"), [g for g in GLOWS[phone]][:2])
    html = ""
    for row in ROWS:
        for name, _, url, alt in row:
            html += (
                f'<a href="{url}"><picture><source media="(max-width: 1000px)" srcset="{RAW}{name}-phone.svg">'
                f'<img src="{RAW}{name}.svg" width="{100 / len(row):g}%" align="top" alt="{alt}"></picture></a>'
            )
    (OUT / "README.md").write_text(
        f"<!-- Made by tools/make_poster.py. Edit that file, not this one. -->\n<p align=\"center\">{html}</p>\n\n"
        "<sub>Everything here is for informational and educational purposes only. Nothing here is investment, tax, legal, or financial advice. "
        "Futures trading involves a substantial risk of loss and is not suitable for all investors. Past performance, whether real or simulated, is not indicative of future results. "
        f"The charts on this page are decoration, not market data. Read the full <a href=\"{SITE}/risk-disclaimer\">risk disclaimer</a>.</sub>\n",
        encoding="utf8", newline="\n",
    )
    print("total KB: wide", sum(v for k, v in total.items() if not k[1]) // 1024, "phone", sum(v for k, v in total.items() if k[1]) // 1024)


main()
