"""Read a fetched page's text, from a PDF as well as from HTML."""

from __future__ import annotations

import asyncio
import io
import logging
import time
from collections.abc import Callable
from typing import Any

import httpx

from ingestor.tools.web_fetch import _MAX_TEXT_LENGTH, extract_page_data

logger = logging.getLogger(__name__)

PDF_MAX_BYTES = 20 * 1024 * 1024
PDF_MAX_PAGES = 60
# A thread cannot be stopped from outside, so the page loop must stop itself:
# one small file of repeated text operators parsed for over two minutes.
PDF_READ_SECONDS = 15
_PDF_MAGIC = b"%PDF-"
# is_pdf_bytes looks no further than this.
_SNIFF_BYTES = 1024
# A server that does not know the type, or that sends every file as a download.
_UNKNOWN_TYPES = ("", "application/octet-stream")
_now = time.monotonic

# pypdf logs a warning for each odd object in a damaged file; the ingest's
# progress output would fill with them.
logging.getLogger("pypdf").setLevel(logging.ERROR)


class PageReadError(Exception):
    """A fetched page that yields no text, with the reason to record."""


class _UnreadablePdf(PageReadError):
    """A body that pypdf cannot parse at all, so it may not be a PDF."""


def is_pdf_bytes(data: bytes) -> bool:
    # Only the very start counts: an HTML page can mention "%PDF-1.7" in its text.
    return data[:_SNIFF_BYTES].lstrip()[: len(_PDF_MAGIC)] == _PDF_MAGIC


def extract_pdf_data(
    data: bytes,
    url: str,
    *,
    max_pages: int = PDF_MAX_PAGES,
    deadline_s: float = PDF_READ_SECONDS,
) -> dict[str, Any]:
    """Text of a PDF, page by page, in the dict shape ``extract_page_data`` returns.

    ``title`` comes from the PDF's metadata when it has one. Pages are read
    in order until one of three limits: ``max_pages`` pages, the page-text
    character cap, or ``deadline_s`` seconds from the start. When a limit
    leaves any page unread or cut, the text ends with a line saying how many
    pages were read in full, of how many. Raises ``PageReadError`` for a
    broken or encrypted file and for one with no text (a scanned,
    image-only PDF).
    """
    started = _now()
    timed_out = False
    # pypdf raises many exception types on damaged input, not only PdfReadError,
    # and a bad file must become a recorded error, never a crashed ingest.
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise PageReadError("PDF is encrypted")
        total = len(reader.pages)
        text = ""
        page_ends: list[int] = []
        for page in reader.pages[:max_pages]:
            if _now() - started >= deadline_s:
                timed_out = True
                break
            page_text = _page_text(page, url)
            if page_text:
                text = f"{text}\n\n{page_text}" if text else page_text
            page_ends.append(len(text))
            if len(text) >= _MAX_TEXT_LENGTH:
                break
        title = _metadata_title(reader)
    except PageReadError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise _UnreadablePdf(f"PDF could not be read ({type(exc).__name__})") from exc
    if not text:
        if timed_out:
            raise PageReadError(f"PDF reading passed the {deadline_s:g} s time limit before any text")
        raise PageReadError("PDF has no text (it may be scanned images)")
    if timed_out:
        logger.info("Stopped reading the PDF at %s after %g s", url, deadline_s)
    text = text[:_MAX_TEXT_LENGTH]
    pages_read = sum(1 for end in page_ends if end <= _MAX_TEXT_LENGTH)
    if pages_read < total:
        text += f"\n\n[PDF text: {pages_read} of {total} pages read]"
    return {
        "title": title,
        "description": None,
        "author": None,
        "published_time": None,
        "text": text,
        "url": url,
    }


def _page_text(page, url: str) -> str:
    try:
        return (page.extract_text() or "").strip()
    except Exception as exc:  # noqa: BLE001
        logger.info("Could not read a page of the PDF at %s: %r", url, exc)
        return ""


def _metadata_title(reader) -> str | None:
    try:
        title = reader.metadata.title if reader.metadata else None
    except Exception:  # noqa: BLE001
        return None
    return title.strip() if isinstance(title, str) and title.strip() else None


async def read_capped(
    resp: httpx.Response,
    limit: int,
    *,
    keep_reading: Callable[[bytes], bool] | None = None,
) -> bytes:
    """The body of a streamed response, refused once it passes ``limit`` bytes.

    ``keep_reading`` sees the first ``_SNIFF_BYTES`` bytes (or the whole body
    when it is shorter); when it returns False the response is closed and
    only the bytes read so far are returned.
    """
    length = resp.headers.get("content-length", "")
    if length.isdigit() and int(length) > limit:
        raise PageReadError(f"file is {int(length) / 1_048_576:.1f} MB, over the {limit / 1_048_576:.0f} MB limit")
    body = bytearray()
    async for chunk in resp.aiter_bytes():
        body += chunk
        if keep_reading is not None and len(body) >= _SNIFF_BYTES:
            if not keep_reading(bytes(body)):
                # Closing now drops the connection instead of draining a body
                # that may run to the size limit.
                await resp.aclose()
                return bytes(body)
            keep_reading = None
        if len(body) > limit:
            raise PageReadError(f"file is over the {limit / 1_048_576:.0f} MB limit")
    return bytes(body)


async def read_page(
    resp: httpx.Response,
    *,
    max_bytes: int | None = None,
    max_pages: int | None = None,
) -> dict[str, Any]:
    """Page data for a successful streamed response: PDF text, or HTML and plain text as before.

    An HTML or ``text/`` page is parsed as before. Any other type is read
    only up to ``max_bytes`` and known as a PDF by ``application/pdf`` or by
    a body that starts with the PDF header; anything else is refused after
    its first bytes, since
    a quote check against such a body would mark every quote missing. With
    no type the body is parsed as HTML, and so is a body that starts with
    the header under no type or ``application/octet-stream`` but that pypdf
    cannot parse. Raises ``PageReadError`` with the reason to record when
    no text comes out.
    """
    max_bytes = PDF_MAX_BYTES if max_bytes is None else max_bytes
    max_pages = PDF_MAX_PAGES if max_pages is None else max_pages
    url = str(resp.url)
    content_type = resp.headers.get("content-type", "").lower()
    mime = content_type.split(";")[0].strip()
    if "html" in mime or mime.startswith("text/"):
        await resp.aread()
        return extract_page_data(resp.text, url)
    # A type that can only be read as a PDF is decided by its first bytes.
    sniff = None if mime in ("", "application/pdf") else is_pdf_bytes
    data = await read_capped(resp, max_bytes, keep_reading=sniff)
    if mime == "application/pdf" or is_pdf_bytes(data):
        try:
            # Parsing a long report takes about a second; other ingests and
            # their archive.org time limits share this event loop.
            return await asyncio.to_thread(extract_pdf_data, data, url, max_pages=max_pages)
        except _UnreadablePdf as exc:
            if mime not in _UNKNOWN_TYPES:
                raise
            page = _html_data(data, resp, url)
            if not page.get("text"):
                raise exc
            return page
    if not mime:
        return _html_data(data, resp, url)
    raise PageReadError(f"unsupported content type {content_type}")


def _html_data(data: bytes, resp: httpx.Response, url: str) -> dict[str, Any]:
    # The body was read in chunks, so resp.text is not set; this decodes as it would.
    return extract_page_data(data.decode(resp.encoding or "utf-8", errors="replace"), url)
