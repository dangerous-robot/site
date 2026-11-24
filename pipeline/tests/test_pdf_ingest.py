"""The ingestor reads a PDF's text and checks key quotes against it.

Every PDF here is built in code (``tests/pdf_fixture.py``); no model or paid call runs.
"""

from __future__ import annotations

import datetime

import httpx
import pytest
import respx
from pydantic_ai import RunContext
from pydantic_ai.models.test import TestModel
from pydantic_ai.usage import RunUsage

from ingestor.agent import IngestorDeps, fetch_failure_reason, requested_page_text, web_fetch
from ingestor.tools import pdf_text
from ingestor.tools.pdf_text import PageReadError, extract_pdf_data
from ingestor.validation import check_quotes
from tests.pdf_fixture import REPORT_PAGES, make_pdf

URL = "https://example.org/report.pdf"
PDF = make_pdf(REPORT_PAGES, title="Example Safety Report")


def _ctx(client: httpx.AsyncClient, url: str = URL) -> RunContext[IngestorDeps]:
    deps = IngestorDeps(
        http_client=client,
        repo_root="/tmp",
        requested_url=url,
        skip_wayback=True,
        today=datetime.date(2026, 11, 23),
    )
    return RunContext(deps=deps, model=TestModel(), usage=RunUsage())


async def _fetch(response: httpx.Response, url: str = URL) -> tuple[dict, IngestorDeps]:
    with respx.mock:
        respx.get(url).mock(return_value=response)
        async with httpx.AsyncClient() as client:
            ctx = _ctx(client, url)
            result = await web_fetch(ctx, url)
    return result, ctx.deps


@pytest.mark.asyncio
async def test_a_pdf_is_stored_with_its_text() -> None:
    result, deps = await _fetch(httpx.Response(200, content=PDF, headers={"content-type": "application/pdf"}))
    assert "error" not in result
    assert result["title"] == "Example Safety Report"
    assert "Long-term Safety C D F" in result["text"]
    assert result["text"].index("Summer 2026") < result["text"].index("Grades by lab")
    assert fetch_failure_reason(deps) is None
    assert "Long-term Safety C D F" in requested_page_text(deps)
    assert deps.final_url == URL


@pytest.mark.asyncio
@pytest.mark.parametrize("headers", [{"content-type": "application/octet-stream"}, {}])
async def test_a_pdf_is_known_by_its_first_bytes_when_the_type_does_not_say(headers) -> None:
    result, deps = await _fetch(httpx.Response(200, content=PDF, headers=headers))
    assert "Overall Grade B C D" in result["text"]
    assert fetch_failure_reason(deps) is None


@pytest.mark.asyncio
async def test_octet_stream_that_is_not_a_pdf_is_still_refused() -> None:
    result, deps = await _fetch(httpx.Response(
        200, content=b"PK\x03\x04 zip bytes", headers={"content-type": "application/octet-stream"},
    ))
    assert "Unsupported content type" in result["error"]
    assert "unsupported content type" in fetch_failure_reason(deps)
    assert deps.fetched_text == {}


@pytest.mark.asyncio
async def test_other_binary_types_are_still_refused() -> None:
    result, deps = await _fetch(httpx.Response(
        200, content=b"\xd0\xcf\x11\xe0", headers={"content-type": "application/msword"},
    ))
    assert "Unsupported content type" in result["error"]
    assert deps.fetched_text == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("with_length", [True, False])
async def test_a_file_over_the_size_limit_is_refused_and_recorded(monkeypatch, with_length) -> None:
    monkeypatch.setattr(pdf_text, "PDF_MAX_BYTES", 100)
    response = httpx.Response(200, content=PDF, headers={"content-type": "application/pdf"})
    if not with_length:
        # A chunked body: no content-length, so only the capped read can stop it.
        response = httpx.Response(200, stream=httpx.ByteStream(PDF), headers={"content-type": "application/pdf"})
        assert "content-length" not in response.headers
    result, deps = await _fetch(response)
    assert "limit" in result["error"]
    assert "limit" in fetch_failure_reason(deps)
    assert deps.fetched_text == {}


