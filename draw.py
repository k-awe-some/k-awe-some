"""Draws the past year on GitHub as four ridges: mountains-dark.svg and mountains-light.svg."""
import json
import os
from datetime import date, timedelta
import urllib.request

USER = "k-awe-some"
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }"""
CAPTION = "the trail so far"
TITLE = "My past year on GitHub, drawn as four mountain ridges, one per quarter"
DASH = "\u2013"
W, H = 487, 140
# x, height, caption size, line width and moon size of the picture in each layout.
BESIDE = (60, 140, 8.5, 1.4, 7.5)  # clear space on the left keeps the words at a distance
STACKED = (0, 126, 13, 2.1, 11)  # full width on small screens, with space below
THEMES = {
    # wall, glow, ink, caption, then the ridges from the oldest quarter to the latest
    "dark": ("#0d1117", "#1b212a", "#f2c98a", "#8b949e", "#232b36", "#1c232d", "#151b23", "#0e131a"),  # night
    "light": ("#f4d9c6", "#fdf1e4", "#8c3b2e", "#70615a", "#f3d3be", "#ebbfa6", "#dfa78c", "#cf8d72"),  # morning
}


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub refused the query: {body['errors']}")
    calendar = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [d for w in calendar["weeks"] for d in w["contributionDays"]]


def quarters(days):
    """52 seven-day totals ending today, lightly smoothed, in four groups of 13."""
    days = [d["contributionCount"] for d in days[-364:]]
    weeks = [sum(days[i:i + 7]) for i in range(0, len(days), 7)]
    if len(weeks) < 52 or not any(weeks):
        raise SystemExit("No activity came back, so the current drawing stays.")
    smooth = []
    for i in range(len(weeks)):
        near = [(weeks[j], k) for j, k in ((i - 1, 1), (i, 2), (i + 1, 1)) if 0 <= j < len(weeks)]
        smooth.append(sum(v * k for v, k in near) / sum(k for _, k in near))
    return [smooth[i:i + 13] for i in range(0, 52, 13)]


def ridge(weeks, x, foot, rise):
    """One quarter, stretched so its quietest week is the valley and its busiest the peak."""
    low, high = min(weeks), max(weeks)
    step = (W - x + 16) / 12
    return [(x - 8 + i * step, foot - rise * (v - low) / ((high - low) or 1)) for i, v in enumerate(weeks)]


def curve(p):
    d = f"M{p[0][0]:.1f} {p[0][1]:.1f}"
    for i in range(len(p) - 1):
        a, b, c, e = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        d += (f"C{b[0] + (c[0] - a[0]) / 6:.1f} {b[1] + (c[1] - a[1]) / 6:.1f}"
              f" {c[0] - (e[0] - b[0]) / 6:.1f} {c[1] - (e[1] - b[1]) / 6:.1f} {c[0]:.1f} {c[1]:.1f}")
    return d


def months(days):
    """The months each quarter covers, such as jan to mar. The latest one runs to now."""
    starts = [date.fromisoformat(d["date"]) + timedelta(15) for d in days[-364::91]]
    last = [start.replace(day=1) - timedelta(1) for start in starts[1:]]
    ends = [f"{day:%b}".lower() for day in last] + ["now"]
    return [f"{start:%b}".lower() + DASH + end for start, end in zip(starts, ends)]


def height_at(p, x):
    for a, b in zip(p, p[1:]):
        if a[0] <= x <= b[0]:
            return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    return H


def summits(ridges, labels, x, size):
    """The highest point of each ridge that nothing hides and that has room for its label."""
    taken = [(x, 0, x + 14 + len(CAPTION) * size * .62, size * 2.4), (W - 44, 0, W, 42)]  # caption, moon
    found = []
    for i, p in enumerate(ridges):
        half, spots = len(labels[i]) * size * .31, []
        for px, py in p[1:-1]:
            middle = min(max(px, x + half + 8), W - half - 8)
            box = (middle - half, py - size * 1.7, middle + half, py - size * .4)
            hidden = any(height_at(near, px) < py + 1 for near in ridges[i + 1:])
            clash = any(box[0] < t[2] and box[2] > t[0] and box[1] < t[3] and box[3] > t[1] for t in taken)
            spots.append((hidden + clash, py, middle, box))
        _, py, middle, box = min(spots)
        taken.append(box)
        found.append((middle, py - size * .65))
    return found


def picture(name, days, x, height, size, stroke, moon, wall, glow, ink, grey, *fills):
    ridges = [ridge(weeks, x, height * (.557 + i * .136), height * (.286 - i * .021))
              for i, weeks in enumerate(quarters(days))]
    labels = months(days)
    hills = signs = ""
    for i, (p, fill, (lx, ly)) in enumerate(zip(ridges, fills, summits(ridges, labels, x, size))):
        d = curve(p)
        area = f"{d}V{height + 40}H{x - 8}Z"
        hills += (f'<g class="ridge" style="animation-delay: {i * .15:.2f}s"><path d="{area}" fill="{fill}"/>'
                  f'<path d="{d}" fill="none" stroke="{ink}" stroke-opacity="{.22 + i * .2:.2f}" stroke-width="{stroke}"/>'
                  f'<g class="lit stop{i}"><path d="{area}" fill="{ink}" fill-opacity=".13"/>'
                  f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="{stroke * 1.4:.2f}"/></g></g>\n')
        signs += (f'<text class="sign stop{i}" x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle"'
                  f' font-size="{size}" fill="{ink}">{labels[i]}</text>\n')
    return f"""<g class="{name}">
<defs>
<linearGradient id="{name}-sky" x1="0" y1="1" x2="1" y2="0"><stop offset=".3" stop-color="{wall}"/><stop offset="1" stop-color="{glow}"/></linearGradient>
<clipPath id="{name}-frame"><rect x="{x}" width="{W - x}" height="{height}" rx="6"/></clipPath>
</defs>
<g clip-path="url(#{name}-frame)">
<rect x="{x}" width="{W - x}" height="{height}" fill="url(#{name}-sky)"/>
<circle cx="{W - 26}" cy="{height * .19:.1f}" r="{moon}" fill="{ink}" fill-opacity=".9"/>
{hills}{signs}<text x="{x + 14}" y="{height * .1 + size * .55:.1f}" font-size="{size}" fill="{grey}">{CAPTION}</text>
</g>
</g>"""


def svg(days, *colours):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img">
<title>{TITLE}</title>
<style>
.stacked {{ display: none }}
@media (max-width: 460px) {{ .beside {{ display: none }} .stacked {{ display: inline }} }}
text {{ font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace }}
.ridge {{ animation: rise 1.4s ease-out both }}
.lit, .sign {{ opacity: 0; animation: tour 11.2s infinite }}
.stop0 {{ animation-delay: 1.8s }} .stop1 {{ animation-delay: 4.6s }} .stop2 {{ animation-delay: 7.4s }} .stop3 {{ animation-delay: 10.2s }}
@keyframes tour {{ 0%, 30%, to {{ opacity: 0 }} 6%, 23% {{ opacity: 1 }} }}
@keyframes rise {{ from {{ transform: translateY(26px); opacity: 0 }} }}
@media (prefers-reduced-motion: reduce) {{ .ridge, .lit, .sign {{ animation: none }} .sign {{ opacity: 1 }} }}
</style>
{picture("beside", days, *BESIDE, *colours)}
{picture("stacked", days, *STACKED, *colours)}
</svg>
"""


if __name__ == "__main__":
    days = fetch()
    for name, colours in THEMES.items():
        with open(f"mountains-{name}.svg", "w", encoding="utf-8") as file:
            file.write(svg(days, *colours))
