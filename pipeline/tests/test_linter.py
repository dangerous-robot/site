"""Unit tests for dr lint check functions. No disk I/O — all inputs are fixture dicts."""
from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from analyst.citations import NO_CITATION_FIELDS

from linter.models import LintIssue
from linter.report import format_summary_report
from linter.checks import (
    check_broken_criteria_slug,
    check_broken_source_refs,
    check_duplicate_entity_slugs,
    check_empty_required_strings,
    check_entity_type_dir_mismatch,
    check_future_as_of,
    check_legacy_field_name,
    check_missing_criteria_slug,
    check_missing_required_fields,
    check_missing_seo_title,
    check_orphaned_claims,
    check_own_site_source,
    check_placeholder_website,
    check_published_criterion,
    check_published_review_signoff,
    check_raw_citation_tokens,
    check_refresh_pending_review,
    check_stale_recheck,
    check_unknown_frontmatter_keys,
    check_unsafe_markup,
    check_unreferenced_entities,
    check_unreferenced_sources,
    check_verification_level_pool,
    check_verdict_sidecar_mismatch,
)


def _p(path: str) -> Path:
    return Path(path)


class TestOrphanedClaims:
    def test_valid_entity_ref_no_issue(self):
        claim = _p("research/claims/ecosia/publishes-sustainability-report.md")
        fms = {str(claim): {"entity": "companies/ecosia"}}
        entity_index = {"companies/ecosia"}
        assert check_orphaned_claims([claim], fms, entity_index) == []

    def test_missing_entity_raises_error(self):
        claim = _p("research/claims/missing-co/some-claim.md")
        fms = {str(claim): {"entity": "companies/missing-co"}}
        issues = check_orphaned_claims([claim], fms, set())
        assert len(issues) == 1
        assert issues[0].check_id == "orphaned-claim"
        assert issues[0].severity == "error"

    def test_missing_entity_field_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {}}
        assert check_orphaned_claims([claim], fms, set()) == []


class TestMissingRequiredFields:
    def test_all_required_present_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {
            "title": "T", "entity": "companies/foo", "topics": ["ai-safety"],
            "verdict": "true", "confidence": "high", "as_of": datetime.date.today(),
            "sources": [],
        }}
        assert check_missing_required_fields([claim], fms) == []

    def test_missing_verdict_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"title": "T", "entity": "companies/foo", "topics": ["ai-safety"],
                             "confidence": "high", "as_of": datetime.date.today(), "sources": []}}
        issues = check_missing_required_fields([claim], fms)
        assert any(i.check_id == "missing-required-field" and "verdict" in i.message for i in issues)


class TestPublishedCriterion:
    def test_draft_without_criterion_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "draft"}}
        assert check_published_criterion([claim], fms) == []

    def test_published_with_criterion_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published", "criteria_slug": "renewable-energy-hosting"}}
        assert check_published_criterion([claim], fms) == []

    def test_published_without_criterion_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published"}}
        issues = check_published_criterion([claim], fms)
        assert len(issues) == 1
        assert issues[0].check_id == "published-without-criterion"
        assert issues[0].severity == "error"

    def test_published_with_empty_criterion_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published", "criteria_slug": "   "}}
        issues = check_published_criterion([claim], fms)
        assert len(issues) == 1
        assert issues[0].check_id == "published-without-criterion"

    def test_archived_status_not_checked(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "archived"}}
        assert check_published_criterion([claim], fms) == []


