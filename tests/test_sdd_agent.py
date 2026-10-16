"""Tests for Project 05: Spec-Driven Coding & PR Review Agent."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sdd_agent.auditor import PRDiffAuditor
from sdd_agent.cli import _init_sandbox_repo
from sdd_agent.spec import FeatureSpec, SpecGenerator, SpecLinter
from sdd_agent.worktree_runner import FilePatch, WorktreeRunner, WorktreeRunResult


class SddAgentTests(unittest.TestCase):
    def test_spec_linter_flags_weak_spec_and_passes_complete_spec(self) -> None:
        weak = FeatureSpec(ticket_id="X1", title="Fix", summary="short")
        weak_res = SpecLinter().lint(weak)
        self.assertFalse(weak_res.passed)

        good = SpecGenerator().generate(
            ticket_id="X2",
            title="Token Counter",
            prompt="Implement exact token budget tracker with unit tests.",
            target_files=["budget.py"],
        )
        good_res = SpecLinter().lint(good)
        self.assertTrue(good_res.passed)
        self.assertEqual(good_res.score, 6)
