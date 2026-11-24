"""Fetch a web page and extract structured metadata."""

from __future__ import annotations

import logging
import re
from typing import Any

from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)

_STRIP_TAGS = {"nav", "footer", "script", "style", "header", "aside"}
_MAX_TEXT_LENGTH = 50_000

# HTTP status codes that indicate a permanent/terminal fetch failure.
# Retrying, following redirects, or checking Wayback will not help:
# - 401: auth required (origin wants credentials)
# - 402: payment required (paywall)
# - 403: forbidden (bot block / geo / Cloudflare)
# - 404: resource does not exist at this URL (researcher found a dead link)
# - 451: legally unavailable
TERMINAL_STATUS_CODES = frozenset({401, 402, 403, 404, 451})


class TerminalFetchError(Exception):
    """Raised when a fetch hits a terminal HTTP status (no point retrying).

    Not an httpx.HTTPError subclass on purpose: the ingestor agent's
    ``except httpx.HTTPError`` branch must NOT swallow this. It is allowed
    to propagate out of the agent run so the orchestrator can record a
    skipped source and move on without burning the agent retry budget
    or calling ``wayback_check``.
    """

    def __init__(self, url: str, status_code: int, reason: str) -> None:
        self.url = url
        self.status_code = status_code
        self.reason = reason
        super().__init__(
            f"Terminal fetch failure: {status_code} {reason} for {url}"
        )


def truncate_text(text: str) -> str:
    """Cap page text at ``_MAX_TEXT_LENGTH`` characters with a visible marker.

    Every text the ingestor model sees goes through here, whether fetched
    here or handed over prefetched (Tavily's ``raw_content``): a long arXiv
    page or report overflows the ingestor model's context otherwise.
    """
    if len(text) > _MAX_TEXT_LENGTH:
        return text[:_MAX_TEXT_LENGTH] + "\n[truncated]"
    return text


def extract_page_data(html: str, url: str) -> dict[str, Any]:
    """Parse HTML and extract title, meta, and text content.

    Returns a dict with keys: title, description, author, published_time,
    text, url. A page with a block-built score grid also gets ``grid_text``:
    the same text with each grid row on one line, for the ingestor model.
    ``text`` stays as the page reads, because key quotes are checked against
    it and a quote can span two cells.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Strip noisy elements
    for tag in soup.find_all(_STRIP_TAGS):
        tag.decompose()

    title = _extract_title(soup)
    description = _extract_meta(soup, "description")
    author = _extract_meta(soup, "author")
    published_time = (
        _extract_meta(soup, "article:published_time")
        or _extract_meta(soup, "datePublished")
    )

    data = {
        "title": title,
        "description": description,
        "author": author,
        "published_time": published_time,
        "text": truncate_text(soup.get_text(separator="\n", strip=True)),
        "url": url,
    }
    if _rebuild_score_grids(soup):
        data["grid_text"] = truncate_text(soup.get_text(separator="\n", strip=True))
    return data


# A score grid has at least this many rows of grades or scores, each with a
# label and at least three values.
_GRID_MIN_ROWS = 3
_GRID_MIN_VALUES = 3
_GRID_MAX_CELL_CHARS = 40
# A grade (C+), a number (2.66, 40%), or a "no value" mark, with an optional
# trend arrow. Rows are matched on this, not on shape alone: paragraphs with
# inline tags, stat cards and link lists have the same shape.
_GRID_VALUE = re.compile(r"(?:[A-F][+-]?|N/A|[-\u2013\u2014]|-?\d+(?:[.,]\d+)?%?)(?:\s*[\u25b2\u25bc\u2191\u2193])?")
_ICON_TAGS = frozenset({"svg", "img", "i"})
# A row is a block of cells; these hold running text.
_NOT_A_ROW = frozenset({
    "p", "span", "a", "b", "strong", "em", "i", "li", "dt", "dd", "td", "th", "tr",
    "h1", "h2", "h3", "h4", "h5", "h6",
})


def _row_cells(tag: Tag) -> list[str] | None:
    """The label and value cells of a row-shaped element, or None.

    A row is made of child elements only: text sitting directly in the
    element would be lost when the row is rewritten. An empty icon tag is
    not a cell. Any other empty child is an empty cell and keeps its place:
    dropping it would shift the values after it one column left.
    """
    if tag.name in _NOT_A_ROW:
        return None
    children = tag.find_all(True, recursive=False)
    if len(children) <= _GRID_MIN_VALUES:
        return None
    if any(s.strip() for s in tag.find_all(string=True, recursive=False)):
        return None
    texts = [(child.name, " ".join(child.get_text(" ", strip=True).split())) for child in children]
    cells = [texts[0][1], *(t for name, t in texts[1:] if t or name not in _ICON_TAGS)]
    if len(cells) <= _GRID_MIN_VALUES or any(len(c) > _GRID_MAX_CELL_CHARS for c in cells):
        return None
    return cells


def _rebuild_score_grids(soup: BeautifulSoup) -> bool:
    """Put each row of a block-built score grid on one " | "-joined line; True when one was found.

    Some pages lay a scorecard out with styled blocks, not a ``<table>``.
    ``get_text`` then gives one cell per line, and a cell with an arrow
    beside its grade gives two, so the row and column of a value can no
    longer be read from the text. A ``<table>`` is left as it is.
    """
    grids: dict[tuple[int, int], list[tuple[Tag, list[str]]]] = {}
    for tag in soup.find_all(True):
        cells = _row_cells(tag)
        if cells is None or tag.find_parent("table") is not None:
            continue
        # A grid's rows can sit in sibling groups, so they share a grandparent.
        container = tag.parent.parent or tag.parent
        grids.setdefault((id(container), len(cells)), []).append((tag, cells))
    found = False
    for rows in grids.values():
        # A scored row may miss a value, but not all of them.
        scored = [
            any(cells[1:]) and all(not c or _GRID_VALUE.fullmatch(c) for c in cells[1:])
            for _tag, cells in rows
        ]
        if sum(scored) < _GRID_MIN_ROWS:
            continue
        # The one row of names above the first scored row is the heading row.
        first = scored.index(True)
        for i, (tag, cells) in enumerate(rows):
            if not scored[i] and i != first - 1:
                continue
            tag.clear()
            # An empty label keeps its place, so a heading row lines up with the rows under it.
            tag.append(" | ".join(cells))
            found = True
    return found


def _extract_title(soup: BeautifulSoup) -> str | None:
    """Extract title from OG tag or <title>."""
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        return og_title["content"].strip()
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    return None


def _extract_meta(soup: BeautifulSoup, name: str) -> str | None:
    """Extract a meta tag value by name or property."""
    tag = soup.find("meta", attrs={"name": name})
    if tag and tag.get("content"):
        return tag["content"].strip()
    tag = soup.find("meta", attrs={"property": name})
    if tag and tag.get("content"):
        return tag["content"].strip()
    return None