class TestPublishedReviewSignoff:
    def test_draft_with_no_sidecar_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "draft"}}
        sidecars = {str(claim): None}
        assert check_published_review_signoff([claim], fms, sidecars) == []

    def test_published_with_reviewed_at_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published"}}
        sidecars = {str(claim): {"human_review": {"reviewed_at": datetime.date.today()}}}
        assert check_published_review_signoff([claim], fms, sidecars) == []

    def test_published_without_sidecar_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published"}}
        sidecars = {str(claim): None}
        issues = check_published_review_signoff([claim], fms, sidecars)
        assert len(issues) == 1
        assert issues[0].check_id == "published-without-review"
        assert issues[0].severity == "error"
        assert "no audit sidecar" in issues[0].message

    def test_published_with_null_reviewed_at_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published"}}
        sidecars = {str(claim): {"human_review": {"reviewed_at": None}}}
        issues = check_published_review_signoff([claim], fms, sidecars)
        assert len(issues) == 1
        assert issues[0].check_id == "published-without-review"
        assert issues[0].severity == "error"
        assert "human_review.reviewed_at" in issues[0].message

    def test_published_with_missing_human_review_block_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published"}}
        sidecars = {str(claim): {"schema_version": 1}}
        issues = check_published_review_signoff([claim], fms, sidecars)
        assert len(issues) == 1
        assert issues[0].check_id == "published-without-review"
        assert issues[0].severity == "error"

    def test_archived_published_status_not_checked(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "archived"}}
        sidecars = {str(claim): None}
        assert check_published_review_signoff([claim], fms, sidecars) == []


class TestEmptyRequiredStrings:
    def test_empty_title_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"title": "   ", "entity": "companies/foo", "verdict": "true",
                             "topics": ["ai-safety"], "confidence": "high"}}
        issues = check_empty_required_strings([claim], fms, [], {})
        assert any(i.check_id == "empty-required-string" and "title" in i.message for i in issues)

    def test_empty_entity_description_raises_error(self):
        entity = _p("research/entities/companies/foo.md")
        efms = {str(entity): {"name": "Foo", "description": ""}}
        issues = check_empty_required_strings([], {}, [entity], efms)
        assert any(i.check_id == "empty-required-string" and "description" in i.message for i in issues)


class TestBrokenCriteriaSlug:
    def test_valid_slug_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"criteria_slug": "publishes-sustainability-report"}}
        assert check_broken_criteria_slug([claim], fms, {"publishes-sustainability-report"}) == []

    def test_unknown_slug_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"criteria_slug": "nonexistent-slug"}}
        issues = check_broken_criteria_slug([claim], fms, {"other-slug"})
        assert len(issues) == 1
        assert issues[0].check_id == "broken-criteria-slug"

    def test_absent_slug_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {}}
        assert check_broken_criteria_slug([claim], fms, set()) == []


class TestBrokenSourceRefs:
    def test_valid_source_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"sources": ["2025/some-source"]}}
        assert check_broken_source_refs([claim], fms, {"2025/some-source"}) == []

    def test_missing_source_raises_error(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"sources": ["2025/nonexistent"]}}
        issues = check_broken_source_refs([claim], fms, set())
        assert len(issues) == 1
        assert issues[0].check_id == "broken-source-ref"


class TestDuplicateEntitySlugs:
    def test_no_duplicates_no_issue(self):
        files = [_p("research/entities/companies/foo.md"), _p("research/entities/products/bar.md")]
        assert check_duplicate_entity_slugs(files) == []

    def test_same_slug_across_types_allowed(self):
        files = [_p("research/entities/companies/greenpt.md"), _p("research/entities/products/greenpt.md")]
        assert check_duplicate_entity_slugs(files) == []

    def test_same_slug_within_type_raises_error(self):
        files = [_p("research/entities/companies/foo.md"), _p("research/entities/companies/foo.md")]
        issues = check_duplicate_entity_slugs(files)
        assert len(issues) == 1
        assert issues[0].check_id == "duplicate-entity-slug"


class TestPlaceholderWebsite:
    def test_login_url_raises_warning(self):
        entity = _p("research/entities/companies/foo.md")
        efms = {str(entity): {"website": "https://www.foo.ai/login"}}
        issues = check_placeholder_website([entity], efms)
        assert len(issues) == 1
        assert issues[0].check_id == "placeholder-website"

    def test_real_url_no_issue(self):
        entity = _p("research/entities/companies/foo.md")
        efms = {str(entity): {"website": "https://www.foo.ai"}}
        assert check_placeholder_website([entity], efms) == []


class TestLegacyFieldName:
    def test_standard_slug_raises_warning(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"standard_slug": "some-slug"}}
        issues = check_legacy_field_name([claim], fms)
        assert len(issues) == 1
        assert issues[0].check_id == "legacy-field-name"

    def test_criteria_slug_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"criteria_slug": "some-slug"}}
        assert check_legacy_field_name([claim], fms) == []


