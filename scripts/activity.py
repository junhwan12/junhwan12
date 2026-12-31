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
      totalIssueContributions
      totalPullRequestReviewContributions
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
    types = dict(Commits=data["totalCommitContributions"],
                 PRs=data["totalPullRequestContributions"],
                 Issues=data["totalIssueContributions"],
                 Reviews=data["totalPullRequestReviewContributions"])
    bg, ink, muted, grid, blue = (
        ("#0d1117", "#edf4ff", "#a4b5cb", "#212d3c", "#64b6ff") if dark else
        ("#ffffff", "#142c47", "#526780", "#e8eff7", "#126bc1"))
    colors = [blue, "#41a6ac", "#9274d7", "#db9143"]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="556" '
           'viewBox="0 0 900 556" font-family="DejaVu Sans, sans-serif">',
           '<title>GitHub activity over 365 days</title>']
    add = svg.append

    def label(x, y, value, size=14, color=ink, weight=400, anchor="start"):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def box(x, y, w, h, color, radius=3):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')

    box(0, 0, 900, 556, bg, 14)
    label(26, 31, "DEVELOPMENT ACTIVITY", 15, blue, 700)
    label(874, 31, f"{dates[0]:%d %b %Y} – {dates[-1]:%d %b %Y}", 14, muted, anchor="end")
    stats = [("Contributions", sum(counts)), ("Pull requests", types["PRs"]),
             ("Active days", sum(n > 0 for n in counts)), ("Public commit repos", len(repos))]
    for i, (name, value) in enumerate(stats):
        x = 26 + i*215
        box(x, 48, 203, 76, grid, 9)
        label(x+15, 73, name, 14, muted)
        label(x+15, 108, f"{value:,}" + ("+" if i == 3 and len(repos) == 100 else ""), 28, ink, 700)

    label(26, 157, "Weekly contributions", 17, ink, 700)
    weekly = [sum(counts[i:i+7]) for i in range(0, 364, 7)]
    label(874, 157, "52 weeks · today excluded", 13, muted, anchor="end")
    peak = max(1, max(weekly))
    for n in sorted({0, peak//2, peak}):
        y = 257-round(83*n/peak)
        label(58, y+4, n, 12, muted, anchor="end")
        box(67, y, 807, 1, grid)
    points = " ".join(f"{67+round(i*807/51)},{257-round(v*83/peak)}" for i, v in enumerate(weekly))
    add(f'<polygon points="67,257 {points} 874,257" fill="{blue}" opacity=".12"/>')
    add(f'<polyline points="{points}" stroke="{blue}" fill="none" stroke-width="3" stroke-linejoin="round"/>')
    for i in (0, 10, 20, 30, 40, 51):
        label(67+round(i*807/51), 278, dates[i*7].strftime("%b %d"), 12, muted, anchor="middle")

    label(26, 316, "Top public repositories", 17, ink, 700)
    label(495, 316, "Commits", 13, muted, anchor="end")
    if not repos:
        label(26, 360, "No public commits", 14, muted)
    for i, (name, count) in enumerate(repos[:4]):
        y = 345+i*29
        label(26, y, name if len(name) <= 31 else name[:12]+"…"+name[-17:], 13)
        box(309, y-9, 132, 8, grid)
        box(309, y-9, max(1, round(132*count/max(1, repos[0][1]))), 8, blue)
        label(495, y, count, anchor="end")
    box(523, 302, 1, 140, grid)
    label(552, 316, "Contribution types", 17, ink, 700)
    offset = 0
    for i, (name, count) in enumerate(types.items()):
        length = 251.33*count/max(1, sum(types.values()))
        if length:
            add(f'<circle cx="605" cy="386" r="40" fill="none" stroke="{colors[i]}" '
                f'stroke-width="17" stroke-dasharray="{length:.3f} 252" '
                f'stroke-dashoffset="{-offset:.3f}" transform="rotate(-90 605 386)"/>')
        offset += length
        box(687, 336+i*29, 10, 10, colors[i])
        label(708, 346+i*29, name)
        label(874, 346+i*29, count, anchor="end")
    label(26, 473, "Daily contributions", 17, ink, 700)
    palette = [grid, "#afd7fb", "#6cb6f3", "#3289dc", "#14549b"]
    for i, n in enumerate(counts):
        j = i + dates[0].weekday()
        level = 0 if not n else 1+int(3*(n/max(counts))**0.5)
        box(26+16*(j//7), 484+9*(j%7), 13, 7, palette[level], 2)
    for i, color in enumerate(palette):
        box(790+i*17, 463, 13, 9, color)
    label(781, 472, "Less", 12, muted, anchor="end")
    add("</svg>")
    output = "\n".join(svg)
    ET.fromstring(output)
    return output


if __name__ == "__main__":
    data = fetch()
    for theme in ("light", "dark"):
        Path(f"assets/dashboard-{theme}.svg").write_text(render(data, theme == "dark"), encoding="utf-8")
