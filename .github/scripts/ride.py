"""Draws the last year of GitHub contributions as a track, with a supermoto riding over it.

Usage: ride.py <user> <output folder>
Reads GITHUB_TOKEN from the environment. Standard library only.
"""
import json
import math
import os
import sys
import urllib.request
from datetime import date

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "dark": dict(track="#21262d", text="#9198a1", metal="#c9d1d9", dark="#30363d", tyre="#010409", edge="#6e7681",
                 levels=["", "#5c1118", "#96121d", "#d4111e", "#ff5a63"]),
    "light": dict(track="#e4e7eb", text="#59636e", metal="#8c959f", dark="#32383f", tyre="#1f2328", edge="#1f2328",
                  levels=["", "#f7b4b8", "#ec7078", "#d4111e", "#8a0912"]),
}
STEP, CELL, LEFT, GROUND = 16, 12, 16, 226      # grid pitch, square size, margin, top of the track
WIDTH, HEIGHT = 880, 268
BASE, RADIUS = 54, 12                           # wheelbase and wheel radius
RIDE, PAUSE = 11.0, 1.6                         # seconds on track, seconds before the next lap


def fetch(user):
    body = json.dumps({"query": QUERY, "variables": {"login": user}}).encode()
    request = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        raise SystemExit(answer["errors"])
    calendar = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], LEVELS.index(d["contributionLevel"])) for d in w["contributionDays"]]
             for w in calendar["weeks"]]
    return calendar["totalContributions"], weeks


def wheel_path(tops, start, end):
    """Height of a wheel above the track for every x: ramps up to a stack, falls off it with gravity."""
    def block(x):
        i = (x - LEFT) // STEP
        return tops[i] * STEP if 0 <= i < len(tops) else 0
    raw = [block(x) for x in range(start, end)]
    path = raw[:]
    for i in range(len(path) - 2, -1, -1):      # take off before the stack, not into it
        path[i] = max(path[i], path[i + 1] - 0.95)
    height, speed = path[0], 0.0
    for i, floor in enumerate(path):            # free fall after it
        speed -= 0.022
        height += speed
        if height <= floor:
            height, speed = floor, 0.0
        path[i] = height
    smooth = []
    for i in range(len(path)):
        near = path[max(0, i - 9):i + 10]
        smooth.append(max(sum(near) / len(near), raw[i]))
    return smooth


def lap(tops):
    """Rear wheel position and bike angle along the lap, one sample every few pixels."""
    start, end = -110, WIDTH + 40
    path = wheel_path(tops, start - 10, end + 2 * BASE + 20)
    at = lambda x: path[int(x) - start + 10]
    flat = [abs(at(x + BASE + 45) - at(x)) < 1 and at(x) < 1 for x in range(start, end)]
    lift, wheelie = 0.0, []
    for i, is_flat in enumerate(flat):          # front wheel up wherever there is room for it
        goal = 1.0 if is_flat and start + i > 10 else 0.0
        lift += (goal - lift) * (0.022 if goal else 0.05)
        wheelie.append(lift)
    frames = []
    for x in range(start, end, 8):
        slope = max(-30, min(46, math.degrees(math.atan2(at(x + BASE) - at(x), BASE))))
        balance = 2.2 * math.sin(x / 23)
        lifted = wheelie[x - start]
        frames.append((x, at(x), slope + lifted * (37 + balance)))
    return frames


def bike(c):
    red, deep, white = "#d4111e", "#8a0912", "#ffffff"
    spokes = "".join(f'<path d="M0 0L{8*math.cos(a):.1f} {8*math.sin(a):.1f}"/>'
                     for a in [math.radians(q * 60) for q in range(6)])
    wheel = (f'<circle r="{RADIUS-2}" fill="none" stroke="{c["edge"]}" stroke-width="5"/>'
             f'<circle r="{RADIUS-2}" fill="none" stroke="{c["tyre"]}" stroke-width="3.6"/>'
             f'<circle r="7.6" fill="none" stroke="{red}" stroke-width="1.8"/>'
             f'<g class="spin" stroke="{c["metal"]}" stroke-width="1">{spokes}</g>')
    return f'''{wheel}<g transform="translate({BASE} 0)">{wheel}</g>
<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path stroke="{c["metal"]}" stroke-width="4" d="M0 0L21 -8"/><path stroke="{c["metal"]}" stroke-width="3.6" d="M{BASE} 0L43 -33"/>
<path stroke="{c["metal"]}" stroke-width="3.4" d="M24 -10L12 -17L-9 -25"/><path stroke="{c["dark"]}" stroke-width="2.6" d="M43 -33L41 -41L36 -43"/></g>
<path fill="{c["dark"]}" stroke="{c["edge"]}" stroke-width=".6" d="M18 -5L36 -5L39 -17L30 -22L18 -19Z"/><circle cx="26" cy="-10" r="4" fill="{c["metal"]}"/>
<path fill="{white}" stroke="{c["edge"]}" stroke-width=".6" d="M-15 -34L6 -31L20 -30L18 -22L4 -25Z"/><path fill="{red}" d="M-15 -34L6 -31L12 -30.6L8 -27.4Z"/>
<path fill="{c["dark"]}" d="M-6 -35.4L22 -34L22 -30L4 -31Z"/>
<path fill="{red}" d="M19 -33Q30 -39 41 -35L45 -24L35 -13L29 -15L24 -26Z"/><path fill="{white}" d="M27 -30L41 -30L38 -26L30 -25Z"/>
<path fill="{white}" stroke="{c["edge"]}" stroke-width=".6" d="M44 -40L50 -37L49 -26L44 -27Z"/>
<path fill="{red}" d="M39 -23Q54 -27 67 -15Q54 -21 40 -18Z"/>
<g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path stroke="{deep}" stroke-width="7.5" d="M6 -37L24 -34L20 -16"/><path stroke="{white}" stroke-width="7" d="M20 -19L20 -12"/><path stroke="{c["dark"]}" stroke-width="4" d="M19 -8L26 -8"/>
<path stroke="{red}" stroke-width="11" d="M7 -40L19 -57"/><path stroke="{white}" stroke-width="5" d="M20 -58L31 -51L36 -45"/><path stroke="{c["dark"]}" stroke-width="5" d="M36 -44.5L37 -44"/></g>
<circle cx="24" cy="-69" r="8.4" fill="{white}" stroke="{c["edge"]}" stroke-width=".6"/><path fill="{red}" d="M16 -72Q20 -79 28 -77L41 -75L32 -72Z"/>
<path fill="{c["dark"]}" d="M26 -71L33 -71L32 -65L26 -66Z"/><path fill="{white}" stroke="{c["edge"]}" stroke-width=".6" d="M26 -65L34 -64L31 -60L25 -61Z"/>'''


