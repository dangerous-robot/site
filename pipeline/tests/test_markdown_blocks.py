"""Tests for the blank lines the source writer puts around headings and fences."""

from __future__ import annotations

import pytest

from common.markdown_blocks import space_blocks

CROWDED = (
    "Summary line.\n"
    "### Attributes\n"
    "Lead-in:\n"
    "```text\n"
    "a | b\n"
    "\n"
    "\n"
    "# not a heading\n"
    "```\n"
    "(table truncated: more rows on the page)\n"
    "\n"
    "\n"
    "\n"
    "Last line."
)

SPACED = (
    "Summary line.\n"
    "\n"
    "### Attributes\n"
    "\n"
    "Lead-in:\n"
    "\n"
    "```text\n"
    "a | b\n"
    "\n"
    "\n"
    "# not a heading\n"
    "```\n"
    "\n"
    "(table truncated: more rows on the page)\n"
    "\n"
    "Last line."
)


def test_headings_and_fences_get_blank_lines() -> None:
    assert space_blocks(CROWDED) == SPACED


def test_spaced_text_is_unchanged() -> None:
    assert space_blocks(SPACED) == SPACED


@pytest.mark.parametrize("text", ["", "One line.", "Two\nlines.", "- a\n- b\n\nText."])
def test_plain_text_is_unchanged(text: str) -> None:
    assert space_blocks(text) == text


def test_longer_fence_holds_a_shorter_one() -> None:
    text = "````text\n```\nx\n```\n````\nAfter."
    assert space_blocks(text) == "````text\n```\nx\n```\n````\n\nAfter."


def test_source_writer_spaces_blocks(tmp_path) -> None:
    from tests.test_source_bare_links import _written

    _, body = _written(tmp_path, "Text.\n```text\na | b\n```\nMore.")
    assert body.strip() == "Text.\n\n```text\na | b\n```\n\nMore."
