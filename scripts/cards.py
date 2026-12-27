"""Draw the profile README cards as SVGs in the TokyoNight Night terminal theme.

Usage: GH_TOKEN=... python3 scripts/cards.py <github user>
Needs only the Python standard library.
"""
import collections
import datetime as dt
import math
import os
import sys
from html import escape

BG, PANEL, LINE, EMPTY = "#1a1b26", "#16161e", "#292e42", "#24283b"
FG, MUTED = "#c0caf5", "#a9b1d6"
BLUE, CYAN, GREEN, PURPLE, RED, ORANGE, YELLOW, TEAL, GRAY = (
    "#7aa2f7", "#7dcfff", "#9ece6a", "#bb9af7", "#f7768e", "#ff9e64", "#e0af68", "#73daca", "#737aa2")
LANGUAGES = {"Swift": ORANGE, "Go": CYAN, "Ruby": RED, "JavaScript": YELLOW, "HTML": PURPLE,
             "Shell": GREEN, "Lua": BLUE, "Python": TEAL}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MONTH_NAMES = "January February March April May June July August September October November December".split()
DAYS = "Mondays Tuesdays Wednesdays Thursdays Fridays Saturdays Sundays".split()
GAP = 6
CHAR = 0.602  # Width of a monospace character, as a share of the font size.


def text(x, y, s, size=13, fill=MUTED, weight=400, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(str(s))}</text>')


def rect(x, y, w, h, fill, r=0):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" rx="{r}"/>'


def circle(x, y, r, fill, extra=""):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" {extra}/>'


def line(a, b, stroke, width=1.0, extra=""):
    return (f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{stroke}" '
            f'stroke-width="{width:.1f}" {extra}/>')


def path(d, fill="none", stroke="none", width=1.0, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {extra}/>'


def poly(points):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)


def smooth(points):
    d = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        m = (x0 + x1) / 2
        d += f"C{m:.1f} {y0:.1f} {m:.1f} {y1:.1f} {x1:.1f} {y1:.1f}"
    return d


def polar(cx, cy, r, turn):
    return cx + r * math.sin(turn * 2 * math.pi), cy - r * math.cos(turn * 2 * math.pi)


def mix(a, b, t):
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(a, b))


def card(w, h, title, note, alt, body, right=None, side=None):
    """Wrap a drawing in the shared terminal frame: prompt, title and a comment line.

    Every card leaves a clear gap below. Half-width cards name their side to leave one between them too.
    """
    full, shift = (w + GAP, GAP if side == "right" else 0) if side else (w, 0)
    head = text(20, 34, "❯", 17, GREEN, 700) + text(38, 34, title, 17, FG, 700) + text(20, 55, "# " + note, 12)
    if right:
        head += text(w - 20, 34, right[0], 17, ORANGE, 700, "end") + text(w - 20, 55, right[1], 12, MUTED, 400, "end")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{full}" height="{h + GAP}" viewBox="{-shift} 0 {full} {h + GAP}" role="img" '
            f'aria-label="{escape(alt)}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{BG}" stroke="{LINE}"/>{head}{body}</svg>\n')


