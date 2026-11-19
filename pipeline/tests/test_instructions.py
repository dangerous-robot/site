"""Tests for the instructions loader utility."""

from __future__ import annotations

from pathlib import Path

import pytest

from common.instructions import load_instructions


class TestLoadInstructions:
    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError, match="instructions.md"):
            load_instructions(tmp_path)

    def test_empty_file_raises(self, tmp_path):
        (tmp_path / "instructions.md").write_text("", encoding="utf-8")
        with pytest.raises(ValueError, match="empty"):
            load_instructions(tmp_path)

    def test_whitespace_only_raises(self, tmp_path):
        (tmp_path / "instructions.md").write_text("   \n\t\n  ", encoding="utf-8")
        with pytest.raises(ValueError, match="empty"):
            load_instructions(tmp_path)

    def test_non_ascii_preserved(self, tmp_path):
        content = "You are an agent. Handle umlauts: Uberpr\u00fcfung, accents: r\u00e9sum\u00e9."
        (tmp_path / "instructions.md").write_text(content, encoding="utf-8")
        assert load_instructions(tmp_path) == content

    def test_literal_curly_braces_preserved(self, tmp_path):
        content = "Use {entity_name} as a literal string, not a template variable."
        (tmp_path / "instructions.md").write_text(content, encoding="utf-8")
        assert load_instructions(tmp_path) == content


class TestAgentInstructionsWiring:
    """Each agent's system prompt should match its instructions.md content."""

    def test_analyst_loads_instructions(self):
        from analyst.agent import analyst_agent
        from common.instructions import common
        agent_dir = Path(__file__).resolve().parent.parent / "analyst"
        expected = load_instructions(agent_dir, common("verdict-scale.md"))
        assert analyst_agent._system_prompts[0] == expected

    def test_auditor_loads_instructions(self):
        from auditor.agent import auditor_agent
        from common.instructions import common
        agent_dir = Path(__file__).resolve().parent.parent / "auditor"
        expected = load_instructions(agent_dir, common("verdict-scale.md"))
        assert auditor_agent._system_prompts[0] == expected

    def test_ingestor_loads_instructions(self):
        from ingestor.agent import ingestor_agent
        agent_dir = Path(__file__).resolve().parent.parent / "ingestor"
        expected = load_instructions(agent_dir)
        assert ingestor_agent._system_prompts[0] == expected

    def test_tiebreaker_loads_instructions(self):
        from common.instructions import common
        from loop.tiebreaker.agent import tiebreaker_agent
        agent_dir = Path(__file__).resolve().parent.parent / "loop" / "tiebreaker"
        assert (agent_dir / "instructions.md").exists()
        expected = load_instructions(agent_dir, common("verdict-scale.md"))
        assert tiebreaker_agent._system_prompts[0] == expected

    def test_restater_loads_instructions(self):
        """RE-AU (Restate inside the loop): the restater uses the same layout, with the verdict scale appended."""
        from common.instructions import common
        from loop.restater.agent import restater_agent
        agent_dir = Path(__file__).resolve().parent.parent / "loop" / "restater"
        assert (agent_dir / "instructions.md").exists()
        expected = load_instructions(agent_dir, common("verdict-scale.md"))
        assert restater_agent._system_prompts[0] == expected

    def test_rewriter_loads_instructions(self):
        """RE-BM (Tie-broken claims get a matching narrative): the rewriter's instructions, with the verdict scale appended."""
        from common.instructions import common
        from loop.rewriter.agent import rewriter_agent
        agent_dir = Path(__file__).resolve().parent.parent / "loop" / "rewriter"
        assert (agent_dir / "instructions.md").exists()
        expected = load_instructions(agent_dir, common("verdict-scale.md"))
        assert rewriter_agent._system_prompts[0] == expected