class TestMissingCriteriaSlug:
    def test_missing_slug_raises_info(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {}}
        issues = check_missing_criteria_slug([claim], fms)
        assert len(issues) == 1
        assert issues[0].severity == "info"

    def test_present_slug_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"criteria_slug": "some-slug"}}
        assert check_missing_criteria_slug([claim], fms) == []


class TestMissingSeoTitle:
    def test_published_without_seo_title_raises_info(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published"}}
        issues = check_missing_seo_title([claim], fms)
        assert len(issues) == 1
        assert issues[0].severity == "info"
        assert issues[0].check_id == "missing-seo-title"

    def test_published_with_seo_title_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "published", "seo_title": "Short title"}}
        assert check_missing_seo_title([claim], fms) == []

    def test_draft_without_seo_title_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"status": "draft"}}
        assert check_missing_seo_title([claim], fms) == []


class TestStaleRecheck:
    def test_past_due_raises_info(self):
        claim = _p("research/claims/foo/bar.md")
        past = datetime.date(2020, 1, 1)
        fms = {str(claim): {"next_recheck_due": past}}
        issues = check_stale_recheck([claim], fms, datetime.date.today())
        assert len(issues) == 1
        assert issues[0].check_id == "stale-recheck"

    def test_future_due_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        future = datetime.date(2099, 1, 1)
        fms = {str(claim): {"next_recheck_due": future}}
        assert check_stale_recheck([claim], fms, datetime.date.today()) == []


class TestFutureAsOf:
    def test_future_as_of_raises_info(self):
        claim = _p("research/claims/foo/bar.md")
        future = datetime.date(2099, 1, 1)
        fms = {str(claim): {"as_of": future}}
        issues = check_future_as_of([claim], fms, datetime.date.today())
        assert len(issues) == 1
        assert issues[0].check_id == "future-as-of"

    def test_past_as_of_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        past = datetime.date(2020, 1, 1)
        fms = {str(claim): {"as_of": past}}
        assert check_future_as_of([claim], fms, datetime.date.today()) == []


class TestEntityTypeDirMismatch:
    def test_type_matches_dir_no_issue(self):
        entity = _p("research/entities/companies/foo.md")
        efms = {str(entity): {"type": "company"}}
        assert check_entity_type_dir_mismatch([entity], efms) == []

    def test_type_mismatches_dir_raises_warning(self):
        entity = _p("research/entities/companies/foo.md")
        efms = {str(entity): {"type": "product"}}
        issues = check_entity_type_dir_mismatch([entity], efms)
        assert len(issues) == 1
        assert issues[0].check_id == "entity-type-dir-mismatch"


class TestUnknownFrontmatterKeys:
    def test_canonical_keys_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"title": "T", "entity": "companies/foo", "criteria_slug": "x"}}
        assert check_unknown_frontmatter_keys([claim], fms, [], {}) == []

    def test_corrections_key_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"title": "T", "corrections": [{"date": "2026-10-01", "summary": "s"}]}}
        assert check_unknown_frontmatter_keys([claim], fms, [], {}) == []

    def test_unknown_key_raises_warning(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"title": "T", "extra_field": "value"}}
        issues = check_unknown_frontmatter_keys([claim], fms, [], {})
        assert any(i.check_id == "unknown-frontmatter-key" and "extra_field" in i.message for i in issues)


class TestUnreferencedSources:
    def test_all_sources_referenced_no_issue(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"sources": ["2025/foo"]}}
        src = _p("research/sources/2025/foo.md")
        assert check_unreferenced_sources([claim], fms, {"2025/foo": src}) == []

    def test_unreferenced_source_warns(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {"sources": ["2025/foo"]}}
        src_used = _p("research/sources/2025/foo.md")
        src_orphan = _p("research/sources/2025/orphan.md")
        issues = check_unreferenced_sources(
            [claim], fms, {"2025/foo": src_used, "2025/orphan": src_orphan}
        )
        assert len(issues) == 1
        assert issues[0].check_id == "unreferenced-source"
        assert issues[0].severity == "warning"
        assert "2025/orphan" in issues[0].message

    def test_no_claims_all_sources_flagged(self):
        src = _p("research/sources/2025/foo.md")
        issues = check_unreferenced_sources([], {}, {"2025/foo": src})
        assert len(issues) == 1
        assert issues[0].check_id == "unreferenced-source"

    def test_sources_list_not_present_treats_as_empty(self):
        claim = _p("research/claims/foo/bar.md")
        fms = {str(claim): {}}  # no sources key
        src = _p("research/sources/2025/foo.md")
        issues = check_unreferenced_sources([claim], fms, {"2025/foo": src})
        assert len(issues) == 1


