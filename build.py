"""Generates the animated profile art (light + dark). Run: python3 build.py"""

import base64
import math
import re
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

USER = "Geusan31"
# Verified December 2026: non-merge commits authored by Geusan31 across all
# branches of public repos, excluding automated snake-animation commits (1,754);
# merged pull requests (157); organizations documented in README (4).
STATS = [("1,754", "commits, excluding merges"), ("157", "pull requests merged"),
         ("4", "organizations")]
THEMES = {
    "dark": {
        "bg": "#0d1117", "line": "#30363d", "txt": "#e6edf3", "dim": "#8b949e",
        "accent": "#2dd4bf",
        "lv": ["#1b222c", "#0e4f48", "#117a6b", "#1aab93", "#3ee6c4"],
    },
    "light": {
        "bg": "#ffffff", "line": "#d0d7de", "txt": "#1f2328", "dim": "#59636e",
        "accent": "#0f766e",
        "lv": ["#ebedf0", "#b2ece0", "#62d2bd", "#1fa892", "#0f6e62"],
    },
}
SANS = "font-family:Segoe UI,Helvetica,Arial,sans-serif"
MONO = "font-family:Consolas,Menlo,monospace"


OPENER = urllib.request.build_opener()
OPENER.addheaders = [
    ("User-Agent", "profile-art"),
    ("X-Requested-With", "XMLHttpRequest"),
]


def get(url):
    if urlparse(url).scheme not in ("https",) or urlparse(url).netloc != "github.com":
        raise ValueError("Only https://github.com URLs are allowed")
    with OPENER.open(url, timeout=20) as response:
        return response.read()


def contributions():
    html = get(f"https://github.com/users/{USER}/contributions").decode()
    tips = {
        i: (0 if t.startswith("No") else int(t.split()[0].replace(",", "")))
        for i, t in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>\s*([^<]+)', html)
    }
    days = []
    for tag in re.findall(r'<td[^>]*data-date=[^>]*>', html):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        row, col = map(int, a["id"].split("-")[-2:])
        days.append((col, row, int(a["data-level"]), tips.get(a["id"], 0)))
    if not days:
        raise SystemExit("No contribution data found; keeping the old files.")
    return days


def svg(w, h, t, body, css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}"><style>{css}</style>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" '
        f'fill="{t["bg"]}" stroke="{t["line"]}"/>{body}</svg>'
    )


def text(x, y, s, size, fill, style=SANS, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'style="{style}" text-anchor="{anchor}">{s}</text>'
    )


def shade(c, f):
    return "#" + "".join(f"{int(int(c[i:i+2], 16) * f):02x}" for i in (1, 3, 5))


def city(days, t):
    S, yaw, pitch = 16.5, math.radians(17), 0.68  # camera slightly above

    def p(i, j, z=0):
        return (
            48 + 40 + S * (i * math.cos(yaw) - j * math.sin(yaw)),
            150 + S * (i * math.sin(yaw) + j * math.cos(yaw)) * pitch - z,
        )

    top = max(d[3] for d in days) or 1
    body = ""
    for col, row, lv, n in sorted(days, key=lambda d: p(d[0], d[1])[1]):
        h = 3 + (math.sqrt(n / top) * 115 if n else 0)
        ox, oy = p(col, row)

        def pts(*corners, ox=ox, oy=oy):
            return " ".join(
                f"{p(i, j, z)[0] - ox:.1f},{p(i, j, z)[1] - oy:.1f}"
                for i, j, z in corners
            )

        a, b, c0, d0 = col, row, col + .82, row + .82
        col_ = t["lv"][lv]
        body += (
            f'<g transform="translate({ox:.1f},{oy:.1f})">'
            f'<g class="b" style="animation-delay:{col*.035:.2f}s">'
            f'<polygon points="{pts((a,d0,0),(c0,d0,0),(c0,d0,h),(a,d0,h))}" '
            f'fill="{shade(col_, .78)}"/>'
            f'<polygon points="{pts((c0,b,0),(c0,d0,0),(c0,d0,h),(c0,b,h))}" '
            f'fill="{shade(col_, .62)}"/>'
            f'<polygon points="{pts((a,b,h),(c0,b,h),(c0,d0,h),(a,d0,h))}" '
            f'fill="{col_}"/></g></g>'
        )
    total = sum(d[3] for d in days)
    active = sum(d[3] > 0 for d in days)
    head = (
        text(32, 44, "CONTRIBUTION CITY", 13, t["accent"], MONO)
        + text(32, 84, f"{total:,}", 38, t["txt"], SANS + ";font-weight:800")
        + text(32, 106, "contributions in the last year", 14, t["dim"])
        + text(968, 44, f"{active} active days", 14, t["dim"], SANS, "end")
        + text(968, 66, f"Busiest day: {top}", 14, t["dim"], SANS, "end")
    )
    css = (
        "@keyframes rise{0%{transform:scaleY(0)}10%,94%{transform:scaleY(1)}"
        "100%{transform:scaleY(0)}}"
        ".b{animation:rise 16s cubic-bezier(.2,.8,.2,1) infinite both}"
    )
    return svg(1000, 430, t, body + head, css)


