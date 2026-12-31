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
      totalIssueContributions
      totalPullRequestReviewContributions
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
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="354" '
           'viewBox="0 0 800 354" font-family="Arial, Noto Sans CJK KR, Malgun Gothic, sans-serif">',
           '<title>최근 365일 GitHub 활동</title>']
    add = svg.append

    def label(x, y, value, size=14, color=ink, weight=400, anchor="start"):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def box(x, y, w, h, color, radius=3):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')

    box(0, 0, 800, 354, bg, 12)
    types = [("Commits", data["totalCommitContributions"]),
             ("PRs", data["totalPullRequestContributions"]),
             ("Reviews", data["totalPullRequestReviewContributions"]),
             ("Issues", data["totalIssueContributions"])]
    stats = [("Contributions", sum(counts)), ("Active Days", sum(n > 0 for n in counts)),
             types[0], types[1]]
    for i, (name, value) in enumerate(stats):
        x = 10+i*197
        box(x, 6, 189, 60, grid, 9)
        label(x+12, 42, name, 15, muted)
        label(x+177, 44, f"{value:,}", 22 if value < 1000 else 18, ink, 700, "end")

    label(14, 99, "주간 기여 추이", 18, ink, 700)
    label(786, 99, f"최근 365일  ·  {dates[0]:%Y.%m.%d} – {dates[-1]:%Y.%m.%d}", 15, muted, anchor="end")
    # Exclude the current partial day from the 52 complete weeks.
    weekly = [sum(counts[i:i+7]) for i in range(0, 364, 7)]
    peak = max(1, max(weekly))
    for n in sorted({0, peak//2, peak}):
        y = 171-round(55*n/peak)
        label(38, y+5, n, 14, muted, anchor="end")
        box(48, y, 738, 1, grid)
    points = " ".join(f"{48+round(i*738/51)},{171-round(v*55/peak)}"
                      for i, v in enumerate(weekly))
    add(f'<polygon points="48,171 {points} 786,171" fill="{blue}" opacity=".12"/>')
    add(f'<polyline points="{points}" stroke="{blue}" fill="none" stroke-width="3" stroke-linejoin="round"/>')
    for i in (0, 10, 20, 30, 40, 51):
        label(48+round(i*738/51), 192, dates[i*7].strftime("%m.%d"), 14,
              muted, anchor="end" if i == 51 else "middle")

    label(14, 228, "공개 저장소별 커밋", 18, ink, 700)
    if not repos:
        label(14, 264, "공개 커밋 없음", 16, muted)
    for i, (name, count) in enumerate(repos[:4]):
        y = 256+i*28
        short = name.removeprefix("junhwan12/")
        if len(short) > 28:
            short = short[:10]+"…"+short[-15:]
        label(14, y, short, 16)
        box(270, y-11, 142, 9, grid, 4)
        box(270, y-11, max(2, round(142*count/max(1, repos[0][1]))), 9, blue, 4)
        label(462, y, f"{count:,}", 16, ink, 700, "end")

    box(483, 213, 1, 131, grid)
    label(505, 228, "활동 유형", 18, ink, 700)
    total = sum(value for _, value in types)
    offset = 0
    for i, (name, value) in enumerate(types):
        color = [blue, "#43b6af", "#9882d8", "#df994b"][i]
        length = 238.76*value/max(1, total)
        if length:
            add(f'<circle cx="554" cy="294" r="38" fill="none" stroke="{color}" '
                f'stroke-width="16" stroke-dasharray="{length:.3f} 240" '
                f'stroke-dashoffset="{-offset:.3f}" transform="rotate(-90 554 294)"/>')
        offset += length
        y = 256+i*28
        box(623, y-11, 10, 10, color)
        label(644, y, name, 16)
        label(786, y, value, 16, ink, 700, "end")
    add("</svg>")
    output = "\n".join(svg)
    ET.fromstring(output)
    return output


if __name__ == "__main__":
    data = fetch()
    for theme in ("light", "dark"):
        Path(f"assets/dashboard-{theme}.svg").write_text(render(data, theme == "dark"), encoding="utf-8")
