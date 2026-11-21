"""Blank lines around the blocks an ingest model writes into a source body.

The model writes a heading or a fenced data table directly under a line of
text. That fails markdownlint in the pre-commit hook (MD022, MD031, and MD012
for a run of blank lines), so the writer spaces the blocks itself.
"""

from __future__ import annotations

import re

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^ {0,3}#{1,6}(\s|$)")


def space_blocks(markdown: str) -> str:
    """Return ``markdown`` with one blank line around each fenced block and
    each heading, and no run of blank lines. Lines inside a fence are
    unchanged, so the result is stable when run again."""
    out: list[str] = []
    fence: str | None = None
    blank_before_next = False

    def separate() -> None:
        if out and out[-1].strip():
            out.append("")

    for line in markdown.split("\n"):
        opener = _FENCE.match(line)
        if fence is not None:
            out.append(line)
            if opener and opener[1].startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
                blank_before_next = True
            continue
        if not line.strip():
            blank_before_next = False
            if out and out[-1].strip():
                out.append("")
            continue
        if blank_before_next or opener or _HEADING.match(line):
            separate()
        blank_before_next = bool(_HEADING.match(line))
        out.append(line)
        if opener:
            fence = opener[1]
            blank_before_next = False
    return "\n".join(out)