def draw(total, weeks, c):
    weeks = weeks[-53:]
    stacks = [[level for _, level in week if level] for week in weeks]
    frames = lap([len(s) for s in stacks])
    seconds = RIDE + PAUSE
    share = RIDE / seconds * 100
    stop = lambda i: f"{i / (len(frames) - 1) * share:.2f}%"
    move = "".join(f"{stop(i)}{{transform:translate({x}px,{GROUND - RADIUS - y:.1f}px)}}" for i, (x, y, _) in enumerate(frames))
    turn = "".join(f"{stop(i)}{{transform:rotate({-a:.1f}deg)}}" for i, (_, _, a) in enumerate(frames))
    css = (f".m{{animation:m {seconds}s linear infinite}}.t{{animation:t {seconds}s linear infinite}}"
           f"@keyframes m{{{move}100%{{transform:translate({WIDTH + 40}px,{GROUND - RADIUS}px)}}}}@keyframes t{{{turn}}}"
           ".spin{animation:s .5s linear infinite}@keyframes s{to{transform:rotate(360deg)}}"
           ".d{opacity:0;animation:d .7s ease-out infinite}@keyframes d{0%{opacity:.9;transform:none}100%{opacity:0;transform:translate(-34px,-12px) scale(.4)}}"
           "text{font:12px -apple-system,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif}")
    track, months, seen = "", "", None
    first, last = frames[0][0], frames[-1][0]
    for i, stack in enumerate(stacks):
        x = LEFT + i * STEP
        track += f'<rect x="{x}" y="{GROUND}" width="{CELL}" height="5" rx="1.5" fill="{c["track"]}"/>'
        month = weeks[i][0][0][:7]
        if month != seen and weeks[i][0][0][8:] <= "07" and i < len(stacks) - 1:
            months += f'<text x="{x}" y="{GROUND + 26}" fill="{c["text"]}">{date.fromisoformat(weeks[i][0][0]):%b}</text>'
        seen = month
        if not stack:
            continue
        hit = (x - BASE / 2 - first) / (last - first) * share
        css += (f"@keyframes c{i}{{0%,{hit:.1f}%{{opacity:.38;transform:none}}{hit + 1.2:.1f}%{{opacity:1;transform:translateY(3px)}}"
                f"{hit + 3:.1f}%,97%{{opacity:1;transform:none}}100%{{opacity:.38}}}}.c{i}{{animation:c{i} {seconds}s infinite}}")
        squares = "".join(f'<rect x="{x}" y="{GROUND - (k + 1) * STEP + 2}" width="{CELL}" height="{CELL}" rx="2" fill="{c["levels"][level]}"/>'
                          for k, level in enumerate(stack))
        track += f'<g class="c{i}">{squares}</g>'
    dust = "".join(f'<rect class="d" style="animation-delay:-{k * .17:.2f}s" x="{-6 - k * 3}" y="{4 + k % 2 * 4}" width="4" height="4" rx="1" fill="{c["text"]}"/>' for k in range(4))
    rest = min(range(len(frames)), key=lambda i: abs(frames[i][0] - 190))
    x, y, a = frames[rest]
    label = f"{total} contributions in the last year"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="{label}">'
            f"<title>{label}</title><style>{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
            f'<text x="{LEFT}" y="20" fill="{c["text"]}">{label}</text>{track}{months}'
            f'<g class="m" style="transform:translate({x}px,{GROUND - RADIUS - y:.1f}px)">{dust}<g class="t" style="transform:rotate({-a:.1f}deg)">{bike(c)}</g></g></svg>')


if __name__ == "__main__":
    user, folder = sys.argv[1:3]
    total, weeks = fetch(user)
    os.makedirs(folder, exist_ok=True)
    for name, colours in THEMES.items():
        with open(os.path.join(folder, f"contribution-ride-{name}.svg"), "w", encoding="utf-8") as out:
            out.write(draw(total, weeks, colours))