class TestOwnSiteSource:
    """A stored source on the site's own hosts is an error (the 2026-11-07 recheck
    ingested the live page of the claim it was rechecking)."""

    SRC = _p("research/sources/2026/self.md")

    def _issues(self, url: str | None) -> list[LintIssue]:
        fm = {"url": url} if url is not None else {}
        return check_own_site_source({"2026/self": self.SRC}, {"2026/self": fm})

    @pytest.mark.parametrize("url", [
        "https://dangerousrobot.org/research/claims/subjects/x/y/",
        "https://www.dangerousrobot.org/about/",
        "http://beta.dangerousrobot.org/post",
    ])
    def test_own_host_is_an_error(self, url: str) -> None:
        issues = self._issues(url)
        assert len(issues) == 1
        assert issues[0].check_id == "own-site-source"
        assert issues[0].severity == "error"
        assert "2026/self" in issues[0].message

    @pytest.mark.parametrize("url", [
        "https://futureoflife.org/ai-safety-index-summer-2026/",
        "https://notdangerousrobot.org/page",
        "https://example.com/dangerousrobot.org",
        # The parent's site is the first-party source for claims about it.
        "https://treadlightly.ai/pricing/",
        "",
    ])
    def test_other_hosts_pass(self, url: str) -> None:
        assert self._issues(url) == []

    def test_source_without_url_passes(self) -> None:
        assert self._issues(None) == []


class TestUnreferencedSourcesCitedByPages:
    """A source cited only by an editorial page (src/content/resources) is in use."""

    SRC = _p("research/sources/2025/foo.md")

    def _page(self, root: Path, text: str) -> None:
        pages = root / "src" / "content" / "resources"
        pages.mkdir(parents=True, exist_ok=True)
        (pages / "matrix.md").write_text(text, encoding="utf-8")

    def test_source_cited_only_by_a_page_does_not_warn(self, tmp_path):
        self._page(tmp_path, (
            "---\ntitle: M\ndata:\n  products:\n    - key: a\n      summary:\n"
            "        notes:\n          text: T\n          sources: [/research/sources/2025/foo]\n"
            "---\nBody.\n"
        ))
        assert check_unreferenced_sources([], {}, {"2025/foo": self.SRC}, repo_root=tmp_path) == []

    def test_uncited_source_still_warns(self, tmp_path):
        self._page(tmp_path, "---\ntitle: M\nsources: [/research/sources/2025/foo]\n---\n")
        orphan = _p("research/sources/2025/orphan.md")
        issues = check_unreferenced_sources(
            [], {}, {"2025/foo": self.SRC, "2025/orphan": orphan}, repo_root=tmp_path,
        )
        assert [i.check_id for i in issues] == ["unreferenced-source"]
        assert "2025/orphan" in issues[0].message

    def test_a_path_in_the_page_body_does_not_count(self, tmp_path):
        self._page(tmp_path, "---\ntitle: M\n---\nSee /research/sources/2025/foo.\n")
        issues = check_unreferenced_sources([], {}, {"2025/foo": self.SRC}, repo_root=tmp_path)
        assert len(issues) == 1

    def test_no_resources_directory_runs_without_error(self, tmp_path):
        issues = check_unreferenced_sources([], {}, {"2025/foo": self.SRC}, repo_root=tmp_path)
        assert len(issues) == 1


def test_runner_counts_sources_cited_by_pages(tmp_path):
    from linter.runner import run_all_checks

    src_dir = tmp_path / "research" / "sources" / "2025"
    src_dir.mkdir(parents=True)
    for slug in ("foo", "orphan"):
        (src_dir / f"{slug}.md").write_text("---\ntitle: T\n---\n", encoding="utf-8")
    pages = tmp_path / "src" / "content" / "resources"
    pages.mkdir(parents=True)
    (pages / "m.md").write_text("---\nsources: [/research/sources/2025/foo]\n---\n", encoding="utf-8")

    issues, _ = run_all_checks(tmp_path)

    unreferenced = [i.message for i in issues if i.check_id == "unreferenced-source"]
    assert len(unreferenced) == 1 and "2025/orphan" in unreferenced[0]