def snake(days, t):
    weeks = max(d[0] for d in days) + 1
    step, x0, y0 = 16, 24, 24
    path = [(c, r if c % 2 == 0 else 6 - r) for c in range(weeks) for r in range(7)]
    at = {cell: k for k, cell in enumerate(path)}
    dur, n = 36, len(path)
    body = ""
    for col, row, lv, _ in days:
        x, y = x0 + col * step, y0 + row * step
        anim = ""
        if lv:
            k = max(at[(col, row)] / n * .92, .001)
            anim = (
                f'<animate attributeName="fill" dur="{dur}s" repeatCount="indefinite" '
                f'calcMode="discrete" values="{t["lv"][lv]};{t["lv"][0]}" '
                f'keyTimes="0;{k:.4f}"/>'
            )
        body += (
            f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" '
            f'fill="{t["lv"][lv]}">{anim}</rect>'
        )
    route = "M" + " L".join(
        f"{x0+c*step+6},{y0+r*step+6}" for c, r in path
    )
    for s in range(6, -1, -1):
        begin = s * dur * .92 / n
        body += (
            f'<rect x="-7" y="-7" width="14" height="14" rx="5" '
            f'fill="#8b5cf6" opacity="{1-s*.1:.1f}">'
            f'<animateMotion dur="{dur}s" begin="{begin:.2f}s" '
            f'repeatCount="indefinite" calcMode="linear" '
            f'keyPoints="0;1;1" keyTimes="0;0.92;1" path="{route}"/></rect>'
        )
    return svg(x0 * 2 + weeks * step - 4, y0 * 2 + 7 * step - 4, t, body)


def banner(t):
    try:
        data = get(f"https://github.com/{USER}.png?size=280")
    except Exception as exc:
        raise SystemExit("Could not fetch GitHub profile photo; keeping the old files.") from exc
    mime = "png" if data[:4] == b"\x89PNG" else "jpeg"
    face = (
        '<clipPath id="f"><circle cx="856" cy="130" r="82"/></clipPath>'
        f'<image x="774" y="48" width="164" height="164" clip-path="url(#f)" '
        f'href="data:image/{mime};base64,{base64.b64encode(data).decode()}"/>'
    )
    css = (
        "@keyframes in{from{opacity:0;transform:translateY(14px)}}.i{animation:in .8s both}"
        "@keyframes spin{to{transform:rotate(360deg)}}"
        ".r{transform-origin:856px 130px;animation:spin 14s linear infinite}"
    )
    bold = SANS + ";font-weight:800"
    body = (
        face
        + f'<circle class="r" cx="856" cy="130" r="94" fill="none" '
        f'stroke="{t["accent"]}" stroke-width="3" stroke-dasharray="150 60 40 60"/>'
        + f'<g class="i">{text(48, 62, "@" + USER, 15, t["accent"], MONO)}'
        + text(48, 118, "Geusan Edurais Aria Daffa", 44, t["txt"], bold) + "</g>"
        + '<g class="i" style="animation-delay:.2s">'
        + text(48, 154, "Front-end engineer and fullstack developer",
               18, t["dim"])
        + "</g>"
        + f'<path d="M48 188H700" stroke="{t["line"]}"/>'
    )
    for k, (num, label) in enumerate(STATS):  # banner stats
        x = 48 + k * 230
        body += (
            f'<g class="i" style="animation-delay:{.4+k*.15:.2f}s">'
            + text(x, 232, num, 30, t["txt"], bold)
            + text(x, 256, label, 13, t["dim"])
            + "</g>"
        )
    return svg(1000, 284, t, body, css)


if __name__ == "__main__":
    days, out = contributions(), Path("assets")
    out.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        for art, content in [
            ("banner", banner(t)), ("city", city(days, t)), ("snake", snake(days, t))
        ]:
            (out / f"{art}-{name}.svg").write_text(content, encoding="utf-8")
    print("assets updated:", sum(d[3] for d in days), "contributions")