class Stats:
    def __init__(self, data):
        self.today = dt.date.fromisoformat(data["today"])
        self.years = [int(y) for y in data["years"]]
        self.totals = {int(y): v["total"] for y, v in data["years"].items()}
        self.public = {int(y): v["public"] for y, v in data["years"].items()}
        self.days = {dt.date.fromisoformat(d): n for v in data["years"].values() for d, n in v["days"].items()}
        self.days = {d: n for d, n in self.days.items() if d <= self.today}
        self.total = sum(self.totals.values())
        self.months = collections.Counter()
        self.weeks = collections.Counter()
        for d, n in self.days.items():
            self.months[d.year, d.month] += n
            self.weeks[d.year, min(51, (d.timetuple().tm_yday - 1) // 7)] += n
        self.repos, self.hours = data["repos"], data["hours"]


def city(s):
    n = len(s.years)
    hw = 594 / (12 + n)
    hh, ox, oy = hw / 2, 122 + n * hw, 122
    peak = max(s.months, key=s.months.get)
    top = max(1, s.months[peak])

    def iso(m, y):
        return ox + (m - y) * hw, oy + (m + y) * hh

    out = ["<style>.t{animation:rise .7s ease-out backwards}@keyframes rise{from{opacity:0;transform:translateY(16px)}}"
           "@media(prefers-reduced-motion:reduce){.t{animation:none}}</style>",
           circle(724, 150, 40, EMPTY), circle(710, 140, 35, BG),
           path(poly([iso(0, 0), iso(12, 0), iso(12, n), iso(0, n)]) + "Z", PANEL, LINE)]
    for yi, year in enumerate(s.years):
        for m in range(12):
            count = s.months[year, m + 1]
            a, b, c, d = iso(m + .1, yi + .1), iso(m + .9, yi + .1), iso(m + .9, yi + .9), iso(m + .1, yi + .9)
            if not count:
                out.append(path(poly([a, b, c, d]) + "Z", EMPTY))
                continue
            h, t = max(2, count / top * 125), min(1, count / top * 1.5)
            base = ORANGE if (year, m + 1) == peak else mix("#4a5f9e", BLUE, t)

            def up(p):
                return p[0], p[1] - h
            tower = (path(poly([d, c, up(c), up(d)]) + "Z", mix(base, BG, .38)) + path(poly([c, b, up(b), up(c)]) + "Z", mix(base, BG, .6))
                     + path(poly([up(a), up(b), up(c), up(d)]) + "Z", base))
            for k in range(1, int(h // 9)):
                tower += line((d[0] + 3, d[1] - k * 9 + 1.5), (c[0] - 3, c[1] - k * 9 - 1.5), YELLOW, 1.6, 'stroke-dasharray="3 3" opacity=".75"')
            out.append(f'<g class="t" style="animation-delay:{(m + yi) * .04:.2f}s">{tower}</g>')
    for yi, year in enumerate(s.years):
        x, y = iso(12, yi + .5)
        out.append(text(x + 8, y + 14, year, 12))
    for m in range(12):
        x, y = iso(m + .5, n)
        out.append(text(x - 4, y + 17, MONTHS[m], 12, MUTED, 400, "middle"))
    out.append(text(820, 408, f"{MONTH_NAMES[peak[1] - 1]} {peak[0]}", 13, ORANGE, 700, "end") + text(820, 427, f"tallest, {top:,}", 12, MUTED, 400, "end"))
    return card(840, 446, "commit city", "each tower is a month, height is contributions",
                f"Isometric city of monthly contributions, {s.total:,} since {s.years[0]}", "".join(out),
                (f"{s.total:,}", f"contributions since {s.years[0]}"))


def spiral(s):
    cx, cy, r0 = 210, 240, 24
    gap = 134 / (len(s.years) + 1)
    peak = max(s.weeks, key=s.weeks.get)
    top, track, spokes = max(1, s.weeks[peak]), [], []
    for i, year in enumerate(s.years):
        for k in range(52):
            if dt.date(year, 1, 1) + dt.timedelta(k * 7) > s.today:
                break
            turn = i + k / 52
            track.append(polar(cx, cy, r0 + turn * gap, turn))
            if s.weeks[year, k]:
                f = (s.weeks[year, k] / top) ** .6
                spokes.append(line(track[-1], polar(cx, cy, r0 + turn * gap + 2 + f * gap, turn),
                                   ORANGE if (year, k) == peak else mix("#5d4c86", PURPLE, f), 1.8 + turn * .1, 'stroke-linecap="round"'))
    out = path(poly(track), "none", LINE) + "".join(spokes)
    for m in range(12):
        x, y = polar(cx, cy, 170, (m + .5) / 12)
        out += text(x, y + 4, MONTHS[m], 12, MUTED, 400, "middle")
    active = sum(n > 0 for n in s.days.values())
    return card(420, 430, "ten-year spiral" if len(s.years) == 10 else f"{len(s.years)}-year spiral", "one lap a year, spokes are weeks",
                f"Spiral of weekly contributions since {s.years[0]}, with {active:,} active days", out, (f"{active:,}", "active days"), "left")


def clock(s):
    hours = [sum(day[h] for day in s.hours) for h in range(24)]
    total, top, peak = max(1, sum(hours)), max(1, max(hours)), hours.index(max(hours))
    cx, cy, inner, outer = 210, 230, 36, 136
    out = circle(cx, cy, outer + 6, PANEL) + path(f"M{cx - outer - 6} {cy}A{outer + 6} {outer + 6} 0 0 0 {cx + outer + 6} {cy}Z", EMPTY)
    for q in (1 / 3, 2 / 3, 1):
        out += circle(cx, cy, inner + (outer - inner) * q, "none", f'stroke="{LINE}"')
    for h, count in enumerate(hours):
        r, a, b = inner + count / top * (outer - inner), (h + .06) / 24, (h + .94) / 24
        p = [polar(cx, cy, inner, a), polar(cx, cy, r, a), polar(cx, cy, r, b), polar(cx, cy, inner, b)]
        out += path(f"M{p[0][0]:.1f} {p[0][1]:.1f}L{p[1][0]:.1f} {p[1][1]:.1f}A{r:.1f} {r:.1f} 0 0 1 {p[2][0]:.1f} {p[2][1]:.1f}"
                    f"L{p[3][0]:.1f} {p[3][1]:.1f}A{inner} {inner} 0 0 0 {p[0][0]:.1f} {p[0][1]:.1f}Z", ORANGE if h == peak else CYAN)
    out += text(cx, cy + 5, f"{peak:02}:00", 14, FG, 700, "middle")
    for h in (0, 6, 12, 18):
        x, y = polar(cx, cy, outer + 20, h / 24)
        out += text(x, y + 4, f"{h:02}", 12, MUTED, 400, "middle")
    start = max(range(24), key=lambda h: sum(hours[(h + k) % 24] for k in range(9)))
    share = sum(hours[(start + k) % 24] for k in range(9)) / total
    weekday = max(range(7), key=lambda d: sum(s.hours[d]))
    out += text(cx, 415, f"{share:.0%} from {start:02}:00 to {(start + 9) % 24:02}:00, most on {DAYS[weekday]}", 12, MUTED, 400, "middle")
    return card(420, 430, "commit clock", "commits by hour, local time",
                f"Commits by hour of day, peaking at {peak:02}:00", out, (f"{total:,}", "commits"), "right")


def strata(s):
    counts = collections.defaultdict(lambda: [0] * len(s.years))
    for r in s.repos:
        if r["language"]:
            for i, y in enumerate(s.years):
                counts[r["language"]][i] += int(r["created"]) <= y <= int(r["pushed"])
    ranked = sorted(counts, key=lambda name: -sum(counts[name]))
    named = [name for name in ranked if name in LANGUAGES][:6]
    rest = [sum(counts[name][i] for name in ranked if name not in named) for i in range(len(s.years))]
    layers = [(name, counts[name], LANGUAGES[name]) for name in named] + ([("Other", rest, GRAY)] if any(rest) else [])
    totals = [sum(layer[1][i] for layer in layers) for i in range(len(s.years))]
    peak, base = totals.index(max(totals)), 312
    scale, step = 226 / max(1, max(totals)), 372 / (len(s.years) - 1)
    xs, level, out = [24 + i * step for i in range(len(s.years))], [0] * len(s.years), ""
    for name, values, color in layers:
        low = [(x, base - v * scale) for x, v in zip(xs, level)]
        level = [a + b for a, b in zip(level, values)]
        high = [(x, base - v * scale) for x, v in zip(xs, level)]
        out += path(smooth(high) + "L" + smooth(low[::-1])[1:] + "Z", color, BG, 1.5)
    for i, (name, _, color) in enumerate(layers[::-1]):
        out += rect(300, 84 + i * 19, 11, 11, color, 2) + text(318, 94 + i * 19, name, 12, FG)
    for i, (x, y) in enumerate(zip(xs, s.years)):
        out += text(x, 331, f"’{y % 100:02}", 12, MUTED, 400, "middle")
    return card(420, 346, "language strata", "repos in use, by main language",
                f"Active repositories per year by main language, peaking at {max(totals)} in {s.years[peak]}", out,
                (str(max(totals)), f"at the {s.years[peak]} peak"), "left")


def flow(s):
    kinds = collections.Counter()
    for y in s.years:
        kinds.update(s.public[y])
    public = sum(kinds.values())
    private, scale = s.total - public, 206 / max(1, s.total)
    x0, x1, x2, out = 52, 178, 284, ""

    def ribbon(xa, ya, xb, yb, h, color):
        m = (xa + xb) / 2
        return path(f"M{xa} {ya:.1f}C{m} {ya:.1f} {m} {yb:.1f} {xb} {yb:.1f}V{yb + h:.1f}C{m} {yb + h:.1f} {m} {ya + h:.1f} {xa} {ya + h:.1f}Z", color, extra='opacity=".42"')
    into = {"public": 84.0, "private": 84 + public * scale + 24}
    start, y, last = dict(into), 78.0, 0.0
    gap = 46 / len(s.years)
    for year in s.years:
        open_, total = sum(s.public[year].values()), s.totals[year]
        h = total * scale
        out += rect(x0, y, 7, max(h, 1.2), FG, 1)
        last = max(y + h / 2 + 4, last + 12.5)
        out += text(x0 - 7, last, f"’{year % 100:02}", 12, FG if total > s.total / 6 else MUTED, 400, "end")
        for key, value, offset, color in (("public", open_, 0, BLUE), ("private", total - open_, open_ * scale, PURPLE)):
            if value > 0:
                out += ribbon(x0 + 7, y + offset, x1, into[key], value * scale, color)
                into[key] += value * scale
        y += h + gap
    out += rect(x1, start["public"], 9, public * scale, BLUE, 1) + rect(x1, start["private"], 9, private * scale, PURPLE, 1)
    source, y = start["public"], 78.0
    for name, count in kinds.most_common():
        if count > 0:
            h = count * scale
            out += ribbon(x1 + 9, source, x2, y, h, BLUE) + rect(x2, y, 7, max(h, 1.2), BLUE, 1)
            out += text(x2 + 14, y + h / 2 + 4, f"{count:,} {'PRs' if name == 'pull requests' else name}", 12, FG)
            source, y = source + h, y + max(h, 1.2) + 15
    mid = start["private"] + private * scale / 2
    out += text(x1 + 18, mid, f"{private:,} private", 13, FG, 700) + text(x1 + 18, mid + 17, "details stay hidden", 12)
    return card(420, 346, "public and private", "where contributions went",
                f"{private / max(1, s.total):.0%} of {s.total:,} contributions are private", out,
                (f"{private / max(1, s.total):.0%}", "private"), "right")


def squarify(items, x, y, w, h):
    """Lay out (value, item) pairs, largest first, as near-square rectangles."""
    total, out = sum(v for v, _ in items), []
    while items:
        side, area, row = min(w, h), w * h / total, []

        def worst(r):
            t = sum(v for v, _ in r) * area / side
            return max(max(t * t / (v * area), v * area / (t * t)) for v, _ in r)
        while items and (not row or worst(row + [items[0]]) <= worst(row)):
            row.append(items[0])
            items = items[1:]
        size = sum(v for v, _ in row)
        thick, pos = size * area / side, 0
        for v, item in row:
            length = v * area / thick
            out.append((x + pos, y, length, thick, v, item) if w < h else (x, y + pos, thick, length, v, item))
            pos += length
        x, y, w, h = (x, y + thick, w, h - thick) if w < h else (x + thick, y, w - thick, h)
        total -= size
    return out


def treemap(s):
    sizes = collections.Counter()
    for r in s.repos:
        sizes.update(r["sizes"])
    named = [name for name, _ in sizes.most_common() if name in LANGUAGES][:7]
    groups = collections.defaultdict(collections.Counter)
    for r in s.repos:
        for name, size in r["sizes"].items():
            groups[name if name in named else "Other"][r["name"] or "private repos"] += size
    total, out = max(1, sum(sizes.values())), ""
    blocks = sorted(((sum(c.values()), name) for name, c in groups.items()), reverse=True)
    for x, y, w, h, size, name in squarify(blocks, 20, 70, 803, 277):
        w, h, color = w - 3, h - 3, LANGUAGES.get(name, GRAY)
        label = next((t for t in (f"{name} {size / total:.0%}", name) if len(t) * 13 * CHAR < w), "")
        out += text(x + 1, y + 13, label, 13, FG, 700)
        for i, (a, b, cw, ch, v, repo) in enumerate(squarify([(v, k) for k, v in groups[name].most_common()], x, y + 20, w + 2, h - 18)):
            cw, ch = cw - 2, ch - 2
            if cw < .6 or ch < .6:
                continue
            out += rect(a, b, cw, ch, mix(color, BG, .62 if repo == "private repos" else min(.3, i * .05)), 2)
            fits = int((cw - 12) / (12 * CHAR))
            ink = FG if repo == "private repos" else BG
            if fits >= 5 and ch > 20:
                out += text(a + 7, b + 16, repo if len(repo) <= fits else repo[:fits - 1] + "…", 12, ink, 700)
                if ch > 38 and fits >= 6:
                    out += text(a + 7, b + 31, f"{v / 1000:,.0f} KB", 12, ink)
    return card(840, 362, "code treemap", "area is code size, by language and then repo",
                f"Treemap of {total / 1e6:.1f} MB of code by language and repository", out, (f"{total / 1e6:.1f} MB", "of source"))


CARDS = {"commit-city": city, "spiral": spiral, "commit-clock": clock, "language-strata": strata, "public-private": flow, "code-treemap": treemap}


def main(data, folder="profile"):
    stats = Stats(data)
    drawn = {name: draw(stats) for name, draw in CARDS.items()}  # Draw all before writing any.
    os.makedirs(folder, exist_ok=True)
    for name, svg in drawn.items():
        with open(os.path.join(folder, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg)


if __name__ == "__main__":
    import github_data
    main(github_data.fetch(sys.argv[1]))