class TestUnreferencedEntities:
    def test_all_entities_referenced_no_issue(self):
        claim = _p("research/claims/ecosia/some-claim.md")
        fms = {str(claim): {"entity": "companies/ecosia"}}
        ent = _p("research/entities/companies/ecosia.md")
        assert check_unreferenced_entities([claim], fms, {"companies/ecosia": ent}) == []

    def test_unreferenced_entity_info(self):
        claim = _p("research/claims/ecosia/some-claim.md")
        fms = {str(claim): {"entity": "companies/ecosia"}}
        ent_used = _p("research/entities/companies/ecosia.md")
        ent_orphan = _p("research/entities/companies/ghost-corp.md")
        issues = check_unreferenced_entities(
            [claim], fms, {"companies/ecosia": ent_used, "companies/ghost-corp": ent_orphan}
        )
        assert len(issues) == 1
        assert issues[0].check_id == "unreferenced-entity"
        assert issues[0].severity == "info"
        assert "ghost-corp" in issues[0].message

    def test_no_claims_all_entities_flagged(self):
        ent = _p("research/entities/companies/foo.md")
        issues = check_unreferenced_entities([], {}, {"companies/foo": ent})
        assert len(issues) == 1


class TestFormatSummaryReport:
    def _issue(self, check_id, severity):
        return LintIssue(path="some/path.md", check_id=check_id, severity=severity, message="msg")

    def test_empty_issues_shows_zero_counts(self):
        report = format_summary_report([], files_checked=10)
        assert "10 files checked" in report
        assert "0 errors" in report
        assert "0 warnings" in report

    def test_check_ids_appear_with_counts(self):
        issues = [self._issue("unreferenced-source", "warning")] * 3
        report = format_summary_report(issues, files_checked=5)
        assert "unreferenced-source" in report
        assert "3" in report
        assert "warning" in report

    def test_sorted_by_severity_then_count(self):
        issues = (
            [self._issue("minor-info", "info")] * 2
            + [self._issue("big-error", "error")]
            + [self._issue("small-warning", "warning")]
        )
        report = format_summary_report(issues, files_checked=10)
        error_pos = report.index("big-error")
        warning_pos = report.index("small-warning")
        info_pos = report.index("minor-info")
        assert error_pos < warning_pos < info_pos


class TestRawCitationTokens:
    CLAIM = _p("research/claims/foo/bar.md")

    def _check(self, body: str = "", **fm):
        return check_raw_citation_tokens(
            [self.CLAIM], {str(self.CLAIM): fm}, {str(self.CLAIM): body}
        )

    def test_raw_citation_token_is_error(self):
        issues = self._check("Renewable hosting is unconfirmed【2026/631793】.")
        assert len(issues) == 1
        assert issues[0].check_id == "raw-citation-token"
        assert issues[0].severity == "error"
        assert "【2026/631793】" in issues[0].message

    @pytest.mark.parametrize("body", [
        "Brave says so (Source 1).",
        "Brave says so (Source 2).",
        "AWS reports it (Sources 4, 8).",
        "As sources 2 and 4 show, it is unclear.",
    ])
    def test_numbered_source_reference_is_error(self, body):
        issues = self._check(body)
        assert len(issues) == 1
        assert issues[0].check_id == "numbered-source-reference"
        assert issues[0].severity == "error"

    @pytest.mark.parametrize("field", NO_CITATION_FIELDS)
    def test_numbered_source_reference_in_short_field(self, field):
        issues = self._check("Clean body.", **{field: "Only Source 2 is first-party."})
        assert [i.check_id for i in issues] == ["numbered-source-reference"]
        assert field in issues[0].message

    def test_clean_body_no_issue(self):
        body = "Brave cites *AWS Cloud Sustainability* for its hosting."
        assert self._check(body, takeaway="No public evidence.") == []

    def test_open_source_3d_no_issue(self):
        assert self._check("An open Source 3D printer, mentioned by the source 2 weeks ago.") == []


