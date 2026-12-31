"""Render the profile with Python's standard library."""
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

QUERY = """
query($start: DateTime!, $end: DateTime!) {
  user(login:"junhwan12") {
    contributionsCollection(from:$start, to:$end) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
      totalCommitContributions
      totalPullRequestContributions
      commitContributionsByRepository(maxRepositories:100) {
        repository { nameWithOwner isPrivate }
        contributions { totalCount }
      }
    }
  }
}
"""


def fetch():
    end = datetime.now(timezone.utc)
    start = (end - timedelta(days=364)).replace(hour=0, minute=0, second=0, microsecond=0)
    variables = dict(start=start.isoformat(), end=end.isoformat())
    req = Request("https://api.github.com/graphql",
                  json.dumps(dict(query=QUERY, variables=variables)).encode(),
                  {"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                   "Content-Type": "application/json"})
    with urlopen(req, timeout=45) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError([e["message"] for e in result["errors"]])
    return result["data"]["user"]["contributionsCollection"]


def render(data, dark):
    days = [d for w in data["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    dates = [datetime.fromisoformat(d["date"]) for d in days]
    if len(days) != 365 or any(b-a != timedelta(days=1) for a, b in zip(dates, dates[1:])):
        raise ValueError("Incomplete contribution calendar")
    counts = [d["contributionCount"] for d in days]
    repos = sorted(((r["repository"]["nameWithOwner"], r["contributions"]["totalCount"])
                    for r in data["commitContributionsByRepository"]
                    if not r["repository"]["isPrivate"]), key=lambda r: (-r[1], r[0]))
    bg, ink, muted, grid, blue = (
        ("#0d1117", "#edf4ff", "#a4b5cb", "#212d3c", "#64b6ff") if dark else
        ("#ffffff", "#142c47", "#526780", "#e8eff7", "#126bc1"))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="510" '
           'viewBox="0 0 640 510" font-family="DejaVu Sans, sans-serif">',
           '<title>GitHub activity over 365 days</title>']
    add = svg.append

    def label(x, y, value, size=14, color=ink, weight=400, anchor="start"):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def box(x, y, w, h, color, radius=3):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')

    box(0, 0, 640, 510, bg, 12)
    label(20, 30, "Last 365 days", 18, ink, 700)
    label(620, 30, f"{dates[0]:%d %b %Y} – {dates[-1]:%d %b %Y}", 16, muted, anchor="end")
    stats = [
        ("Contributions", sum(counts)),
        ("Active days", sum(n > 0 for n in counts)),
        ("Commits", data["totalCommitContributions"]),
        ("Pull requests", data["totalPullRequestContributions"]),
    ]
    box(20, 47, 600, 82, grid, 10)
    for i, (name, value) in enumerate(stats):
        x = 95 + i*150
        label(x, 74, name, 17, muted, anchor="middle")
        label(x, 113, f"{value:,}", 31, ink, 700, "middle")

    label(20, 168, "Weekly contributions", 21, ink, 700)
    label(620, 168, "52 weeks · excluding today", 16, muted, anchor="end")
    weekly = [sum(counts[i:i+7]) for i in range(0, 364, 7)]
    peak = max(1, max(weekly))
    for n in sorted({0, peak//2, peak}):
        y = 267-round(78*n/peak)
        label(52, y+5, n, 15, muted, anchor="end")
        box(61, y, 559, 1, grid)
    points = " ".join(f"{61+round(i*559/51)},{267-round(v*78/peak)}"
                      for i, v in enumerate(weekly))
    add(f'<polygon points="61,267 {points} 620,267" fill="{blue}" opacity=".12"/>')
    add(f'<polyline points="{points}" stroke="{blue}" fill="none" stroke-width="3" stroke-linejoin="round"/>')
    for i in (0, 13, 26, 39, 51):
        label(61+round(i*559/51), 291, dates[i*7].strftime("%b %d"), 15,
              muted, anchor="end" if i == 51 else "middle")

    label(20, 335, "Top public repositories", 21, ink, 700)
    label(620, 335, "Commits", 17, muted, anchor="end")
    if not repos:
        label(20, 380, "No public commits", 18, muted)
    for i, (name, count) in enumerate(repos[:4]):
        y = 374+i*37
        short = name.removeprefix("junhwan12/")
        if len(short) > 30:
            short = short[:12]+"…"+short[-15:]
        label(20, y, short, 18)
        box(360, y-12, 190, 10, grid, 5)
        box(360, y-12, max(2, round(190*count/max(1, repos[0][1]))), 10, blue, 5)
        label(620, y, f"{count:,}", 19, ink, 700, "end")
    add("</svg>")
    output = "\n".join(svg)
    ET.fromstring(output)
    return output


if __name__ == "__main__":
    data = fetch()
    for theme in ("light", "dark"):
        Path(f"assets/dashboard-{theme}.svg").write_text(render(data, theme == "dark"), encoding="utf-8")
