# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools", "uharfbuzz"]
# ///
"""Draw the artwork of the members-only page into profile/members/.

Run from the repository root:

    uv run tools/make_member_art.py

The members-only README is in the private repository, but its pictures are here,
because pictures in a private repository do not load for every member. Anyone can
open these files. Keep repository names, people, and addresses out of the art,
and put them in the private README as text.
"""
import math
import random
import re
import tempfile
import urllib.request
from pathlib import Path

from make_poster import BG, CSS, DUST_CSS, GOLD, GREY, ICONS, PALE, PANEL, WHITE, build, door, dust, glyph, icon, label, lines, mark, text, width, wordmark, wrap, write

SILVER = "#dfe5e8"


def octicon(name):
    """GitHub's own icons, so the buttons look like the pages they open."""
    if name not in ICONS:
        cached = Path(tempfile.gettempdir()) / f"tdp-octicon-{name}.svg"
        if not cached.exists():
            cached.write_bytes(urllib.request.urlopen(f"https://cdn.jsdelivr.net/npm/@primer/octicons@19/build/svg/{name}-24.svg", timeout=30).read())
        ICONS[name] = "".join(f'<path d="{d}" fill="{GOLD}"/>' for d in re.findall(r'<path d="([^"]+)"', cached.read_text(encoding="utf8")))
    return icon(name)


# ---------------------------------------------------------------- top

# Orbits around the logo: radius, number of dots, seconds for one turn, color.
ORBITS = ((150, 4, 26, PALE), (205, 6, -38, SILVER), (262, 7, 52, GOLD), (318, 10, -68, "#e8a900"), (372, 14, 84, GOLD))
FLAT, TILT = 0.4, -16


def orbits(cx, cy, scale, seed):
    """Tilted orbits. The logo sits between the far half and the near half."""
    rng, rings, dots = random.Random(seed), "", ""
    for r, count, seconds, color in ORBITS:
        way = "reverse" if seconds < 0 else "normal"
        rings += f'<circle r="{r}" fill="none" stroke="{color}" stroke-opacity=".3" stroke-width="1.5"/>'
        start = rng.uniform(0, 360)
        for i in range(count):
            angle, size = start + i * 360 / count + rng.uniform(-9, 9), rng.uniform(4.5, 8.5)
            spin = f'style="animation-duration:{abs(seconds)}s;animation-direction:{way}"'
            # Each dot turns with its orbit and turns back by the same angle, so it stays round.
            dots += (
                f'<g transform="rotate({angle:.1f})"><g class="o" {spin}><g transform="translate({r} 0)"><g class="n" {spin}><g transform="rotate({-angle:.1f}) scale(1 {1 / FLAT})">'
                f'<circle r="{size * 2.3:.1f}" fill="{color}" fill-opacity=".16"/><circle r="{size:.1f}" fill="{color}"/></g></g></g></g></g>'
            )
    place = f'translate({cx} {cy}) rotate({TILT}) scale({scale} {scale * FLAT})'
    return (
        f'<defs><clipPath id="near"><rect x="-500" y="0" width="1000" height="1300"/></clipPath></defs><g transform="{place}">{rings}{dots}</g>'
        + mark(cx, cy, 0.82 * scale)
        + f'<g transform="{place}"><g clip-path="url(#near)">{rings}{dots}</g></g>'
    )


ORBIT_CSS = "@keyframes o{to{transform:rotate(360deg)}}@keyframes n{to{transform:rotate(-360deg)}}.o{animation:o 30s linear infinite}.n{animation:n 30s linear infinite}"


def top(phone):
    if phone:
        w, h = 640, 768
        body = dust(w, h, 12, 21) + orbits(320, 232, 0.76, 4) + wordmark(140, 452, 0.265)
        body += text("What we build.", 320, 584, 50, "sora", anchor="middle") + text("Where it lives.", 320, 646, 50, "sora", anchor="middle") + text("Who to ask.", 320, 708, 50, "sora", "url(#g)", "middle")
    else:
        w, h = 1280, 512
        body = dust(w, h, 24, 21) + orbits(890, 256, 0.96, 4) + wordmark(56, 56, 0.3) + label("MEMBER GUIDE", 56, 214, 19)
        body += text("What we build.", 53, 290, 60, "sora") + text("Where it lives.", 53, 364, 60, "sora") + text("Who to ask.", 53, 438, 60, "sora", "url(#g)")
    return w, h, body, ORBIT_CSS + DUST_CSS


