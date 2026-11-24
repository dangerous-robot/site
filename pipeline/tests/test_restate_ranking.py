"""How the restater's candidates are ranked: fidelity, then decisiveness, then verified quotes.

No paid call. The stored restatement blocks carry no fidelity, so the
tables below show the new tie order, the scope check and that old blocks
still read. They cannot show a model scoring well. The fidelity values in
the run ``e9c34650`` table are test-owned, set to the review's judgment of
that run; no model gave them.

Each stored block is copied into a literal table, so the tests never depend
on ``research/`` at run time; a second check compares the table with the file
and skips when the file is absent or its texts changed.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pytest
import yaml

from loop.restate import (
    FIDELITY_CAP_BROADENED,
    FIDELITY_CAP_SCOPE_LOST,
    evaluate_proposal,
    rank_candidates,
    scope_check,
)
from loop.restater.models import RestatementProposal
from tests.loop_harness import ENTITY_NAME, candidate, restater_args, write_entity

REPO_ROOT = Path(__file__).resolve().parents[2]


def _ranked(rows: list[dict]) -> list[str]:
    return [c["text"] for c in rank_candidates(rows)]


def _row(text: str, *, decisiveness: int, verified: int = 0, fidelity: int | None = None,
         needs_new_research: bool = False, rank: int = 0) -> dict:
    supporting = [{"source": "s", "quote": "q", "quote_verified": True, "note": "n"}] * verified
    # One unverified ref, so only the verified ones can move the order.
    supporting = supporting + [{"source": "s", "quote": "x", "quote_verified": False, "note": "n"}]
    row = {"rank": rank, "text": text, "decisiveness": decisiveness, "needs_new_research": needs_new_research,
           "supporting": supporting, "contradicting": []}
    if fidelity is not None:
        row["fidelity"] = fidelity
    return row


# --------------------------------------------------------------------------- #
# The sort key, one level at a time                                              #
# --------------------------------------------------------------------------- #


def test_fidelity_ranks_before_decisiveness() -> None:
    rows = [_row("strong", decisiveness=4, verified=2, fidelity=3), _row("faithful", decisiveness=2, fidelity=5)]
    assert _ranked(rows) == ["faithful", "strong"]


def test_decisiveness_breaks_a_fidelity_tie() -> None:
    rows = [_row("weaker", decisiveness=2, verified=3, fidelity=4), _row("stronger", decisiveness=3, fidelity=4)]
    assert _ranked(rows) == ["stronger", "weaker"]


def test_verified_supporting_quotes_break_a_decisiveness_tie() -> None:
    rows = [_row("one quote", decisiveness=3, verified=1, fidelity=4),
            _row("two quotes", decisiveness=3, verified=2, fidelity=4)]
    assert _ranked(rows) == ["two quotes", "one quote"]


def test_a_full_tie_keeps_the_models_order_never_the_spelling() -> None:
    rows = [_row("zebra", decisiveness=3, verified=1, fidelity=4), _row("mango", decisiveness=3, verified=1, fidelity=4),
            _row("apple", decisiveness=3, verified=1, fidelity=4)]
    assert _ranked(rows) == ["zebra", "mango", "apple"]


def test_needs_new_research_is_not_in_the_key() -> None:
    rows = [_row("lead", decisiveness=3, fidelity=4, needs_new_research=True),
            _row("finding", decisiveness=3, fidelity=4)]
    assert _ranked(rows) == ["lead", "finding"]


def test_an_unscored_candidate_ranks_below_a_scored_one() -> None:
    rows = [_row("unscored", decisiveness=4, verified=3), _row("scored 1", decisiveness=2, fidelity=1)]
    assert _ranked(rows) == ["scored 1", "unscored"]


def test_with_no_fidelity_anywhere_decisiveness_and_quotes_decide() -> None:
    rows = [_row("c", decisiveness=2, verified=0), _row("b", decisiveness=4, verified=1),
            _row("a", decisiveness=4, verified=2)]
    assert _ranked(rows) == ["a", "b", "c"]


def test_ranks_are_renumbered_from_one() -> None:
    rows = [_row("low", decisiveness=2, fidelity=2, rank=1), _row("high", decisiveness=2, fidelity=5, rank=2)]
    assert [(c["rank"], c["text"]) for c in rank_candidates(rows)] == [(1, "high"), (2, "low")]
    assert [c["rank"] for c in rows] == [1, 2], "the input rows are not changed"


# The decisiveness floor: a candidate the sources cannot settle sorts after
# every candidate they can, whatever its fidelity.


def test_a_candidate_at_decisiveness_1_or_below_sorts_after_every_one_above_it() -> None:
    rows = [_row("near copy", decisiveness=1, fidelity=5), _row("nothing", decisiveness=0, fidelity=5),
            _row("settled", decisiveness=2, fidelity=1)]
    assert _ranked(rows) == ["settled", "near copy", "nothing"]


def test_below_the_floor_fidelity_still_orders_the_rest() -> None:
    rows = [_row("loose", decisiveness=1, fidelity=2), _row("close", decisiveness=0, fidelity=4)]
    assert _ranked(rows) == ["close", "loose"]


# --------------------------------------------------------------------------- #
# The scope check                                                                 #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(("original", "text", "expected"), [
    ("Some data centers buy certificates.", "All data centers buy certificates.", "broadened"),
    ("Data centers buy certificates.", "Every data center buys certificates.", "broadened"),
    ("Most data centers buy certificates.", "Data centers buy certificates.", "lost"),
    ("Data centers use more than 4% of US power.", "Data centers use a large share of US power.", "lost"),
    ("Most data centers buy certificates.", "Most data centers buy certificates.", "kept"),
    ("Some data centers buy certificates.", "Many data centers buy certificates.", "kept"),
    ("Data centers use more than 4% of US power.", "Data centers use more than 4% of US power.", "kept"),
    ("Data centers buy certificates.", "Data centers often buy certificates.", "none"),
    ("Data centers buy certificates.", "Data centers buy certificates.", "none"),
    # Whole words only: "allocate" is not "all", "anyway" is not "any".
    ("Data centers allocate power.", "Data centers allocate power anyway.", "none"),
    # A known false hit: "every year" is a time frame, not a scope.
    ("The company reports its use.", "The company reports its use every year.", "broadened"),
    # "all" in both is no broadening, whatever the case.
    ("All data centers buy certificates.", "All data centers buy certificates.", "kept"),
    ("ALL data centers buy certificates.", "all data centers buy certificates.", "kept"),
    # Whole words only: "small" is not "all", "nonetheless" is not "none".
    ("Data centers are small.", "Data centers are small.", "none"),
    ("The company buys certificates.", "The company buys certificates nonetheless.", "none"),
    # A hyphenated word is one word: "all-electric" is not "all".
    ("Data centers buy certificates.", "Data centers run all-electric cooling.", "none"),
])
def test_scope_check(original, text, expected) -> None:
    assert scope_check(original, text) == expected


@pytest.mark.parametrize(("original", "text"), [
    ("Some data centers buy certificates.", "Some US data centers, such as Equinix, buy certificates."),
    ("Some data centers buy certificates.", "Some data centers, such as Equinix, bought certificates in 2024."),
])
def test_a_kept_scope_word_with_a_named_operator_as_the_example_is_kept(original, text) -> None:
    assert scope_check(original, text) == "kept"


@pytest.mark.parametrize(("original", "text"), [
    ("Some data centers buy certificates.", "Most data centers buy certificates."),
    ("Some data centers buy certificates.", "Data centers usually buy certificates."),
    ("Data centers rarely buy certificates.", "Data centers typically buy certificates."),
    ("Data centers use more than 4% of US power.", "Data centers mostly run on grid power."),
    # "not all" is a partial scope; dropping the "not" widens it.
    ("Not all data centers buy certificates.", "All data centers buy certificates."),
    ("Not every data center buys certificates.", "Every data center buys certificates."),
])
def test_a_partial_scope_widened_to_a_majority_or_all_is_broadened(original, text) -> None:
    assert scope_check(original, text) == "broadened"


@pytest.mark.parametrize(("original", "text", "expected"), [
    # A majority word the original already has is no widening.
    ("Most data centers buy certificates.", "Data centers mostly buy certificates.", "kept"),
    ("Data centers usually buy certificates.", "Most data centers buy certificates.", "kept"),
    # No partial word in the original: nothing to widen from.
    ("Data centers buy certificates.", "Data centers usually buy certificates.", "none"),
    ("Not all data centers buy certificates.", "Not all data centers bought certificates in 2024.", "kept"),
    ("Data centers buy certificates.", "Not all data centers buy certificates.", "none"),
])
def test_majority_and_not_all_cases_that_do_not_widen(original, text, expected) -> None:
    assert scope_check(original, text) == expected


@pytest.mark.parametrize(("original", "text", "expected"), [
    # An exact figure in place of a threshold keeps the point.
    ("Data centers use more than 4% of US power.", "Data centers used 4.4% of US power in 2023.", "kept"),
    ("Data centers used more than 4% of US power.", "Data centers used 183 TWh in 2024.", "kept"),
    ("Fewer than 10 data centers are certified.", "Seven data centers were certified in 2024.", "lost"),
    # The threshold must be a figure: "roughly ten times" has no number to replace.
    ("Prompts use roughly ten times the power of a search.", "Prompts use 0.34 watt-hours each.", "lost"),
    # Another scope word beside the threshold still needs keeping.
    ("Some data centers use more than 4% of their power on cooling.", "Data centers used 4.4% in 2023.", "lost"),
])
def test_a_threshold_replaced_by_an_exact_figure(original, text, expected) -> None:
    assert scope_check(original, text) == expected


@pytest.mark.parametrize(("original", "text", "expected"), [
    ("Half of data centers buy certificates.", "Data centers buy certificates.", "lost"),
    ("Half of data centers buy certificates.", "Half of data centers bought certificates in 2024.", "kept"),
    ("Data centers rarely buy certificates.", "Data centers buy certificates.", "lost"),
    ("Data centers claim renewable power.", "Data centers claim to run entirely on renewable power.", "broadened"),
    # Known limit: "not always" is a partial scope, but "always" reads as added.
    ("Data centers buy certificates.", "Data centers do not always buy certificates.", "broadened"),
    # Known limit: "100%" is not a scope word. The fixture sources use
    # "100% renewable" for one operator's figure, so as a scope word it
    # would cap a candidate that quotes that figure.
    ("Data centers claim 100% renewable power.", "Data centers claim renewable power.", "none"),
])
def test_the_added_scope_words_and_the_known_limits(original, text, expected) -> None:
    assert scope_check(original, text) == expected


# --------------------------------------------------------------------------- #
# The code-side fidelity caps                                                     #
# --------------------------------------------------------------------------- #


def _evaluate(statement: str, *candidates: dict) -> list[dict]:
    proposal = RestatementProposal.model_validate(restater_args(candidates=list(candidates)))
    kept, _dropped = evaluate_proposal(proposal, {}, (ENTITY_NAME,), 5, statement=statement)
    return kept


def _fid(text: str, fidelity, keeps_scope=None, **kw) -> dict:
    c = candidate(text, **kw)
    c["fidelity"] = fidelity
    if keeps_scope is not None:
        c["keeps_scope"] = keeps_scope
    return c


def test_an_absolute_word_the_original_lacks_caps_fidelity() -> None:
    (c,) = _evaluate(f"Some {ENTITY_NAME} sites buy certificates.",
                     _fid(f"All {ENTITY_NAME} sites buy certificates.", 5, keeps_scope=True))
    assert (c["fidelity"], c["fidelity_claimed"], c["scope_check"]) == (FIDELITY_CAP_BROADENED, 5, "broadened")


def test_dropping_the_originals_scope_word_caps_fidelity() -> None:
    (c,) = _evaluate(f"Most {ENTITY_NAME} sites buy certificates.",
                     _fid(f"{ENTITY_NAME} sites buy certificates.", 5, keeps_scope=True))
    assert (c["fidelity"], c["fidelity_claimed"], c["scope_check"]) == (FIDELITY_CAP_SCOPE_LOST, 5, "lost")


def test_keeps_scope_false_from_the_model_caps_fidelity() -> None:
    (c,) = _evaluate(f"{ENTITY_NAME} sites buy certificates.",
                     _fid(f"{ENTITY_NAME} sites buy certificates each year.", 5, keeps_scope=False))
    assert (c["fidelity"], c["fidelity_claimed"], c["keeps_scope"], c["scope_check"]) == (
        FIDELITY_CAP_SCOPE_LOST, 5, False, "none")


def test_the_capped_fidelity_not_the_claimed_one_decides_the_rank() -> None:
    broad = f"All {ENTITY_NAME} sites buy certificates."
    narrow = f"Some {ENTITY_NAME} sites buy certificates in 2024."
    kept = _evaluate(f"Some {ENTITY_NAME} sites buy certificates.",
                     _fid(broad, 5, keeps_scope=True), _fid(narrow, 4, keeps_scope=True))
    assert [(c["text"], c["fidelity"], c["fidelity_claimed"]) for c in kept] == [(narrow, 4, 4), (broad, 2, 5)]


def test_a_cap_never_raises_a_lower_score() -> None:
    (c,) = _evaluate(f"Some {ENTITY_NAME} sites buy certificates.",
                     _fid(f"All {ENTITY_NAME} sites buy certificates.", 1))
    assert c["fidelity"] == 1


def test_a_kept_scope_leaves_fidelity_as_claimed() -> None:
    (c,) = _evaluate(f"Most {ENTITY_NAME} sites buy certificates.",
                     _fid(f"Most {ENTITY_NAME} sites buy certificates in 2024.", 4, keeps_scope=True))
    assert (c["fidelity"], c["fidelity_claimed"], c["keeps_scope"], c["scope_check"]) == (4, 4, True, "kept")


def test_a_missing_fidelity_stays_null_under_every_cap() -> None:
    (c,) = _evaluate(f"Some {ENTITY_NAME} sites buy certificates.",
                     candidate(f"All {ENTITY_NAME} sites buy certificates."))
    assert (c["fidelity"], c["fidelity_claimed"], c["keeps_scope"], c["scope_check"]) == (
        None, None, None, "broadened")


def test_a_block_with_every_candidate_unscored_logs_one_warning(caplog) -> None:
    with caplog.at_level(logging.WARNING, logger="loop.restate"):
        _evaluate(f"{ENTITY_NAME} sites buy certificates.",
                  candidate(f"{ENTITY_NAME} sites buy certificates."),
                  candidate(f"{ENTITY_NAME} sites bought certificates in 2024."))
    warnings = [r for r in caplog.records if r.name == "loop.restate" and r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert "fidelity" in warnings[0].getMessage()


def test_a_block_with_one_scored_candidate_logs_no_warning(caplog) -> None:
    with caplog.at_level(logging.WARNING, logger="loop.restate"):
        _evaluate(f"{ENTITY_NAME} sites buy certificates.",
                  candidate(f"{ENTITY_NAME} sites buy certificates."),
                  _fid(f"{ENTITY_NAME} sites bought certificates in 2024.", 4))
    assert not [r for r in caplog.records if r.name == "loop.restate"]


def test_the_stored_candidate_carries_the_new_keys_after_decisiveness() -> None:
    (c,) = _evaluate(f"{ENTITY_NAME} sites buy certificates.", _fid(f"{ENTITY_NAME} sites buy certificates.", 5))
    keys = list(c)
    at = keys.index("decisiveness")
    assert keys[at + 1:at + 5] == ["fidelity", "fidelity_claimed", "keeps_scope", "scope_check"]


# --------------------------------------------------------------------------- #
# Stored blocks, re-ranked                                                        #
# --------------------------------------------------------------------------- #

# Each row: stored rank, text, decisiveness, verified supporting quotes,
# scope_check against the block's original. The stored order stands in for
# the model's order, which stored blocks did not keep.
STORED_BLOCKS = {
    "gemini-no-training": {
        "path": "research/claims/gemini/no-training-on-user-data.audit.yaml",
        "original": "Gemini does not use user data for training",
        "rows": [
            (1, "Google states that Gemini does not use customer data to train its models without explicit permission.", 4, 2, "none"),
            (2, "Gemini does not use user data for training in Google Workspace enterprise deployments.", 3, 2, "none"),
            (3, "Gemini uses user conversation data for model training by default for consumer accounts unless users turn off the Personal Context setting.", 3, 1, "none"),
            (4, "Gemini does not train on user data for any users worldwide.", 2, 0, "broadened"),
        ],
        "expected": [1, 2, 3, 4],
    },
    "third-of-a-watt-hour": {
        "path": "research/claims/subjects/generative-ai/a-typical-text-prompt-to-gemini-or-chatgpt-uses-about-a-third-of-a-watt-hour-of-electricity-a-couple-of-minutes-of-an-led-bulb.audit.yaml",
        "original": "A typical text prompt to Gemini or ChatGPT uses about a third of a watt-hour of electricity, a couple of minutes of an LED bulb.",
        "rows": [
            (1, "ChatGPT prompts consume roughly 0.34 watt-hours of electricity, which is comparable to operating a standard LED bulb for two minutes.", 4, 1, "none"),
            (2, "Gemini uses about 0.24 watt-hours of electricity per typical text prompt.", 4, 2, "none"),
            (3, "Google disclosed that a median Gemini text prompt uses 0.24 watt-hours of electricity.", 4, 1, "none"),
            (4, "ChatGPT uses roughly 0.34 watt-hours of electricity per typical text prompt.", 2, 1, "none"),
        ],
        "expected": [2, 1, 3, 4],
    },
    "ten-times-a-web-search": {
        "path": "research/claims/subjects/generative-ai/answering-a-generative-ai-prompt-uses-roughly-ten-times-the-electricity-of-a-web-search.audit.yaml",
        "original": "Answering a generative AI prompt uses roughly ten times the electricity of a web search.",
        "rows": [
            (1, "Generative AI prompts consume roughly ten times more electricity than a typical Google web search.", 2, 2, "kept"),
            (2, "Generative AI prompts use about 0.34 watt‑hours of electricity per query, which is comparable to the electricity used by a typical Google web search.", 2, 0, "lost"),
        ],
        "expected": [1, 2],
    },
    # Run 9a1063e1; the claim was deleted, so the block is in git history only.
    "year-matching-9a1063e1": {
        "path": None,
        "original": "Data centers' \"100% renewable\" claims mean certificates matched to a year's use, not renewable power hour by hour.",
        "rows": [
            (1, "US Data Centers commit to hour‑by‑hour carbon‑free electricity, yet their current 100% renewable claims rely on annual certificate matching.", 3, 1, "none"),
            (2, "US Data Centers obtain renewable energy certificates that cover their yearly electricity consumption, not the real‑time power used.", 2, 1, "none"),
            (3, "US Data Centers' 100% renewable energy claims are based on annual renewable energy certificate matching rather than hour‑by‑hour renewable power.", 2, 1, "none"),
            (4, "US Data Centers disclose that they match 100% of their annual electricity consumption with renewable energy certificates.", 1, 1, "none"),
        ],
        "expected": [1, 2, 3, 4],
    },
}


def _stored_rows(block: dict) -> list[dict]:
    return [_row(text, decisiveness=d, verified=v, needs_new_research=d <= 1, rank=rank)
            for rank, text, d, v, _scope in block["rows"]]


@pytest.mark.parametrize("name", sorted(STORED_BLOCKS))
def test_stored_blocks_rerank_by_decisiveness_then_quotes_with_no_fidelity(name) -> None:
    block = STORED_BLOCKS[name]
    stored_rank = {text: rank for rank, text, *_ in block["rows"]}
    assert [stored_rank[text] for text in _ranked(_stored_rows(block))] == block["expected"]


@pytest.mark.parametrize("name", sorted(STORED_BLOCKS))
def test_stored_blocks_scope_check(name) -> None:
    block = STORED_BLOCKS[name]
    assert [scope_check(block["original"], text) for _r, text, _d, _v, _s in block["rows"]] == \
        [scope for *_rest, scope in block["rows"]]


@pytest.mark.parametrize("name", sorted(n for n, b in STORED_BLOCKS.items() if b["path"]))
def test_the_table_matches_the_stored_block(name) -> None:
    block = STORED_BLOCKS[name]
    path = REPO_ROOT / block["path"]
    if not path.exists():
        pytest.skip(f"{block['path']} is not in this checkout")
    stored = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("restatement")
    if not isinstance(stored, dict):
        pytest.skip(f"{block['path']} has no restatement block")
    candidates = sorted(stored.get("candidates") or [], key=lambda c: c.get("rank"))
    if [c.get("text") for c in candidates] != [text for _r, text, *_ in block["rows"]]:
        pytest.skip(f"{block['path']} has other candidate texts now")
    assert stored["original"]["statement"] == block["original"]
    assert [(c["rank"], c["decisiveness"], sum(1 for r in c["supporting"] if r.get("quote_verified")))
            for c in candidates] == [(rank, d, v) for rank, _t, d, v, _s in block["rows"]]


# --------------------------------------------------------------------------- #
# Run e9c34650: the "often rely on" candidate                                     #
# --------------------------------------------------------------------------- #

E9_ORIGINAL = STORED_BLOCKS["year-matching-9a1063e1"]["original"]
# Verbatim from the run log of the claim picked from this block (run 8b4fc922, --pick 1).
E9_RANK_1 = ("US Data Centers’ 100% renewable claims are based on the purchase of renewable energy "
             "certificates (RECs).")
# The other three texts are not on disk; these stand in for them. Their
# spelling order matches the run: "often rely on" came last of the three.
E9_STAND_INS = [
    "US Data Centers buy renewable energy certificates rather than hourly renewable power.",
    "US Data Centers match their annual electricity use with renewable energy certificates.",
    "US Data Centers often rely on annual certificate matching for their 100% renewable claims, "
    "not hour-by-hour renewable supply.",
]
E9_QUOTE = {"source": "2026/recs", "quote": "renewable energy certificates matched to annual use", "note": "states it"}
E9_SOURCES = {"2026/recs": {"title": "RECs", "summary": "", "key_quotes": [],
                            "body": "Most operators buy renewable energy certificates matched to annual use."}}


def _e9_candidates(*, with_fidelity: bool) -> list[dict]:
    fidelity = {E9_RANK_1: 2, E9_STAND_INS[0]: 3, E9_STAND_INS[1]: 3, E9_STAND_INS[2]: 4}
    out = []
    # Rank 1 led on decisiveness; the other three tied on decisiveness and verified quotes.
    for text, decisiveness, refs in ((E9_RANK_1, 4, [E9_QUOTE, E9_QUOTE]),
                                     *((t, 3, [E9_QUOTE]) for t in E9_STAND_INS)):
        c = candidate(text, decisiveness=decisiveness, supporting=refs)
        if with_fidelity:
            c["fidelity"] = fidelity[text]
            c["keeps_scope"] = text != E9_RANK_1
        out.append(c)
    return out


def _e9_kept(*, with_fidelity: bool) -> list[dict]:
    proposal = RestatementProposal.model_validate(restater_args(candidates=_e9_candidates(with_fidelity=with_fidelity)))
    kept, dropped = evaluate_proposal(proposal, E9_SOURCES, ("US Data Centers",), 5, statement=E9_ORIGINAL)
    assert dropped == []
    return kept


def test_e9c34650_old_key_put_often_rely_on_last_by_spelling() -> None:
    """The order the run wrote, so the case below shows a change and not a coincidence."""
    kept = _e9_kept(with_fidelity=False)
    old = sorted(kept, key=lambda c: (-c["decisiveness"], c["needs_new_research"], c["text"]))
    assert old[0]["text"] == E9_RANK_1
    assert old[-1]["text"] == E9_STAND_INS[2]


def test_e9c34650_often_rely_on_ranks_first_by_fidelity() -> None:
    kept = _e9_kept(with_fidelity=True)
    assert kept[0]["text"] == E9_STAND_INS[2]
    assert kept[0]["fidelity"] == 4 and kept[0]["rank"] == 1
    assert kept[-1]["text"] == E9_RANK_1, "fidelity 2 with the scope gone ranks below every 3"
    assert (kept[-1]["fidelity"], kept[-1]["keeps_scope"], kept[-1]["scope_check"]) == (2, False, "none")
    assert [c["text"] for c in kept[1:3]] == E9_STAND_INS[:2], "the two 3s keep the model's order"


# --------------------------------------------------------------------------- #
# An old block still reads, shows and picks as stored                             #
# --------------------------------------------------------------------------- #

# The third-of-a-watt-hour shape: the new key would put stored rank 2 first.
OLD_TEXTS = [
    f"{ENTITY_NAME} prompts use roughly 0.34 watt-hours each.",
    f"{ENTITY_NAME} uses about 0.24 watt-hours per typical text prompt.",
    f"{ENTITY_NAME} disclosed a median of 0.24 watt-hours per prompt.",
]


def _old_block() -> dict:
    def ref(verified: bool) -> dict:
        return {"source": "2026/a", "quote": "q", "quote_verified": verified, "note": "n"}

    shape = [(4, [ref(True)]), (4, [ref(True), ref(True)]), (4, [ref(True)])]
    return {
        "schema_version": 1, "model": "test", "trigger": "weak-verdict",
        "original": {"statement": "S", "verdict": "unverified", "confidence": "medium"},
        "pool": {"consulted": 4, "on_disk": 0, "sent": 4},
        "why_unverified": "term-mismatch", "why_unverified_note": "Note.",
        "candidates": [
            {"rank": i, "text": t, "frame": "narrowed", "expected_verdict": "true", "expected_confidence": "medium",
             "verification_level_estimate": "independently-verified", "decisiveness": d, "needs_new_research": False,
             "supporting": refs, "contradicting": [], "rationale": "Report 1 says so."}
            for i, (t, (d, refs)) in enumerate(zip(OLD_TEXTS, shape), 1)
        ],
        "dropped": [], "picked": None,
    }


def test_an_old_block_would_reorder_under_the_new_key() -> None:
    assert _ranked(_old_block()["candidates"])[0] == OLD_TEXTS[1]


def test_pick_1_on_an_old_block_runs_its_stored_rank_1(tmp_path) -> None:
    from tests.test_restate import _claim_ref, _dr, _write_claim

    write_entity(tmp_path)
    claim_path, _ = _write_claim(tmp_path, stem="original", restatement=_old_block())
    ref = _claim_ref(claim_path, tmp_path)
    result = _dr(tmp_path, "draft", "--restates", ref, "--pick", "1", "--paid-dry-run", "--skip-wayback")
    assert result.exit_code == 0, result.output
    assert OLD_TEXTS[0] in result.output
    assert OLD_TEXTS[1] not in result.output


def test_an_old_block_shows_in_the_packet_with_an_unknown_fidelity(tmp_path) -> None:
    from tests.test_restate import _claim_ref, _dr, _write_claim

    write_entity(tmp_path)
    claim_path, _ = _write_claim(tmp_path, stem="original", restatement=_old_block())
    result = _dr(tmp_path, "review", "--format", "text", "--claim", _claim_ref(claim_path, tmp_path))
    assert result.exit_code == 0, result.output
    restated = [line.strip() for line in result.output.splitlines() if line.strip().startswith("Restated #")]
    assert len(restated) == 3, result.output
    assert restated[0].startswith("Restated #1") and OLD_TEXTS[0] in restated[0], "stored order, not re-ranked"
    assert all("fidelity ?/5" in line for line in restated), restated
