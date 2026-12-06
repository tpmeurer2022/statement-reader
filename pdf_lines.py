"""Shared helper: turn a PDF page into visual text lines with word x-positions."""


def page_lines(page, tol: float = 2.0) -> list[tuple[float, list[tuple[float, str]]]]:
    """Group a page's words into lines by y-position.

    Returns [(y, [(x0, word), ...]), ...], top to bottom, words left to right.
    Works on any PyMuPDF version (no table detection involved).
    """
    lines: list[tuple[float, list[tuple[float, str]]]] = []
    for x0, y0, _x1, _y1, text, *_ in sorted(page.get_text("words"), key=lambda w: (w[1], w[0])):
        if lines and abs(lines[-1][0] - y0) <= tol:
            lines[-1][1].append((x0, text))
        else:
            lines.append((y0, [(x0, text)]))
    return [(y, sorted(ws)) for y, ws in lines]