def test_a_long_pdf_is_read_to_the_page_limit_with_a_marker() -> None:
    page = extract_pdf_data(PDF, URL, max_pages=1)
    assert "Summer 2026" in page["text"]
    assert "Grades by lab" not in page["text"]
    assert page["text"].endswith("\n\n[PDF text: 1 of 2 pages read]")
    assert "pages read" not in extract_pdf_data(PDF, URL)["text"]


# 80 pages of about 3,000 characters each: the character cap falls inside page 17.
LONG_PDF = make_pdf([[f"Page {i} line {j} " + "x" * 60 for j in range(40)] for i in range(80)])


def test_a_long_report_cut_by_the_character_cap_keeps_its_page_marker(monkeypatch) -> None:
    parsed = []
    original = pdf_text._page_text
    monkeypatch.setattr(pdf_text, "_page_text", lambda page, url: parsed.append(1) or original(page, url))
    text = extract_pdf_data(LONG_PDF, URL)["text"]
    marker = "\n\n[PDF text: 16 of 80 pages read]"
    assert text.endswith(marker)
    assert len(text) == pdf_text._MAX_TEXT_LENGTH + len(marker)
    assert "[truncated]" not in text
    assert "Page 16 line 0" in text
    # Pages after the one the cap cut are not parsed.
    assert len(parsed) == 17


@pytest.mark.asyncio
async def test_the_model_and_the_quote_check_both_see_the_page_marker() -> None:
    result, deps = await _fetch(httpx.Response(200, content=LONG_PDF, headers={"content-type": "application/pdf"}))
    assert result["text"].endswith("[PDF text: 16 of 80 pages read]")
    assert requested_page_text(deps).endswith("[PDF text: 16 of 80 pages read]")


def _ticking_clock(monkeypatch, step: float) -> None:
    ticks = iter(range(1000))
    monkeypatch.setattr(pdf_text, "_now", lambda: next(ticks) * step)


def test_reading_stops_at_the_deadline_with_a_marker(monkeypatch) -> None:
    # Each clock reading is one second later: the second page starts past a 1.5 s budget.
    _ticking_clock(monkeypatch, 1.0)
    text = extract_pdf_data(PDF, URL, deadline_s=1.5)["text"]
    assert "Summer 2026" in text
    assert "Grades by lab" not in text
    assert text.endswith("\n\n[PDF text: 1 of 2 pages read]")


def test_a_deadline_passed_before_any_page_gives_a_time_reason(monkeypatch) -> None:
    _ticking_clock(monkeypatch, 100.0)
    with pytest.raises(PageReadError, match="time limit"):
        extract_pdf_data(PDF, URL, deadline_s=1.5)


def test_the_deadline_defaults_to_fifteen_seconds() -> None:
    assert pdf_text.PDF_READ_SECONDS == 15


@pytest.mark.asyncio
async def test_a_pdf_that_needs_a_password_records_an_error_and_does_not_raise() -> None:
    import io

    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(PDF)))
    writer.encrypt(user_password="secret", owner_password="owner", algorithm="RC4-128")
    out = io.BytesIO()
    writer.write(out)
    result, deps = await _fetch(httpx.Response(200, content=out.getvalue(), headers={"content-type": "application/pdf"}))
    assert result["error"] == "PDF is encrypted"
    assert "PDF is encrypted" in fetch_failure_reason(deps)
    assert deps.fetched_text == {}


def test_pypdf_warnings_stay_out_of_the_progress_output() -> None:
    import logging

    assert logging.getLogger("pypdf").getEffectiveLevel() > logging.WARNING


# Hostile files, checked against the pinned pypdf: each must end as a
# recorded error or a bounded result, never an uncaught exception or a hang.

