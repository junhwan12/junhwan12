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
    }
  }
}
"""


def fetch():
    end = datetime.now(timezone.utc)
    start = (end - timedelta(days=89)).replace(hour=0, minute=0, second=0, microsecond=0)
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


def summarize(data):
    days = [d for w in data["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    dates = [datetime.fromisoformat(d["date"]) for d in days]
    if len(days) != 90 or any(b-a != timedelta(days=1) for a, b in zip(dates, dates[1:])):
        raise ValueError("Incomplete contribution calendar")
    counts = [d["contributionCount"] for d in days]
    weeks, months = {}, {}
    for day, count in zip(dates, counts):
        monday = day - timedelta(days=day.weekday())
        weeks[monday] = weeks.get(monday, 0) + count
        months.setdefault(day.strftime("%Y-%m"), []).append((day, count))

    current = longest = 0
    for monday, count in weeks.items():
        if count:
            current += 1
            longest = max(current, longest)
        elif monday + timedelta(days=6) < dates[-1]:
            # The final calendar week can still receive contributions.
            current = 0
    return dates, counts, weeks, months, current, longest


def render(data, dark):
    dates, counts, weeks, months, current, longest = summarize(data)
    bg, ink, muted, grid, blue = (
        ("#0d1117", "#edf4ff", "#a4b5cb", "#212d3c", "#64b6ff") if dark else
        ("#ffffff", "#142c47", "#526780", "#e8eff7", "#126bc1"))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="354" '
           'viewBox="0 0 800 354" font-family="Arial, Noto Sans CJK KR, Malgun Gothic, sans-serif">',
           '<title>최근 90일 GitHub 활동</title>']
    add = svg.append

    def label(x, y, value, size=14, color=ink, weight=400, anchor="start"):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def box(x, y, w, h, color, radius=3):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')

    box(0, 0, 800, 354, bg, 12)
    stats = [("Contributions", sum(counts)), ("Active Days", sum(n > 0 for n in counts)),
             ("Active Weeks", sum(n > 0 for n in weeks.values())), ("Weekly Streak", current)]
    for i, (name, value) in enumerate(stats):
        x = 10+i*197
        box(x, 6, 189, 60, grid, 9)
        label(x+12, 42, name, 15, muted)
        label(x+177, 44, f"{value:,}", 22 if value < 1000 else 17, ink, 700, "end")

    label(14, 99, "주간 기여 추이", 18, ink, 700)
    label(786, 99, f"최근 90일  ·  {dates[0]:%Y.%m.%d} – {dates[-1]:%Y.%m.%d}", 15, muted, anchor="end")
    peak = max(1, max(weeks.values()))
    step = 780/len(weeks)
    box(10, 180, 780, 1, grid)
    for i, (monday, count) in enumerate(weeks.items()):
        x = round(10+(i+0.5)*step)
        h = round(53*count/peak)
        if count:
            box(x-15, 180-max(3, h), 30, max(3, h), blue, 3)
        label(x, 172-h, count, 14, ink if count else muted, 600, "middle")
        # Assign each Monday–Sunday week to the month containing its Thursday.
        thursday = monday + timedelta(days=3)
        week_number = (thursday.day - 1) // 7 + 1
        label(x, 200, f"{thursday.month}월 {week_number}주", 13, muted, anchor="middle")

    label(14, 235, "월별 활동 일수", 18, ink, 700)
    label(489, 235, "활동일 / 집계일", 14, muted, anchor="end")
    for i, days in enumerate(months.values()):
        y = 261+i*26
        first, last = days[0][0], days[-1][0]
        active = sum(n > 0 for _, n in days)
        label(14, y, f"{first.month}월", 16, ink, 700)
        label(64, y, f"{first.day}–{last.day}일" if len(days)>1 else f"{first.day}일", 14, muted)
        box(149, y-10, 251, 9, grid, 4)
        if active:
            box(149, y-10, round(251*active/len(days)), 9, blue, 4)
        label(489, y, f"{active} / {len(days)}", 16, ink, 600, "end")

    box(517, 219, 1, 122, grid)
    # Normalize by days, so partial calendar weeks do not lower the average.
    average = sum(n > 0 for n in counts) * 7 / len(counts)
    label(536, 237, "최장 연속 활동", 16, ink, 700)
    label(675, 237, "주평균 활동일", 16, ink, 700)
    label(536, 280, f"{longest}주", 30, blue, 700)
    label(675, 280, f"{average:.1f}일", 30, blue, 700)
    label(536, 312, "연속 활동은 월~일 중 1회 이상 기여", 14, muted)
    label(536, 336, "주평균은 최근 90일을 7일로 환산", 14, muted)
    add("</svg>")
    output = "\n".join(svg)
    ET.fromstring(output)
    return output


if __name__ == "__main__":
    data = fetch()
    for theme in ("light", "dark"):
        Path(f"assets/dashboard-{theme}.svg").write_text(render(data, theme == "dark"), encoding="utf-8")