class TestVerificationLevelPool:
    CLAIM = _p("research/claims/foo/bar.md")
    SOURCES = {
        "2026/brave-home": {"independence": "first-party", "kind": "blog"},
        "2026/brave-transparency": {"independence": "first-party", "kind": "report"},
        "2026/aws-report": {"independence": "independent"},
        "2026/press": {"independence": "independent"},
    }

    def _check(self, level, sources, overrides=None):
        fm = {"verification_level": level, "sources": sources}
        if overrides is not None:
            fm["source_overrides"] = overrides
        return check_verification_level_pool(
            [self.CLAIM], {str(self.CLAIM): fm}, self.SOURCES
        )

    def test_level_claims_independent_with_none_in_pool(self):
        issues = self._check(
            "independently-verified", ["2026/brave-home", "2026/brave-transparency"]
        )
        assert len(issues) == 1
        assert issues[0].check_id == "verification-level-pool-mismatch"
        assert issues[0].severity == "warning"

    def test_one_independent_source_supports_independently_verified(self):
        assert self._check(
            "independently-verified", ["2026/brave-home", "2026/aws-report"]
        ) == []

    def test_override_removes_only_independent_source(self):
        overrides = [{
            "source": "2026/aws-report", "independence": "first-party", "reason": "r",
        }]
        issues = self._check(
            "independently-verified", ["2026/brave-home", "2026/aws-report"], overrides
        )
        assert [i.check_id for i in issues] == ["verification-level-pool-mismatch"]

    def test_override_can_supply_independent_source(self):
        overrides = [{
            "source": "2026/brave-home", "independence": "independent", "reason": "r",
        }]
        assert self._check(
            "independently-verified", ["2026/brave-home"], overrides
        ) == []

    def test_multiply_verified_with_one_independent_warns(self):
        issues = self._check(
            "multiply-verified", ["2026/brave-home", "2026/aws-report"]
        )
        assert [i.check_id for i in issues] == ["verification-level-pool-mismatch"]

    def test_multiply_verified_with_two_independent_no_issue(self):
        assert self._check(
            "multiply-verified", ["2026/aws-report", "2026/press"]
        ) == []

    def test_claimed_not_checked(self):
        assert self._check("claimed", ["2026/brave-home"]) == []

    def test_self_reported_needs_a_first_party_report(self):
        issues = self._check("self-reported", ["2026/brave-home"])
        assert [i.check_id for i in issues] == ["verification-level-pool-mismatch"]
        assert "self-reported" in issues[0].message
        assert self._check("self-reported", ["2026/brave-home", "2026/brave-transparency"]) == []

    def test_self_reported_with_an_independent_source_not_flagged(self):
        # The pool supports more than self-reported; the check only flags overstatement.
        assert self._check("self-reported", ["2026/aws-report"]) == []

    def test_self_reported_report_overridden_to_unknown_warns(self):
        overrides = [{
            "source": "2026/brave-transparency", "independence": "unknown", "reason": "Off-entity: x",
        }]
        issues = self._check("self-reported", ["2026/brave-transparency"], overrides)
        assert [i.check_id for i in issues] == ["verification-level-pool-mismatch"]

    def test_repeated_ref_counts_each_time_like_the_site(self):
        # countSourcesByIndependence in src/lib/sourceQuality.ts counts every ref.
        assert self._check("multiply-verified", ["2026/aws-report", "2026/aws-report"]) == []

    def test_partially_verified_needs_one_independent(self):
        issues = self._check("partially-verified", ["2026/brave-home"])
        assert [i.check_id for i in issues] == ["verification-level-pool-mismatch"]
        assert self._check(
            "partially-verified", ["2026/brave-home", "2026/aws-report"]
        ) == []

    def test_override_without_independence_keeps_source_label(self):
        overrides = [{"source": "2026/aws-report", "reason": "a note only"}]
        assert self._check(
            "independently-verified", ["2026/aws-report"], overrides
        ) == []

    def test_uses_the_shared_counting_rule(self, monkeypatch):
        import linter.checks as checks

        calls = []
        real = checks.effective_independence

        def _spy(*args):
            calls.append(args)
            return real(*args)

        monkeypatch.setattr(checks, "effective_independence", _spy)
        self._check("independently-verified", ["2026/aws-report"])
        assert len(calls) == 1