def _raw_pdf(objs: list[bytes]) -> bytes:
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


_CATALOG = b"<< /Type /Catalog /Pages 2 0 R >>"
_BARE_PAGE = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>"


@pytest.mark.parametrize("body, reason", [
    (_raw_pdf([_CATALOG, b"<< /Type /Pages /Kids [2 0 R 3 0 R] /Count 2 >>", _BARE_PAGE]), "could not be read"),
    (_raw_pdf([_CATALOG, b"<< /Type /Pages /Kids [] /Count 0 >>"]), "no text"),
    (PDF[:200], "could not be read"),
], ids=["page-tree-loop", "zero-pages", "truncated"])
def test_a_hostile_pdf_becomes_a_recorded_error(body, reason) -> None:
    with pytest.raises(PageReadError, match=reason):
        extract_pdf_data(body, URL)


def test_a_page_count_larger_than_the_real_pages_reads_the_real_page() -> None:
    lying = _raw_pdf([
        _CATALOG,
        b"<< /Type /Pages /Kids [4 0 R] /Count 999999999 >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]"
        b" /Resources << /Font << /F1 3 0 R >> >> /Contents 5 0 R >>",
        b"<< /Length 38 >>\nstream\nBT /F1 12 Tf 72 720 Td (Real page) Tj ET\nendstream",
    ])
    assert extract_pdf_data(lying, URL)["text"].startswith("Real page")


def _encrypted(user_password: str, algorithm: str) -> bytes:
    import io

    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(PDF)))
    writer.encrypt(user_password=user_password, owner_password="owner", algorithm=algorithm)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


@pytest.mark.parametrize("algorithm", ["RC4-128", "AES-256"])
def test_a_pdf_encrypted_with_an_empty_password_is_read(algorithm) -> None:
    assert "Overall Grade B C D" in extract_pdf_data(_encrypted("", algorithm), URL)["text"]


def test_an_aes256_pdf_with_a_password_is_recorded_as_encrypted() -> None:
    with pytest.raises(PageReadError, match="PDF is encrypted"):
        extract_pdf_data(_encrypted("secret", "AES-256"), URL)


_CP1252_PAGE = (
    "<html><head><title>Café</title></head>"
    "<body><p>Naïve résumé — café text here.</p></body></html>"
).encode("cp1252")


@pytest.mark.asyncio
@pytest.mark.parametrize("headers", [
    {"content-type": "text/html; charset=windows-1252"},
    {"content-type": "text/html"},
    {},
], ids=["charset", "no-charset", "no-type"])
async def test_a_non_utf8_page_decodes_as_a_plain_get_does(headers) -> None:
    from ingestor.tools.web_fetch import extract_page_data

    with respx.mock:
        respx.get(URL).mock(return_value=httpx.Response(200, content=_CP1252_PAGE, headers=headers))
        async with httpx.AsyncClient() as client:
            expected = extract_page_data((await client.get(URL)).text, URL)["text"]
    result, _deps = await _fetch(httpx.Response(200, content=_CP1252_PAGE, headers=headers))
    assert result["text"] == expected


_HTML_ABOUT_PDF = (
    b"<html><head><title>PDF spec</title></head>"
    b"<body><p>Every file starts with %PDF-1.7 as its header.</p></body></html>"
)


@pytest.mark.asyncio
async def test_a_page_with_no_type_that_mentions_the_pdf_header_is_read_as_html() -> None:
    result, deps = await _fetch(httpx.Response(200, content=_HTML_ABOUT_PDF, headers={}))
    assert "Every file starts with %PDF-1.7" in result["text"]
    assert fetch_failure_reason(deps) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("headers", [{}, {"content-type": "application/octet-stream"}], ids=["no-type", "octet-stream"])
