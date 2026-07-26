"""Pretty terminal UI — panels, tables and rules — zero dependencies.

A small, rich-style toolkit for good-looking terminal output without a
dependency: bordered panels, aligned tables with box-drawing borders, titled
rules, and colored text. Everything is width-aware — it measures the *visible*
width (ignoring ANSI colour codes) so columns line up even when cells are
styled — and it degrades gracefully: colour switches off automatically when the
output isn't a terminal or ``NO_COLOR`` is set.

    from larztui import panel, table, rule, style

    print(rule("Report"))
    print(table(["Name", "Score"], [["Ada", "99"], ["Bob", "5"]]))
    print(panel("All systems go.", title="Status"))
    print(style("done", fg="green", bold=True))
"""

import os
import re
import sys

__all__ = ["style", "panel", "table", "rule", "columns", "visible_width",
           "strip_ansi", "colors_enabled"]

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

_FG = {"black": 30, "red": 31, "green": 32, "yellow": 33, "blue": 34,
       "magenta": 35, "cyan": 36, "white": 37, "grey": 90, "gray": 90}
_BG = {"black": 40, "red": 41, "green": 42, "yellow": 43, "blue": 44,
       "magenta": 45, "cyan": 46, "white": 47}


def colors_enabled(stream=None):
    """True if ANSI colour should be emitted (a TTY and ``NO_COLOR`` unset)."""
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR") is not None:
        return True
    stream = stream or sys.stdout
    return bool(getattr(stream, "isatty", lambda: False)())


def strip_ansi(text):
    """Remove ANSI escape sequences."""
    return _ANSI_RE.sub("", text)


def visible_width(text):
    """The printed width of ``text``, ignoring ANSI colour codes."""
    return len(strip_ansi(text))


def style(text, fg=None, bg=None, bold=False, dim=False, underline=False,
          force=None):
    """Wrap ``text`` in ANSI styling (unless colour is disabled)."""
    on = colors_enabled() if force is None else force
    if not on:
        return text
    codes = []
    if bold:
        codes.append("1")
    if dim:
        codes.append("2")
    if underline:
        codes.append("4")
    if fg in _FG:
        codes.append(str(_FG[fg]))
    if bg in _BG:
        codes.append(str(_BG[bg]))
    if not codes:
        return text
    return "\x1b[%sm%s\x1b[0m" % (";".join(codes), text)


# box-drawing character sets
_BOX = {
    "single": "─│┌┐└┘├┤┬┴┼",
    "double": "═║╔╗╚╝╠╣╦╩╬",
    "rounded": "─│╭╮╰╯├┤┬┴┼",
    "ascii": "-|+++++++++",
}


def _chars(box):
    s = _BOX.get(box, _BOX["single"])
    keys = ["h", "v", "tl", "tr", "bl", "br", "ml", "mr", "mt", "mb", "mx"]
    return dict(zip(keys, s))


def _pad(cell, width, align="left"):
    gap = width - visible_width(cell)
    if gap <= 0:
        return cell
    if align == "right":
        return " " * gap + cell
    if align == "center":
        left = gap // 2
        return " " * left + cell + " " * (gap - left)
    return cell + " " * gap


def rule(title="", width=None, char="─", box="single"):
    """A horizontal rule, optionally with a centered title."""
    width = width or _term_width()
    if not title:
        return char * width
    label = " %s " % title
    side = max(0, width - visible_width(label))
    left = side // 2
    return char * left + label + char * (side - left)


def panel(content, title="", width=None, box="single", padding=1, align="left"):
    """A bordered panel around ``content`` (a string; newlines split lines)."""
    c = _chars(box)
    lines = content.split("\n") if isinstance(content, str) else list(content)
    inner = max([visible_width(l) for l in lines] + [visible_width(title)])
    if width:
        inner = max(inner, width - 2 - padding * 2)
    pad = " " * padding
    total = inner + padding * 2

    if title:
        label = "%s %s " % (c["h"], title)
        top = c["tl"] + label + c["h"] * (total - visible_width(label)) + c["tr"]
    else:
        top = c["tl"] + c["h"] * total + c["tr"]
    out = [top]
    for line in lines:
        out.append(c["v"] + pad + _pad(line, inner, align) + pad + c["v"])
    out.append(c["bl"] + c["h"] * total + c["br"])
    return "\n".join(out)


def table(headers, rows, box="single", aligns=None, header_style=None):
    """An aligned, bordered table. ``aligns`` is a per-column list of
    ``left``/``right``/``center``."""
    headers = [str(h) for h in headers]
    rows = [[str(c) for c in r] for r in rows]
    ncol = len(headers)
    aligns = (aligns or ["left"] * ncol)[:ncol] + ["left"] * max(0, ncol - len(aligns or []))
    widths = [visible_width(headers[i]) for i in range(ncol)]
    for r in rows:
        for i in range(ncol):
            if i < len(r):
                widths[i] = max(widths[i], visible_width(r[i]))
    c = _chars(box)

    def line(left, mid, right):
        return left + mid.join(c["h"] * (w + 2) for w in widths) + right

    def row(cells):
        out = []
        for i in range(ncol):
            cell = cells[i] if i < len(cells) else ""
            out.append(" " + _pad(cell, widths[i], aligns[i]) + " ")
        return c["v"] + c["v"].join(out) + c["v"]

    hdr = [style(h, **header_style) if header_style else h for h in headers]
    parts = [line(c["tl"], c["mt"], c["tr"]),
             row(hdr),
             line(c["ml"], c["mx"], c["mr"])]
    for r in rows:
        parts.append(row(r))
    parts.append(line(c["bl"], c["mb"], c["br"]))
    return "\n".join(parts)


def columns(items, width=None, gap=2):
    """Arrange ``items`` into evenly-spaced columns filling ``width``."""
    items = [str(i) for i in items]
    width = width or _term_width()
    if not items:
        return ""
    col_w = max(visible_width(i) for i in items) + gap
    ncol = max(1, width // col_w)
    rows = []
    for i in range(0, len(items), ncol):
        chunk = items[i:i + ncol]
        rows.append("".join(_pad(cell, col_w) for cell in chunk).rstrip())
    return "\n".join(rows)


def _term_width(default=80):
    try:
        return os.get_terminal_size().columns
    except Exception:
        try:
            return int(os.environ.get("COLUMNS", default))
        except (TypeError, ValueError):
            return default
