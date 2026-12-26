"""Render a daily contribution heatmap from the public GitHub calendar."""
from datetime import date, timedelta
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/users/WilliamsHugh/contributions"
if __package__:
    from .blueprint import LINE, MUTED, WHITE, panel, svg, text
    from .snake import overlay
else:
    from blueprint import LINE, MUTED, WHITE, panel, svg, text
    from snake import overlay

PALETTE = ("#193652", "#2987c5", "#4ea8e2", "#7ccfff", "#c6eeff")


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.levels = {}
        self.totals = {}
        self.target = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and fields.get("data-date"):
            day = date.fromisoformat(fields["data-date"])
            level = int(fields["data-level"])
            if not 0 <= level <= 4:
                raise ValueError("Invalid heatmap level")
            self.cells[fields["id"]] = day
            self.levels[day] = level
        if tag == "tool-tip":
            self.target = fields.get("for")

    def handle_data(self, data):
        if self.target:
            match = re.match(r"(No|[0-9,]+) contributions? on ", data.strip())
            if match:
                value = match[1].replace(",", "")
                self.totals[self.target] = 0 if value == "No" else int(value)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.target = None

    def series(self):
        by_date = {day: self.totals[key] for key, day in self.cells.items()}
        last = max(by_date)
        # Never replace the last valid chart with incomplete or outdated data.
        if abs((date.today() - last).days) > 2:
            raise ValueError("GitHub returned a stale calendar")
        first = min(by_date)
        length = (last - first).days + 1
        if not 365 <= length <= 371 or len(by_date) != length:
            raise ValueError("Expected one complete public contribution calendar")
        days = [first + timedelta(days=i) for i in range(length)]
        return [(day, by_date[day], self.levels[day]) for day in days]


def streaks(counts):
    # Give today time to finish if no contributions have been made yet.
    active = counts if counts[-1] else counts[:-1]
    current = next((i for i, n in enumerate(reversed(active)) if not n), len(active))
    best = max((len(list(run)) for on, run in groupby(counts, bool) if on), default=0)
    return current, best


def render(days, mobile=False):
    first, last = days[0][0], days[-1][0]
    counts = [n for _, n, _ in days]
    current, best = streaks(counts)
    # Align week columns to Sunday, exactly as in the profile calendar.
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    cols = (last - sunday).days // 7 + 1
    w, h = (500, 247) if mobile else (900, 310)
    pitch = (w - (68 if mobile else 100)) / cols
    cell = pitch - (1.5 if mobile else 2.6)
    left, top = (48, 50) if mobile else (64, 53)
    dates = f"{first:%d %b %Y} – {last:%d %b %Y}"
    title = f"{dates}. {sum(counts):,} contributions. Current streak {current} days. Best streak {best} days."
    out = [panel(1, 1, w-2, h-2, 12)]
    active = []
    last_x = -100
    for day, n, level in days:
        col, row = divmod((day - sunday).days, 7)
        x, y = left + col * pitch, top + row * pitch
        if day.day == 1 and x - last_x >= (56 if mobile else 44) and x + 29 < w - 4:
            out.append(text(round(x), top-13, day.strftime("%b"), 14 if mobile else 16, MUTED))
            last_x = x
        out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell:.2f}" height="{cell:.2f}" '
                   f'rx="{1.3 if mobile else 2.6}" fill="{PALETTE[level]}"><title>{day}: {n}</title></rect>')
        if n:
            active.append((col, row, n))
    out.append(overlay(active, cols, left, top, pitch, cell))
    for i, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        out.append(text(left-8, round(top+i*pitch+cell/2+5), label, 13 if mobile else 15, MUTED, "end"))
    fy = h - 108
    out.append(text(18 if mobile else 31, fy, dates, 15 if mobile else 17, MUTED))
    lx = w-147 if mobile else w-183
    out.append(text(lx-9, fy, "Less", 15, MUTED, "end"))
    for i, color in enumerate(PALETTE):
        out.append(f'<rect x="{lx+i*17}" y="{fy-12}" width="13" height="13" rx="2" fill="{color}"/>')
    out.append(text(lx+89, fy, "More", 15, MUTED))
    out.append(f'<path d="M1 {h-88}H{w-1}M{w/3} {h-88}v87M{2*w/3} {h-88}v87" stroke="{LINE}"/>')
    for i, (label, value, color) in enumerate([("Current streak", current, WHITE),
                                                ("Best streak", best, "#90d4ff"),
                                                ("Contributions", sum(counts), WHITE)]):
        suffix = "" if i == 2 else (" day" if value == 1 else " days")
        x = round(w * (i+.5) / 3)
        out.append(text(x, h-50, f"{value:,}{suffix}", 25 if mobile else 30, color, "middle", True))
        out.append(text(x, h-20, label, 17 if mobile else 19, MUTED, "middle"))
    return svg(w, h, title, "\n".join(out))


def write_charts(html):
    calendar = Calendar()
    calendar.feed(html)
    calendar.close()
    days = calendar.series()
    charts = {"activity.svg": render(days), "activity-mobile.svg": render(days, mobile=True)}
    for name, content in charts.items():
        (ROOT / "assets" / name).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    request = Request(URL, headers={"Accept-Language": "en-US", "User-Agent": "WilliamsHugh-readme"})
    with urlopen(request, timeout=30) as response:
        write_charts(response.read().decode())