async def test_a_page_that_starts_with_the_header_but_is_no_pdf_is_read_as_text(headers) -> None:
    result, deps = await _fetch(httpx.Response(200, content=b"%PDF- starts every PDF file.", headers=headers))
    assert "starts every PDF file" in result["text"]
    assert fetch_failure_reason(deps) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("content_type", ["application/x-pdf", "binary/octet-stream", "application/force-download"])
async def test_other_pdf_types_are_read_by_their_first_bytes(content_type) -> None:
    result, deps = await _fetch(httpx.Response(200, content=PDF, headers={"content-type": content_type}))
    assert result["title"] == "Example Safety Report"
    assert "Overall Grade B C D" in result["text"]
    assert "Tj" not in result["text"]
    assert fetch_failure_reason(deps) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("content_type", ["binary/octet-stream", "application/force-download", "image/png"])
async def test_other_types_that_are_not_a_pdf_are_refused(content_type) -> None:
    result, deps = await _fetch(httpx.Response(200, content=b"PK\x03\x04 zip bytes", headers={"content-type": content_type}))
    assert "Unsupported content type" in result["error"]
    assert deps.fetched_text == {}


class _CountingStream(httpx.AsyncByteStream):
    """A large body that counts the bytes a reader pulls from it."""

    def __init__(self, first: bytes, chunk: int, total: int) -> None:
        self.first, self.chunk, self.total, self.pulled = first, chunk, total, 0

    async def __aiter__(self):
        sent = 0
        while sent < self.total:
            piece = self.first if sent == 0 else b"\0" * self.chunk
            self.pulled += len(piece)
            sent += len(piece)
            yield piece


@pytest.mark.asyncio
@pytest.mark.parametrize("first_chunk", [b"PK\x03\x04" + b"\0" * 65_532, b"PK"], ids=["large-chunks", "tiny-first-chunk"])
async def test_a_refused_type_is_refused_from_its_first_bytes_without_reading_the_body(first_chunk) -> None:
    stream = _CountingStream(first_chunk, 65_536, 10 * 1024 * 1024)
    result, deps = await _fetch(httpx.Response(200, stream=stream, headers={"content-type": "application/zip"}))
    assert "Unsupported content type" in result["error"]
    assert deps.fetched_text == {}
    assert stream.pulled <= 2 * 65_536


@pytest.mark.asyncio
async def test_a_pdf_sent_in_small_chunks_under_another_type_is_still_read() -> None:
    chunks = [PDF[i:i + 100] for i in range(0, len(PDF), 100)]

    class _Chunked(httpx.AsyncByteStream):
        async def __aiter__(self):
            for piece in chunks:
                yield piece

    result, _deps = await _fetch(httpx.Response(200, stream=_Chunked(), headers={"content-type": "binary/octet-stream"}))
    assert "Overall Grade B C D" in result["text"]


@pytest.mark.asyncio
@pytest.mark.parametrize("body, reason", [
    (b"%PDF-1.7 broken bytes with no objects", "could not be read"),
    (make_pdf([[], []]), "no text"),
], ids=["broken", "no-text"])
async def test_an_unreadable_or_textless_pdf_records_an_error_and_does_not_raise(body, reason) -> None:
    result, deps = await _fetch(httpx.Response(200, content=body, headers={"content-type": "application/pdf"}))
    assert reason in result["error"]
    assert reason in fetch_failure_reason(deps)
    assert deps.fetched_text == {}
    with pytest.raises(PageReadError):
        extract_pdf_data(body, URL)


@pytest.mark.asyncio
async def test_key_quotes_from_the_pdf_text_pass_and_a_made_up_one_fails() -> None:
    _result, deps = await _fetch(httpx.Response(200, content=PDF, headers={"content-type": "application/pdf"}))
    checks = check_quotes(
        [
            "No lab scores above a C in the long-term safety domain.",
            # Spans the page break between the two pages.
            "safety domain. Grades by lab",
            "Lab Alpha earns a perfect grade in every domain.",
        ],
        requested_page_text(deps),
    )
    assert [c.found for c in checks] == [True, True, False]