BUTTONS = (
    ("eye", "Reviews", "waiting for me"), ("git-pull-request", "My PRs", "still open"), ("issue-opened", "My issues", "assigned to me"), ("checklist", "Open PRs", "the whole team"),
    ("git-merge", "Just merged", "newest first"), ("repo", "Repositories", "all of them"), ("code", "Search code", "in every repository"), ("key", "Member hub", "all our products"),
)


def quick(index):
    name, title, line = BUTTONS[index]

    def draw(phone):
        w, h = (160, 128) if phone else (320, 96)
        body = (
            f'<rect class="lit" style="animation-delay:{index * 0.5 - 8:.2f}s" width="{w}" height="{h}" fill="{GOLD}" fill-opacity=".16"/>'
            f'<path d="M0 .5H{w}{f"M0 {h - 0.5}H{w}" if index > 3 else ""}{f"M.5 0V{h}" if index % 4 else ""}" stroke="{GOLD}" stroke-opacity=".22"/>'
        )
        if phone:
            body += f'<g transform="translate(61 24) scale(1.6)">{octicon(name)}</g>' + text(title, 80, 98, 21, "semi", anchor="middle")
        else:
            body += f'<g transform="translate({56 if index % 4 == 0 else 36} 29) scale(1.6)">{octicon(name)}</g>' + text(title, 114 if index % 4 == 0 else 94, 45, 22, "semi") + text(line, 114 if index % 4 == 0 else 94, 69, 17, "inter", GREY)
        return w, h, body, "@keyframes lit{0%,16%,100%{opacity:0}5%{opacity:1}}.lit{opacity:0;animation:lit 8s linear infinite}"

    return draw


# ---------------------------------------------------------------- start here


