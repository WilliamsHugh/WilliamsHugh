"""Small SVG primitives shared by the activity chart and the profile panels."""
from html import escape

WHITE = "#f0f7ff"
BLUE = "#47bdff"
MUTED = "#a6c1de"
LINE = "#34577e"
FILL = "#0a203e"
INK = "#06152b"
MONO = "ui-monospace, 'SFMono-Regular', Consolas, 'Liberation Mono', monospace"


def text(x, y, label, size=16, color=WHITE, anchor="start", bold=False, mono=False, space=0):
    font = MONO if mono else "Arial, sans-serif"
    weight = 700 if bold else 400
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
            f'letter-spacing="{space}">{escape(label)}</text>\n')


def panel(x, y, w, h, cut=12, fill=FILL, stroke=LINE):
    return (f'<path d="M{x+cut} {y}H{x+w}V{y+h-cut}l-{cut} {cut}H{x}V{y+cut}Z" '
            f'fill="{fill}" stroke="{stroke}"/>\n')


def wave_style(lift, peak):
    """Move one grid item at a time, leaving all colors and text intact."""
    return f'''<style>
@media (prefers-reduced-motion:no-preference) {{
  .wave {{animation: wave 10s ease-in-out infinite}}
}}
@keyframes wave {{
  0%, {2*peak}%, 100% {{transform:translateY(0)}}
  {peak}% {{transform:translateY(-{lift}px)}}
}}
</style>'''


def svg(w, h, title, contents):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title">
<title id="title">{escape(title)}</title>
<defs><pattern id="mesh" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" stroke="#1a3b60" stroke-width="0.9" fill="none"/></pattern></defs>
{contents}</svg>
'''