def _sidecar(analyst_verdict: str | None = "unverified", override: dict | None = None, refresh: dict | None = None) -> dict:
    data: dict = {
        "audit": None if analyst_verdict is None else {"analyst_verdict": analyst_verdict},
        "human_review": {"reviewed_at": "2026-10-04", "verdict_override": override},
    }
    if refresh is not None:
        data["refresh"] = refresh
    return data


class TestVerdictSidecarMismatch:
    claim = _p("research/claims/brave/renewable-energy-hosting.md")

    def _issues(self, fm: dict, sidecar: dict | None):
        return check_verdict_sidecar_mismatch([self.claim], {str(self.claim): fm}, {str(self.claim): sidecar})

    def test_published_mismatch_without_override_is_error(self):
        issues = self._issues({"status": "published", "verdict": "false"}, _sidecar("unverified"))
        assert len(issues) == 1
        assert issues[0].check_id == "verdict-sidecar-mismatch"
        assert issues[0].severity == "error"
        assert "dr recheck --claim" in issues[0].hint and "dr review" in issues[0].hint

    def test_matching_override_accepted(self):
        override = {"from": "unverified", "to": "false"}
        assert self._issues({"status": "published", "verdict": "false"}, _sidecar("unverified", override)) == []

    def test_stale_override_still_flagged(self):
        override = {"from": "unverified", "to": "mixed"}
        assert len(self._issues({"status": "published", "verdict": "false"}, _sidecar("unverified", override))) == 1

    def test_matching_verdict_no_issue(self):
        assert self._issues({"status": "published", "verdict": "unverified"}, _sidecar("unverified")) == []

    def test_null_audit_no_issue(self):
        assert self._issues({"status": "published", "verdict": "false"}, _sidecar(None)) == []

    def test_no_sidecar_no_issue(self):
        assert self._issues({"status": "published", "verdict": "false"}, None) == []

    def test_unpublished_no_issue(self):
        assert self._issues({"status": "draft", "verdict": "false"}, _sidecar("unverified")) == []


class TestRefreshPendingReview:
    claim = _p("research/claims/brave/renewable-energy-hosting.md")
    refresh = {"previous": {"status": "published", "verdict": "false", "reviewed_at": "2026-05-11"}}

    def _issues(self, fm: dict, sidecar: dict | None):
        return check_refresh_pending_review([self.claim], {str(self.claim): fm}, {str(self.claim): sidecar})

    def test_unapproved_refresh_warns_with_previous_state(self):
        issues = self._issues({"status": "draft"}, _sidecar(refresh=self.refresh))
        assert len(issues) == 1
        assert issues[0].check_id == "refresh-pending-review"
        assert issues[0].severity == "warning"
        assert "false" in issues[0].message and "2026-05-11" in issues[0].message


    def test_published_claim_no_issue(self):
        assert self._issues({"status": "published"}, _sidecar(refresh=self.refresh)) == []

    def test_no_refresh_block_no_issue(self):
        assert self._issues({"status": "draft"}, _sidecar()) == []
        assert self._issues({"status": "draft"}, None) == []


def test_runner_reads_draft_sidecars_for_refresh_check(tmp_path):
    import yaml

    from linter.runner import run_all_checks

    claim_dir = tmp_path / "research" / "claims" / "brave"
    claim_dir.mkdir(parents=True)
    (claim_dir / "c.md").write_text("---\ntitle: T\nstatus: draft\n---\nBody.\n", encoding="utf-8")
    (claim_dir / "c.audit.yaml").write_text(
        yaml.safe_dump({"refresh": {"previous": {"status": "published", "verdict": "false"}}}),
        encoding="utf-8",
    )

    issues, _ = run_all_checks(tmp_path)

    assert any(i.check_id == "refresh-pending-review" for i in issues)


