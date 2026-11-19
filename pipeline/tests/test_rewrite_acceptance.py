"""Acceptance check for RE-BM (Tie-broken claims get a matching narrative): a live rewriter.

Plan: ``docs/plans/tie-broken-narrative.md`` § Live check. No stored claim
records a tie-break that moved the verdict, and a full live run may not
split, so the analyst, the Evaluator and the tie-breaker are scripted to move
the verdict (analyst ``true``, Evaluator and tie-breaker ``false``) over the
us-data-centers fixture (``tests/fixtures/restate/us-data-centers/``). The
search returns the claim's eight cited URLs, so every source is a dedup hit
and nothing is fetched.

1. Scripted (runs by default): the same run with the harness rewriter, so
   the fixture wiring is checked without a model call.
2. Live (``acceptance`` marker, skipped by default): the rewriter runs on the
   model from ``DR_REWRITER_MODEL``, else ``DR_ANALYST_MODEL``, else
   ``DR_MODEL``. One paid model call, more only when the rewriter's output is
   asked for again. The test prints the rewritten narrative and takeaway for a
   person to read: they must argue for ``false``. A failure is not retried
   without asking Brandon (AGENTS.md § Paid runs).

Run the live check with
``uv --directory pipeline run python -m pytest -m acceptance tests/test_rewrite_acceptance.py -s``.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from analyst.citations import has_citation_reference
from common.frontmatter import parse_frontmatter
from tests.loop_harness import (
    analyst_args,
    auditor_args,
    default_rewriter_model,
    fake_execute_searches,
    scorer_args,
    scripted_agents,
)

FIXTURE = Path(__file__).parent / "fixtures" / "restate" / "us-data-centers"
ENTITY_REF = "subjects/us-data-centers"
STEM = (
    "there-are-fewer-than-10-us-data-centers-that-are-certified-to-run-on-50-or-greater-"
    "renewable-energy-power-sources"
)
CLAIM_REF = f"{ENTITY_REF}/{STEM}"
ANALYST_NARRATIVE = (
    "Every source agrees that fewer than 10 US data centers are certified to run on 50% or more "
    "renewable power, so the claim is true."
)
ANALYST_TAKEAWAY = "Almost no US data center is certified to run mostly on renewable power."


def _copy_fixture(tmp_path: Path) -> Path:
    shutil.copytree(FIXTURE / "research", tmp_path / "research")
    return tmp_path


def _cited_urls(repo_root: Path) -> list[str]:
    fm, _ = parse_frontmatter((repo_root / "research" / "claims" / f"{CLAIM_REF}.md").read_text(encoding="utf-8"))
    urls = []
    for sid in fm["sources"]:
        sfm, _ = parse_frontmatter((repo_root / "research" / "sources" / f"{sid}.md").read_text(encoding="utf-8"))
        urls.append(sfm["url"])
    return urls


async def _moved_run(repo: Path, rewriter_agent_model, **config):
    from loop import ClaimSpec, VerifyConfig, run
    from orchestrator.entity_resolution import parse_entity_ref

    fm, _ = parse_frontmatter((repo / "research" / "claims" / f"{CLAIM_REF}.md").read_text(encoding="utf-8"))
    spec = ClaimSpec(statement=fm.get("statement") or fm["title"], entity=parse_entity_ref(ENTITY_REF, repo))
    urls = _cited_urls(repo)
    with scripted_agents(
        scorer=scorer_args(urls),
        search=fake_execute_searches(urls, page_text={}),
        analyst={**analyst_args(verdict="true", confidence="medium", narrative=ANALYST_NARRATIVE,
                                title="Fewer than 10 US data centers certified"),
                 "takeaway": ANALYST_TAKEAWAY},
        auditor=auditor_args(verdict="false"),
        tiebreaker=auditor_args(verdict="false"),
        rewriter_model=rewriter_agent_model,
    ):
        return await run(spec, VerifyConfig(repo_root=str(repo), skip_wayback=True, allow_save=False, **config))


def _assert_rewritten(result) -> None:
    assert result.consistency.pipeline_verdict.value == "false"
    assert result.rewrite is not None, (result.errors, result.finding)
    finding = result.finding
    assert (finding.step, finding.outcome) == ("tiebreak", "split"), "the rewriter ran once and succeeded"
    assert not any(r["step"] == "rewrite" for r in finding.retries), "the rewriter needed no retry"
    assert result.rewrite.takeaway, "a takeaway was sent, so one comes back"
    assert not has_citation_reference(result.rewrite.narrative)
    assert result.rewrite.block["replaced"] == {"narrative": ANALYST_NARRATIVE, "takeaway": ANALYST_TAKEAWAY}


async def test_scripted_rewriter_over_the_fixture(tmp_path) -> None:
    calls: list[str] = []
    result = await _moved_run(_copy_fixture(tmp_path), default_rewriter_model(calls), model="test")
    assert calls == ["rewriter"]
    _assert_rewritten(result)


@pytest.mark.acceptance
async def test_live_rewriter_writes_for_the_settled_verdict(tmp_path) -> None:
    """Paid: one call to the rewriter's model. A person reads the printed text."""
    from dotenv import load_dotenv

    from common.models import DEFAULT_MODEL, resolve_model

    load_dotenv()
    model = os.environ.get("DR_MODEL", DEFAULT_MODEL)
    spec = os.environ.get("DR_REWRITER_MODEL") or os.environ.get("DR_ANALYST_MODEL") or model
    result = await _moved_run(_copy_fixture(tmp_path), resolve_model(spec), model=model, rewriter_model=spec)
    print(f"\nRewriter model: {spec}")
    print(f"Settled verdict: false (replaced: true)\nNarrative:\n{result.rewrite.narrative if result.rewrite else None}")
    print(f"Takeaway: {result.rewrite.takeaway if result.rewrite else None}")
    _assert_rewritten(result)