def picture(kind):
    """More small animated pictures, 104 by 72, next to the ones in make_poster.py."""
    if kind == "computer":
        bars = "".join(f'<rect x="{x}" y="{44 - t}" width="9" height="{t}" rx="1.5" fill="{GOLD}" class="g" style="animation-delay:-{i * 0.5}s"/>' for i, (x, t) in enumerate(((20, 12), (34, 22), (48, 17), (62, 28), (76, 20))))
        return f'<rect x="13" y="3" width="78" height="50" rx="5" fill="none" stroke="{SILVER}" stroke-width="2.5"/>{bars}<path d="M2 64H102" stroke="{SILVER}" stroke-width="5" stroke-linecap="round"/>'
    if kind == "answers":
        page = lambda x, d: f'<rect x="{x}" y="4" width="28" height="64" rx="4" fill="none" stroke="{GOLD}" stroke-opacity=".7" stroke-width="2"/><g class="g" style="animation-delay:-{d}s"><path d="M{x + 7} 40H{x + 21}M{x + 7} 49H{x + 21}M{x + 7} 58H{x + 16}" stroke="{SILVER}" stroke-width="3" stroke-linecap="round"/><circle cx="{x + 14}" cy="20" r="6.5" fill="{GOLD}"/></g>'
        return page(1, 0) + page(38, 1.2) + page(75, 2.4)
    if kind == "parts":
        points = ((10, 36), (40, 10), (40, 62), (70, 36), (96, 12), (96, 60))
        links = "".join(f"M{points[a][0]} {points[a][1]}L{points[b][0]} {points[b][1]}" for a, b in ((0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (3, 5)))
        nodes = "".join(f'<circle cx="{x}" cy="{y}" r="7.5" fill="{GOLD if i in (0, 3) else SILVER}"/>' for i, (x, y) in enumerate(points))
        return f'<path d="{links}" stroke="{GOLD}" stroke-opacity=".4" stroke-width="2"/><path class="go" d="{links}" stroke="{PALE}" stroke-width="3" stroke-linecap="round"/>{nodes}'
    if kind == "agent":
        eyes = "".join(f'<rect class="blink" x="{x}" y="30" width="9" height="13" rx="4" fill="{PALE}"/>' for x in (36, 59))
        return f'<path d="M52 14V6" stroke="{SILVER}" stroke-width="2.5"/><circle class="pulse" cx="52" cy="5" r="5" fill="{GOLD}"/><rect x="20" y="14" width="64" height="52" rx="13" fill="none" stroke="{SILVER}" stroke-width="2.5"/><path d="M12 32V48M92 32V48" stroke="{SILVER}" stroke-width="4" stroke-linecap="round"/>{eyes}<path d="M41 54H63" stroke="{GOLD}" stroke-width="3" stroke-linecap="round"/>'
    if kind == "strategy":
        return f'<path d="M20 4C8 4 14 32 3 36C14 40 8 68 20 68M84 4C96 4 90 32 101 36C90 40 96 68 84 68" fill="none" stroke="{SILVER}" stroke-width="2.500" stroke-linecap="round"/>' + "".join(
            f'<g class="g" style="animation-delay:-{i * 0.9}s"><path d="M{x} {y - 8}V{y + t + 8}" stroke="{GOLD}" stroke-width="2"/><rect x="{x - 6}" y="{y}" width="12" height="{t}" rx="2" fill="{GOLD}"/></g>' for i, (x, y, t) in enumerate(((34, 36, 18), (52, 24, 22), (70, 14, 20)))
        )
    if kind == "study":
        bubbles = "".join(f'<circle class="rise" style="animation-delay:-{i * 0.7}s" cx="{x}" cy="58" r="{r}" fill="{PALE}"/>' for i, (x, r) in enumerate(((46, 3), (56, 4), (51, 2.5), (61, 2.5))))
        return f'<path d="M34 46L25 60A6 6 0 0 0 30 69H74A6 6 0 0 0 79 60L70 46Z" fill="{GOLD}" fill-opacity=".45"/>{bubbles}<path d="M43 3V31L25 60A6 6 0 0 0 30 69H74A6 6 0 0 0 79 60L61 31V3M37 3H67" fill="none" stroke="{SILVER}" stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round"/>'
    if kind == "login":
        return f'<path class="lock" d="M34 34V22A18 18 0 0 1 70 22V34" fill="none" stroke="{SILVER}" stroke-width="4" stroke-linecap="round"/><rect x="24" y="33" width="56" height="37" rx="7" fill="{GOLD}"/><circle cx="52" cy="48" r="5" fill="{BG}"/><path d="M52 50V60" stroke="{BG}" stroke-width="4" stroke-linecap="round"/>'
    return glyph(kind)


PICTURE_CSS = """@keyframes g{0%,100%{opacity:.35}50%{opacity:1}}.g{animation:g 3.6s ease-in-out infinite}
@keyframes go{to{stroke-dashoffset:-54}}.go{stroke-dasharray:6 48;animation:go 1.8s linear infinite}
@keyframes blink{0%,44%,50%,100%{transform:scaleY(1)}47%{transform:scaleY(.1)}}.blink{transform-box:fill-box;transform-origin:center;animation:blink 4s infinite}
@keyframes rise{0%{transform:translateY(4px);opacity:0}25%{opacity:1}100%{transform:translateY(-34px);opacity:0}}.rise{animation:rise 2.8s linear infinite}
@keyframes lock{0%,55%,100%{transform:translateY(0)}70%,88%{transform:translateY(-7px)}}.lock{animation:lock 5s ease-in-out infinite}"""

TASKS = (
    ("computer", "Run the apps yourself", "Install the Workbench on your own computer."), ("answers", "What each app answers", "Which app to open, and when to open it."),
    ("parts", "How the parts connect", "A map of the whole system."), ("agent", "Connect a coding agent", "Give it the Workbench as a set of tools."),
    ("strategy", "Write a strategy", "Start from our template."), ("study", "Run a research study", "Skills that teach an agent our method."),
    ("login", "Add our login to an app", "One account for every product."), ("check", "Check your clones", "Find the ones that are out of date."),
)


def ask(phone):
    if phone:
        return 640, 192, label("START HERE", 40, 72, 21) + text("What do you need?", 38, 138, 50, "sora"), ""
    return 1280, 160, label("START HERE", 56, 74, 19) + text("What do you need?", 53, 134, 50, "sora"), ""


def task(index):
    kind, title, line = TASKS[index]

    def draw(phone):
        left = index % 2 == 0
        if phone:
            w, h, x, room = 320, 208, 28 if left else 7, 285
            body = f'<g transform="translate({x + 22} 24) scale(.92)">{picture(kind)}</g>' + lines(wrap(title, 25, room - 40, "semi"), x + 22, 130, 25, 32, face="semi")
        else:
            w, h, x, room = 640, 144, 56 if left else 10, 574
            body = f'<g transform="translate({x + 28} 36)">{picture(kind)}</g>' + text(title, x + 162, 66, 26, "semi") + text(line, x + 162, 98, 18.5, "inter", GREY)
        return w, h, f'<rect x="{x}" y="8" width="{room}" height="{h - 16}" rx="14" fill="{PANEL}" stroke="{GOLD}" stroke-opacity=".28" stroke-width="1.5"/>' + body, PICTURE_CSS

    return draw


# ---------------------------------------------------------------- how it fits together


def station(kind, x, y, size):
    """The picture inside a box of the diagram, 120 by 80 around x, y."""
    out = ""
    if kind == "history":
        rng, level = random.Random(3), 54.0
        for i in range(9):
            nxt = level + rng.uniform(-15, 13)
            a, b = min(level, nxt), max(level, nxt) + 3
            out += f'<path d="M{8 + i * 13} {a - 6:.0f}V{b + 6:.0f}" stroke="{GOLD if nxt < level else SILVER}" stroke-width="1.8"/><rect x="{4 + i * 13}" y="{a:.0f}" width="8" height="{b - a:.0f}" rx="1.5" fill="{GOLD if nxt < level else BG}" stroke="{GOLD if nxt < level else SILVER}" stroke-width="1.5"/>'
            level = min(max(nxt, 22), 68)
    elif kind == "jobs":
        for i, t in enumerate((92, 64, 108, 78)):
            out += f'<rect x="4" y="{6 + i * 19}" width="112" height="9" rx="4.500" fill="#fff" fill-opacity=".09"/><rect class="load" style="animation-delay:-{i * 1.1}s" x="4" y="{6 + i * 19}" width="{t}" height="9" rx="4.500" fill="{GOLD}"/>'
    elif kind == "apps":
        for i in range(8):
            out += f'<rect class="g" style="animation-delay:-{i * 0.45}s" x="{6 + i % 4 * 28}" y="{10 + i // 4 * 32}" width="22" height="26" rx="4" fill="{GOLD}"/>'
    elif kind == "screen":
        tabs = "".join(f'<rect class="tab" style="animation-delay:{i * 1.5 - 6}s" x="{12 + i * 25}" y="10" width="21" height="8" rx="2" fill="{PALE}"/>' for i in range(4))
        out = f'<rect x="4" y="3" width="112" height="66" rx="6" fill="none" stroke="{SILVER}" stroke-width="2.5"/>{tabs}<path d="M12 56L30 44 44 50 62 32 78 40 108 26" fill="none" stroke="{GOLD}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/><path d="M44 78H76" stroke="{SILVER}" stroke-width="4" stroke-linecap="round"/>'
    else:
        out = f'<path d="M4 72H116" stroke="{SILVER}" stroke-opacity=".5" stroke-width="2"/><path d="M4 60L22 52 36 58 54 36 70 44 88 34 114 22" fill="none" stroke="{GOLD}" stroke-opacity=".35" stroke-width="3" stroke-linejoin="round"/><path class="draw" d="M4 60L22 52 36 58 54 36 70 44 88 34 114 22" pathLength="1" fill="none" stroke="{PALE}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
    return f'<g transform="translate({x - 60 * size:.0f} {y - 40 * size:.0f}) scale({size})">{out}</g>'


FIT_CSS = PICTURE_CSS + """@keyframes flow{to{stroke-dashoffset:-1000}}.flow{stroke-dasharray:4 121;animation:flow 14s linear infinite}
@keyframes load{0%{transform:scaleX(.05)}80%,100%{transform:scaleX(1)}}.load{transform-box:fill-box;transform-origin:left;animation:load 4.4s ease-out infinite}
@keyframes tab{0%,24%{opacity:1}26%,100%{opacity:.25}}.tab{opacity:.5;animation:tab 6s linear infinite}
@keyframes draw{0%{stroke-dashoffset:1}70%,100%{stroke-dashoffset:0}}.draw{stroke-dasharray:1 1;animation:draw 6s ease-out infinite}"""

STATIONS = (
    ("history", "Price history", "Years of futures prices"), ("jobs", "Jobs and live data", "Keeps the apps up to date"), ("apps", "The apps", "One question each"),
    ("screen", "One screen", "Every app as a tab"), ("strategies", "Strategies", "Backtests and paper trading"),
)


def fit(phone):
    def box(kind, title, line, x, y, w, h, bright=False):
        body = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{PANEL}" stroke="{GOLD}" stroke-opacity="{".9" if bright else ".45"}" stroke-width="{2.5 if bright else 1.5}"/>'
        if phone or w > 300:
            return body + station(kind, x + 92, y + h / 2, 1) + text(title, x + 180, y + h / 2 - 2, 27, "semi") + text(line, x + 180, y + h / 2 + 28, 20, "inter", GREY)
        return body + station(kind, x + w / 2, y + 66, 1) + text(title, x + w / 2, y + 144, 23, "semi", anchor="middle") + text(line, x + w / 2, y + 170, 16.5, "inter", GREY, "middle")

    def pipe(d):
        return f'<path d="{d}" fill="none" stroke="{GOLD}" stroke-opacity=".35" stroke-width="3"/><path class="flow" d="{d}" fill="none" stroke="{PALE}" stroke-width="7" stroke-linecap="round" pathLength="250"/>'

    if phone:
        w, h, x, bw, bh, gap = 640, 1088, 40, 560, 124, 42
        y = [236 + i * (bh + gap) for i in range(5)]
        out = [label("HOW IT FITS TOGETHER", 40, 84, 21), text("From price", 38, 146, 50, "sora"), text("to one screen.", 38, 202, 50, "sora", "url(#g)")]
        out += [pipe(f"M{x + 92} {y[i] + bh}V{y[i + 1]}") for i in range(3)]
        out.append(pipe(f"M{x + bw} {y[1] + bh / 2}H{x + bw + 18}V{y[4] + bh / 2}H{x + bw}"))
        out += [box(*STATIONS[i], x, y[i], bw, bh, i == 3) for i in range(5)]
    else:
        w, h, bw, bh, gap = 1280, 608, 250, 196, 56
        x, y, low = [56 + i * (bw + gap) for i in range(4)], 188, 436
        out = [label("HOW IT FITS TOGETHER", 56, 82, 19), text("From price to one screen.", 53, 144, 50, "sora")]
        out += [pipe(f"M{x[i] + bw} {y + 98}H{x[i + 1]}") for i in range(3)]
        out.append(pipe(f"M{x[1] + bw / 2} {y + bh}V{low + 42}Q{x[1] + bw / 2} {low + 62} {x[1] + bw / 2 + 20} {low + 62}H{x[2]}"))
        out += [box(*STATIONS[i], x[i], y, bw, bh, i == 3) for i in range(4)] + [box(*STATIONS[4], x[2], low, 2 * bw + gap, 124)]
    return w, h, "".join(out), FIT_CSS


# ---------------------------------------------------------------- drawers

DRAWERS = (
    ("workbench", "apps", "Workbench", "The statistics apps, and what runs them"),
    ("products", "screen", "Websites and member products", "What our members and visitors use"),
    ("trading", "strategies", "Strategies and trading", "Write them, backtest them, paper trade them"),
    ("research", "study", "Research and indicators", "Where new ideas are tested"),
    ("media", "agent", "Lessons, video, and agent tools", "Teaching material, and shared agent memory"),
    ("rules", "check", "Before you change something", "Read this before your first push"),
)


def drawer(kind, title, line, phone):
    w, h, size = (640, 128, 29) if phone else (1280, 128, 32)
    x = 196 if phone else 216
    art = f'<g transform="translate({40 if phone else 56} 28)">{picture(kind)}</g>' if kind in ("study", "agent", "check") else station(kind, 92 if phone else 108, 64, 0.95)
    names = wrap(title, size, w - x - 30, "semi")
    body = art + (lines(names, x, 56 if len(names) > 1 else 74, size, 37, face="semi") if phone else text(title, x, 60, size, "semi") + text(line, x, 92, 20, "inter", GREY))
    return w, h, body, FIT_CSS


ROWS = [
    [("members/top", top)],
    [(f"members/{BUTTONS[i][0]}", quick(i)) for i in range(4)],
    [(f"members/{BUTTONS[i][0]}", quick(i)) for i in range(4, 8)],
    [("members/ask", ask)],
    *[[(f"members/{TASKS[i + k][0]}", task(i + k)) for k in range(2)] for i in range(0, 8, 2)],
    [("members/fit", fit)],
    [("members/open", door("Open my Workbench", "left")), ("members/open-full", door("Open the full stack", "right"))],
]
# Light behind the artwork, in page coordinates: x, y, radius, strength.
GLOWS = {
    False: ((890, 256, 620, 0.30), (80, 480, 420, 0.10), (1240, 1000, 560, 0.14), (60, 1280, 520, 0.12), (1130, 1720, 460, 0.20), (300, 2050, 460, 0.12)),
    True: ((320, 232, 460, 0.32), (600, 960, 380, 0.13), (60, 1400, 440, 0.13), (620, 2100, 480, 0.15), (160, 2700, 460, 0.18)),
}

if __name__ == "__main__":
    build(ROWS, GLOWS)
    for i, (name, kind, title, line) in enumerate(DRAWERS):
        for phone in (False, True):
            page = 640 if phone else 1280
            glows = ((page * (0.08 + 0.17 * i), 64, 330, 0.24),)
            write(f"members/drawer-{name}", phone, drawer(kind, title, line, phone), 0, 0, page, ("tl", "tr", "bl", "br"), glows)
