"""Two static figures for the documents, written as plain SVG."""

import numpy as np

PAPER, INK, SOFT, HAIR = "#F3F7F8", "#1F2A44", "#55617A", "#D3DDE1"
MODEL, NUMBER, RULE = "#B8264E", "#A8690A", "#2F6FA8"  # checked for colour blindness and contrast
FONT = "Schibsted Grotesk, Segoe UI, Helvetica, Arial, sans-serif"


def _page(width: int, height: int, title: str, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{title}" font-family="{FONT}">'
        f'<rect width="{width}" height="{height}" fill="{PAPER}"/>' + "".join(body) + "</svg>\n"
    )


def _text(x: float, y: float, text: str, size: int = 13, colour: str = SOFT, **more: str) -> str:
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in more.items())
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{colour}"{extra}>{text}</text>'


def _path(points: list[tuple[float, float]], colour: str) -> str:
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    return (
        f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="2" '
        'stroke-linejoin="round" stroke-linecap="round"/>'
    )


def _dot(x: float, y: float, colour: str) -> str:
    return (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{colour}" stroke="{PAPER}" '
        'stroke-width="2"/>'
    )


def trade_off(
    curves: dict[str, list[tuple[float, float]]],
    marks: dict[str, list[tuple[float, float]]],
    limit: int,
) -> str:
    """Share of pumps caught against false alarms. Up and to the left is better."""
    left, top, right, bottom = 64, 72, 600, 380
    x = lambda v: left + (right - left) * v / limit
    y = lambda v: bottom - (bottom - top) * v
    body = [
        _text(24, 32, "Pumps caught within a minute, by false alarms allowed", 17, INK,
              font_weight="600"),
        _text(24, 52, "Newest dates, never used to build or tune anything. Dots are the thresholds set beforehand"),
    ]  # fmt: skip
    for share in (0, 0.25, 0.5, 0.75, 1):
        body.append(
            f'<line x1="{left}" x2="{right}" y1="{y(share)}" y2="{y(share)}" stroke="{HAIR}"/>'
        )
        body.append(_text(left - 10, y(share) + 4, f"{share:.0%}", text_anchor="end"))
    for value in range(0, limit + 1, 5):
        body.append(_text(x(value), bottom + 20, str(value), text_anchor="middle"))
    body.append(
        _text((left + right) / 2, bottom + 42, "False alarms per 100 ordinary days of one coin",
              text_anchor="middle")
    )  # fmt: skip
    for (label, points), colour in zip(curves.items(), (MODEL, NUMBER, RULE), strict=True):
        inside = [(a, b) for a, b in points if a <= limit]
        steps = [(x(a), y(b)) for a, b in inside]
        body.append(_path(steps, colour))
        body += [_dot(x(a), y(b), colour) for a, b in marks[label]]
        end = steps[-1][1]
        body.append(f'<rect x="{right + 12}" y="{end - 1}" width="14" height="3" fill="{colour}"/>')
        body.append(_text(right + 32, end + 5, label, 13, INK))
    return _page(760, 440, "Pumps caught by false alarms allowed", body)


def small_multiples(panels: list[dict]) -> str:
    """Price around each mistake, one line per panel, each on its own scale."""
    width, height, gap = 236, 150, 24
    columns = 3
    rows = -(-len(panels) // columns)
    body = []
    for i, panel in enumerate(panels):
        ox = 24 + (i % columns) * (width + gap)
        oy = 24 + (i // columns) * (height + 78)
        price = np.asarray(panel["price"])
        low, high = float(price.min()), float(price.max())
        px = lambda k, n=price.size, ox=ox: ox + width * k / (n - 1)
        py = lambda v, lo=low, hi=high, oy=oy: oy + 44 + height * (hi - v) / (hi - lo)
        body.append(_text(ox, oy + 8, panel["title"], 14, INK, font_weight="600"))
        body.append(_text(ox, oy + 27, panel["note"], 12))
        body.append(
            f'<line x1="{ox}" x2="{ox + width}" y1="{oy + 44 + height}" y2="{oy + 44 + height}" '
            f'stroke="{HAIR}"/>'
        )
        body.append(_path([(px(k), py(v)) for k, v in enumerate(price)], RULE))
        body.append(_dot(px(panel["at"]), py(price[panel["at"]]), MODEL))
    return _page(24 * 2 + columns * width + (columns - 1) * gap, 24 + rows * (height + 78), 
                 "Price around five mistakes", body)  # fmt: skip