def test_a_consulted_source_with_no_file_raises_no_lint_issue(tmp_path):
    """A sidecar entry marked ``written: false`` names an id with no file under
    research/sources/; lint must not treat that id as a broken reference."""
    import yaml

    from linter.runner import run_all_checks

    claim_dir = tmp_path / "research" / "claims" / "brave"
    claim_dir.mkdir(parents=True)
    (claim_dir / "c.md").write_text("---\ntitle: T\nstatus: draft\n---\nBody.\n", encoding="utf-8")
    sidecar = {"sources_consulted": [
        {"id": "2026/never-written", "url": "https://example.org/x", "title": "X", "ingested": True, "written": False},
    ]}
    (claim_dir / "c.audit.yaml").write_text(yaml.safe_dump(sidecar), encoding="utf-8")

    issues, _ = run_all_checks(tmp_path)

    assert issues, "control: the bare claim draws other issues, so the run reached the claim"
    assert not [i for i in issues if "never-written" in i.message or "sources_consulted" in i.message]


class TestUnsafeMarkup:
    CLAIM = _p("research/claims/acme/some-claim.md")
    ENTITY = _p("research/entities/companies/acme.md")
    SOURCE = _p("research/sources/2026/acme-page.md")

    def _check(self, *, claim_fm=None, claim_body="", sidecar=None,
               entity_fm=None, entity_body="", source_fm=None, source_body=""):
        return check_unsafe_markup(
            [self.CLAIM], {str(self.CLAIM): claim_fm or {}}, {str(self.CLAIM): claim_body},
            {str(self.CLAIM): sidecar},
            [self.ENTITY], {str(self.ENTITY): entity_fm or {}}, {str(self.ENTITY): entity_body},
            [self.SOURCE], {str(self.SOURCE): source_fm or {}}, {str(self.SOURCE): source_body},
        )

    @pytest.mark.parametrize("body", [
        "Acme says <img src=x onerror=alert(1)> here.",
        "<script>alert(1)</script>",
        "Read [more](javascript:alert(1)) about it.",
        "Read [more](javascript&#58;alert(1)) about it.",
        "![logo](data:text/html,x)",
        "[acme]: javascript:alert(1)",
    ])
    def test_hostile_claim_body_is_error(self, body):
        issues = self._check(claim_body=body)
        assert issues, body
        assert {i.check_id for i in issues} == {"unsafe-markup"}
        assert {i.severity for i in issues} == {"error"}
        assert all(str(self.CLAIM) == i.path for i in issues)

    def test_names_the_frontmatter_field(self):
        issues = self._check(
            claim_fm={"title": "Acme </script><x>"},
            entity_fm={"name": "Acme <b>Inc</b>"},
            source_fm={"key_quotes": ["fine", "<svg onload=alert(1)>"]},
        )
        fields = sorted(i.message.split(" has ")[0] for i in issues)
        assert fields == ["key_quotes", "name", "title"]

    def test_non_http_url_fields_are_errors(self):
        issues = self._check(
            entity_fm={"website": "javascript:alert(1)"},
            source_fm={"url": "ftp://example.org/x", "archived_url": "https://web.archive.org/x"},
            sidecar={"sources_consulted": [{"id": "x", "url": "data:text/html,x"}]},
        )
        assert sorted(i.message.split(" has ")[0] for i in issues) == [
            "sources_consulted.url", "url", "website",
        ]

    def test_control_plain_research_passes(self):
        issues = self._check(
            claim_fm={"title": "Acme runs on 100% renewable power, a < b", "takeaway": "x"},
            claim_body=(
                "Acme *says* 1 < 2 and 3 > 2. See [the report](https://example.org/r) "
                "and [mail](mailto:a@example.org) and [a page](/research/claims).\n\n"
                "> quoted text\n\n[ref]: https://example.org/ref\n\n"
                "A footnote[^1] and a query ?online=1 and one = 1.\n\n[^1]: Source: Reuters\n"
            ),
            sidecar={"sources_consulted": [{"id": "x", "url": "https://example.org"}]},
            entity_fm={"name": "Acme", "website": "https://acme.example"},
            entity_body="Founded in 2001.",
            source_fm={"url": "https://example.org", "key_quotes": ["a <= b"]},
            source_body="The page says x.",
        )
        assert issues == []

    def test_no_url_field_is_fine(self):
        assert self._check(entity_fm={"name": "Acme"}, source_fm={}) == []
