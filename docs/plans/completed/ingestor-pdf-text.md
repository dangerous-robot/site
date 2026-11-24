# Ingestor reads PDF text

**Status**: Done; code, tests and docs (2026-11-24). The live check is the paid FLI report ingest under RE-BS (FLI claim sources move to the Summer 2026 index)
**Last updated**: 2026-11-24
**Roadmap**: `docs/v1.0.0-roadmap.md` RE-BW (Ingestor reads PDF text), beta.12, minor
**Decisions**: Brandon, 2026-11-23:
- The library is `pypdf` (BSD license, pure Python).
- The ingestor reads a PDF of at most 20 MB, and at most its first 60 pages. A larger file is refused with a recorded error. A longer file is read to page 60. Reading also stops at the 50,000-character cap on fetched text or after 15 seconds. When a limit stops the read early, the text ends with a line that says how many pages were read in full, of how many.
- A table in a PDF reaches the body through the ingestor's data-table rule (`pipeline/ingestor/instructions.md`, "Data table"). Code does not rebuild tables. Text comes out page by page, in reading order.

## Review history

| Date | Reviewer | What changed |
|---|---|---|
| 2026-11-24 | self-review after the build | Outcome corrected: test-first count, PDF page number of the grade grid, the page-limit line question |
| 2026-11-24 | code review | Time limit, page line after the cap, hyphenated quotes, content-type sniffing, pypdf held at 7.0.1 |

## Problem

`web_fetch` (`pipeline/ingestor/agent.py`) refuses `application/pdf` as an unsupported content type, so a report published only as a PDF never becomes a source. FLI's Summer 2026 report PDF holds the full grade grid as text. An image-only (scanned) PDF stays unread; this plan does not cover it.

## Design

| Point | Choice |
|---|---|
| Where extraction lives | `pipeline/ingestor/tools/pdf_text.py`. `extract_pdf_data` returns the `extract_page_data` dict (`title` from PDF metadata, `text`, `url`, the rest None). `read_page` takes a streamed response and returns PDF text or the HTML parse as before. |
| Detection | HTML and `text/` types are parsed as before. Any other type is a PDF when it is `application/pdf` or the body starts with `%PDF-` (so `application/x-pdf` and `binary/octet-stream` work too); otherwise it is refused as an unsupported content type. A page with no type is parsed as HTML. A body that starts with `%PDF-` under no type or `application/octet-stream` but that pypdf cannot parse is parsed as HTML. |
| Size safety | All three fetchers stream the response. A `content-length` over the limit is refused before the body is read; the read stops once it passes the limit. |
| Bad PDFs | A broken, encrypted or image-only file raises `PageReadError` inside `read_page`; `web_fetch` records it like "page returned no text" and returns an error dict. pypdf's own warnings are set to ERROR level so they stay out of the progress output. |
| Event loop | Parsing runs in `asyncio.to_thread`: 60 pages of the FLI report take about one second, and concurrent ingests share the loop. |
| Time and length | The page loop stops after 15 seconds (`PDF_READ_SECONDS`, checked before each page) and once the text reaches the 50,000-character cap, so later pages are not parsed. The text is cut to the cap and then gets the page line, so the line always shows. One very slow page is not bounded; see `docs/UNSCHEDULED.md` § Pipeline performance & hardening. |
| Quote checks | `record_text` stores the PDF text (title first, as for HTML). `_live_end` in `pipeline/orchestrator/cli.py` and the cached-source recheck in `pipeline/loop/recheck.py` read the page through `read_page`, so a PDF's key quotes are checked like a web page's. A PDF that yields no text leaves the quotes unchecked, with the reason. |
| Extraction mode | Plain. On the FLI report it keeps each grade row on one line (`4 indicators D+ D+ D F F F F F F`), so layout mode is not needed. |
| Unchanged | Wayback: `check_capture` uses HEAD, so a PDF capture checks the same way. A prefetched body (Tavily `raw_content`) is already text. arXiv: `arxiv_affiliation.py` still fetches the HTML page. Schema: `kind: report` covers a PDF; no field is added. |

## Tests (no paid or model call)

- A PDF response is stored with its text and title; the model sees the same text.
- `application/octet-stream` with a `%PDF-` header is read as a PDF; without one it is refused.
- A file over the byte limit is refused and recorded, with and without `content-length`.
- A file over the page limit, the character cap or the time limit ends with the page marker, which the model and the quote check both see.
- A broken PDF and a PDF with no text record an error and do not raise.
- A key quote from the PDF text passes the quote check; a made-up quote fails.
- `application/msword` is still refused.
- `_live_end` (`dr recheck --sources`) and the cached-source recheck check quotes against PDF text.

The test PDFs are built in code by `tests/pdf_fixture.py` (`make_pdf`), from text written for the tests: two pages and one small grade table. No PDF file is committed.

## Outcome

Built 2026-11-24 with `pypdf` 7.0.1 (BSD-3-Clause), held there because 7.1.x was under two weeks old. Tests: `tests/test_pdf_ingest.py`, plus three PDF tests in `tests/test_recheck.py`, which replace one older test. `pdf_text.py` existed before the tests ran, so before the fetchers used it 11 of the 15 new tests failed and 4 passed. The full suite passes.

- `web_fetch`, `_live_end` and the cached-source recheck now stream their GET. Two tests that counted calls to `AsyncClient.get` (`test_terminal_fetch.py`, `test_prefetch.py`) count `AsyncClient.send` instead.
- `_live_end` and the recheck still refuse a type that is not HTML, `text/` or a PDF. The recheck's reason for a PDF with no text is "no page text: ...", not "not an HTML page".
- The ingestor instructions gained one bullet: a PDF row can have its label on the line above, and a heading name can wrap.

FLI check (the real Summer 2026 report, fetched once and read in a scratch folder, not committed): the file is 2.5 MB and 127 pages. Its metadata has no title. The third PDF page (printed page 2) holds the grade grid as text, one row per line after its label, for example `Existential Safety` then `4 indicators D+ D+ D F F F F F F`, at character 3,479. The first 60 pages give about 235,000 characters, so the 50,000-character cap stops the read near page 17, and the text ends with the page line. Three real sentences, one with a line break inside, pass the quote check; a made-up one fails. Parsing 60 pages takes about one second. The heading row comes out one company per line, with "Google DeepMind" and "Alibaba Cloud" wrapped and "xAI DeepSeek" on one line. Layout mode puts the nine names on one line, but gives 370,000 characters for 60 pages and takes 1.5 seconds, so the cap cuts it near page 8. Plain mode stays, since it keeps every grade row in order.
