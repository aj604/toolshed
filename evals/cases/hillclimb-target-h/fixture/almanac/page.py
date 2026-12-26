"""One harbour's page."""
from pathlib import Path

from almanac import chart, tide

DAYS = 7
CSS = Path(__file__).resolve().parent.parent / "assets/almanac.css"


def menu(harbours):
    return "\n".join(
        f'      <li style="display: inline-block; margin: 0 12px 6px 0; font-size: 14px"><a style="color: #0b4f6c; text-decoration: none" href="{h["slug"]}.html" title="Tide times for {h["name"]}">{h["name"]}</a></li>'
        for h in harbours)


def times(readings):
    """High and low waters: (minute, metres, kind)."""
    out = []
    for (_, a), (m, b), (_, c) in zip(readings, readings[1:], readings[2:]):
        if a < b >= c or a > b <= c:
            out.append((m, b, "High" if b > a else "Low"))
    return out


def render(harbour, harbours):
    days = []
    for n in range(DAYS):
        readings = tide.day(harbour, n)
        rows = "".join(f"<tr><td>{k}</td><td>{m // 60:02}:{m % 60:02}</td><td>{h:.1f} m</td></tr>" for m, h, k in times(readings))
        days.append(f"<h2>Day {n + 1}</h2>\n{chart.svg(readings)}\n<table>{rows}</table>")
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>{harbour["name"]} tides</title>
    <style>
{CSS.read_text()}
    </style>
  </head>
  <body>
    <ul>
{menu(harbours)}
    </ul>
    <h1>{harbour["name"]}</h1>
    {"".join(days)}
  </body>
</html>
"""
