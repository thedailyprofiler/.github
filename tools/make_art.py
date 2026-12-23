"""Draw the banners and cards used by the organization profile pages.

Run from the repository root: python tools/make_art.py
It rewrites the SVG files in profile/. The candles are decoration, not market data.
"""
import math
import random
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "profile"
BLACK, YELLOW, WHITE, GREY = "#050505", "#f7d000", "#ECF4F7", "#9aa4aa"
FONT = "font-family=\"'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif\""


def logo(x, y, scale):
    paths = re.findall(r"<path.*?/>", (OUT / "logo.svg").read_text(encoding="utf8"), re.S)[1:]
    return f'<g transform="translate({x} {y}) scale({scale})">{"".join(paths)}</g>'


def candles(x0, mid, count, step, width, seed):
    rng = random.Random(seed)
    out, price = [], mid + 84
    for i in range(count):
        drift = -11 + 24 * math.sin(i / 2.2 + 0.4)
        close = price + drift + rng.uniform(-16, 16)
        high, low = min(price, close) - rng.uniform(8, 24), max(price, close) + rng.uniform(8, 24)
        x, up = x0 + i * step, close < price
        top, height = min(price, close), max(abs(close - price), 4)
        body = f'fill="{YELLOW}"' if up else f'fill="{BLACK}" stroke="{WHITE}" stroke-width="2"'
        line = YELLOW if up else WHITE
        out.append(
            f'<path d="M{x} {high:.1f}V{low:.1f}" stroke="{line}" stroke-width="2"/>'
            f'<rect x="{x - width / 2}" y="{top:.1f}" width="{width}" height="{height:.1f}" rx="2" {body}/>'
        )
        price = close
    return "".join(out), x0 + (count - 1) * step, price


def cloud(x, y, right):
    def band(spread):
        pts = [(x + (right - x) * t / 24, spread * math.sqrt(t / 24)) for t in range(25)]
        upper = " ".join(f"{px:.1f},{y - d:.1f}" for px, d in pts)
        lower = " ".join(f"{px:.1f},{y + d:.1f}" for px, d in reversed(pts))
        return f'<polygon points="{upper} {lower}" fill="{YELLOW}" fill-opacity=".17"/>'

    middle = f'<path d="M{x} {y:.1f}H{right}" stroke="{YELLOW}" stroke-width="2" stroke-dasharray="7 7"/>'
    return f'<g>{band(104)}{band(66)}{band(32)}{middle}</g>'


def banner(name, label, line1, line2, height, seed):
    mid = height / 2
    grid = "".join(f'<path d="M0 {y}H1280" stroke="#fff" stroke-opacity=".05"/>' for y in range(40, height, 40))
    bars, x, y = candles(745, mid, 12, 30, 18, seed)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 {height}" fill="none" role="img" aria-label="{label}">'
        f'<defs><clipPath id="r"><rect width="1280" height="{height}" rx="22"/></clipPath></defs>'
        f'<g clip-path="url(#r)"><rect width="1280" height="{height}" fill="{BLACK}"/>{grid}'
        f"{cloud(x, y, 1280)}{bars}{logo(28, mid - 112, 0.36)}"
        f'<text x="54" y="{mid + 62}" {FONT} font-size="44" font-weight="700" fill="{WHITE}">{line1}</text>'
        f'<text x="54" y="{mid + 112}" {FONT} font-size="{44 if name == "banner" else 27}" '
        f'font-weight="{700 if name == "banner" else 400}" fill="{YELLOW if name == "banner" else GREY}">{line2}</text>'
        "</g></svg>"
    )
    (OUT / f"{name}.svg").write_text(svg, encoding="utf8", newline="\n")


ICONS = {
    "bootcamp": "".join(f'<rect x="{i * 9}" y="{58 - i * 7}" width="6" height="{8 + i * 7}" rx="1.5" fill="{YELLOW}"/>' for i in range(8)),
    "wargaming": f'<circle cx="34" cy="34" r="31" stroke="{YELLOW}" stroke-width="5"/><path d="M27 20L50 34L27 48Z" fill="{YELLOW}"/>',
    "tools": "".join(
        f'<rect x="{i * 10}" y="{66 - h}" width="7" height="{h}" rx="1.5" fill="{YELLOW}"/>' for i, h in enumerate((9, 23, 46, 64, 46, 23, 9))
    ),
    "pack": f'<g stroke="{YELLOW}" stroke-width="5"><circle cx="34" cy="21" r="12"/><path d="M12 63C12 48 21 41 34 41S56 48 56 63"/>'
    '<path d="M9 34C3 38 0 44 0 52M59 34C65 38 68 44 68 52" stroke-linecap="round"/></g>',
}


def card(name, title, lines):
    text = "".join(f'<text x="136" y="{118 + 34 * i}" {FONT} font-size="24" fill="{GREY}">{line}</text>' for i, line in enumerate(lines))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 200" fill="none" role="img" aria-label="{title}">'
        f'<rect x="1" y="1" width="638" height="198" rx="18" fill="{BLACK}" stroke="{YELLOW}" stroke-opacity=".35" stroke-width="2"/>'
        f'<g transform="translate(38 52)">{ICONS[name]}</g>'
        f'<text x="136" y="76" {FONT} font-size="34" font-weight="700" fill="{WHITE}">{title}</text>{text}'
        f'<path d="M590 54L604 66L590 78" stroke="{YELLOW}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
    (OUT / f"card-{name}.svg").write_text(svg, encoding="utf8", newline="\n")


banner("banner", "The Daily Profiler", "Price doesn’t lie.", "Learn to read it.", 360, 18)
banner("banner-members", "The Daily Profiler member guide", "Member guide", "What we build, where it lives, and who to ask.", 320, 138)
card("bootcamp", "The Bootcamp", ("Eight phases, from reading live price", "to your own written business plan."))
card("wargaming", "Wargaming", ("Free live session on YouTube,", "08:30 ET, Monday to Friday."))
card("tools", "Free tools", ("Calculators and simulators for", "planning risk, with a free account."))
card("pack", "Pack Trade Group", ("Our partner’s live-trading community,", "with sessions every weekday."))
