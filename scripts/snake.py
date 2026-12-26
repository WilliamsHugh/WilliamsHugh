"""An animated overlay for the public contribution calendar, in grid coordinates."""

from itertools import groupby

SECONDS = 10
BODY = ("#c0ffec", "#8cf6da", "#67ebd1", "#4dddcd", "#3cd0c5",
        "#30bcbf", "#25adb9", "#219db3", "#1f8ca8")


def plan(active, cols):
    """Pick real active days, then join them with a forward-only grid path."""
    meals = []
    targets = []
    for _, candidates in groupby(sorted(active), key=lambda day: day[0] // 4):
        preferred_row = 5 if len(targets) % 2 else 1
        x, y, _ = max(candidates, key=lambda d: (d[2], -abs(d[1] - preferred_row)))
        targets.append((x, y))
    if not targets:
        return [], []
    path = [(-1, 3)]
    for tx, ty in targets + [(cols, targets[-1][1])]:
        x, y = path[-1]
        turn = x + (tx - x) // 2
        if x == -1:
            turn = max(0, turn)
        path.extend((i, y) for i in range(x + 1, turn + 1))
        sign = 1 if ty > y else -1
        path.extend((turn, j) for j in range(y + sign, ty + sign, sign))
        path.extend((i, ty) for i in range(turn + 1, tx + 1))
        if tx < cols:
            meals.append(len(path) - 1)
    return path, meals


def overlay(active, cols, left, top, pitch, cell):
    path, meals = plan(active, cols)
    if not path:
        return ""
    # The extra steps let the tail clear the last week before the next pass.
    steps = len(path) + len(BODY) + 5
    dt = SECONDS / steps

    def pct(t):
        return f"{t * 100 / steps:.4f}%"

    turns = []
    eyes = []
    for t, (x, y) in enumerate(path):
        dx, dy = (1, 0) if t + 1 == len(path) else (path[t+1][0]-x, path[t+1][1]-y)
        if t == 0 or t == len(path)-1 or (dx, dy) != (x-path[t-1][0], y-path[t-1][1]):
            turns.append(f"{pct(t)}{{transform:translate({x*16}px,{y*16}px)}}")
            eyes.append(f"{pct(t)}{{transform:rotate({dy*90}deg)}}")
    turns.append(f"100%{{transform:translate({cols*16}px,{path[-1][1]*16}px)}}")
    eyes.append("100%{transform:rotate(0deg)}")
    css = [f"""
    .hunt {{display:none}}
    @media (prefers-reduced-motion:no-preference) {{
      .hunt {{display:inline}}
      .segment {{animation: glide {SECONDS}s linear infinite both}}
      .face {{animation: look {SECONDS}s step-end infinite both}}
      .event {{animation: var(--cue) {SECONDS}s linear infinite}}
    }}
    @keyframes glide {{{''.join(turns)}}}
    @keyframes look {{{''.join(eyes)}}}
    """]
    food = []
    for i, t in enumerate(meals):
        x, y = path[t]
        show = 0 if i == 0 else max(meals[i-1], t-14)
        css.append(f"""@keyframes food{i} {{
          0%,{pct(show)}{{opacity:0;transform:scale(.25)}}
          {pct(show+.45)},{pct(t-.6)}{{opacity:1;transform:scale(1)}}
          {pct(t)},100%{{opacity:0;transform:scale(.25)}}
        }}""")
        food.append(f'''<g transform="translate({x*16} {y*16})">
          <g class="event" style="--cue:food{i}">
            <circle r="5.4" fill="#ffb45f" stroke="#402b32" stroke-width="1.4"/>
            <circle cx="-1.4" cy="-1.5" r="1.6" fill="#fff4da"/>
          </g></g>''')
    parts = []
    for i in reversed(range(1, min(len(BODY), 4+len(meals)))):
        size = 13.3 - .44*i
        block = (f'<rect x="{-size/2:.2f}" y="{-size/2:.2f}" width="{size:.2f}" '
                 f'height="{size:.2f}" rx="3.3" fill="{BODY[i]}" stroke="#063645" stroke-width=".8"/>')
        if i >= 4:
            t = meals[i-4]
            css.append(f'@keyframes grow{i} {{0%,{pct(t)}{{opacity:0}} {pct(t+1)},100%{{opacity:1}}}}')
            block = f'<g class="event" style="--cue:grow{i}">{block}</g>'
        parts.append(f'<g class="segment" style="animation-delay:{i*dt:.5f}s">{block}</g>')
    return f'''<style>{''.join(css)}</style>
    <g class="hunt" display="none" aria-hidden="true" transform="translate({left+cell/2:.4f} {top+cell/2:.4f}) scale({pitch/16:.7f})">
      <clipPath id="board"><rect x="-8" y="-8" width="{cols*16}" height="112"/></clipPath>
      <g clip-path="url(#board)">
        {''.join(food)}
        {''.join(parts)}
        <g class="segment">
          <rect x="-7.6" y="-7.6" width="15.2" height="15.2" rx="4.5" fill="{BODY[0]}" stroke="#063645" stroke-width="1.2"/>
          <g class="face" fill="#082238">
            <circle cx="3" cy="-3.4" r="1.8"/><circle cx="3" cy="3.4" r="1.8"/>
          </g>
        </g>
      </g>
    </g>'''
