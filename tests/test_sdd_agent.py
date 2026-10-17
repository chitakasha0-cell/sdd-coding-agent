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

    def test_worktree_self_heal_fixes_failing_test_on_second_attempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            _init_sandbox_repo(repo)
            spec = SpecGenerator().generate(
                ticket_id="SDD-9",
                title="Multiply helper",
                prompt="Add multiply(a, b) with unit test.",
                target_files=["calc.py", "test_calc.py"],
                repo_path=repo,
                verification_commands=["python3 -m unittest discover -v"],
            )
            broken = [
                FilePatch(
                    relative_path="calc.py",
                    content="def add(a, b): return a + b\ndef mul(a, b): return a + b\n",
                ),
                FilePatch(
                    relative_path="test_calc.py",
                    content="import unittest\nfrom calc import add, mul\nclass T(unittest.TestCase):\n"
                    "    def test_add(self): self.assertEqual(add(2, 3), 5)\n"
                    "    def test_mul(self): self.assertEqual(mul(3, 4), 12)\n",
                ),
            ]
            run_res = WorktreeRunner(repo).run_with_self_heal(
                spec,
                broken,
                repair_fn=lambda *_: [
                    FilePatch(
                        relative_path="calc.py",
                        content="def add(a, b): return a + b\ndef mul(a, b): return a * b\n",
                    )
                ],
            )
            self.assertTrue(run_res.tests_passed)
            self.assertEqual(run_res.attempts, 2)
            audit = PRDiffAuditor().audit(spec, run_res)
            self.assertTrue(audit.approved)

    def test_pr_auditor_blocks_spec_drift_and_security_smell(self) -> None:
        spec = SpecGenerator().generate(
            ticket_id="SDD-10",
            title="Config update",
            prompt="Update config.py cleanly.",
            target_files=["config.py"],
        )
        run_res = WorktreeRunResult(
            branch_name="sdd/sdd-10",
            worktree_path="/tmp/wt",
            attempts=1,
            tests_passed=True,
            test_output="OK",
            changed_files=["config.py", "unauthorized_secret.py"],
            diff_text="+API_KEY = 'sk-secretkey123456'\n+eval(user_input)\n",
        )
        audit = PRDiffAuditor().audit(spec, run_res)
        self.assertFalse(audit.approved)
        self.assertEqual(audit.spec_drift_files, ["unauthorized_secret.py"])
        self.assertEqual(len(audit.security_findings), 2)

    def test_sdd_cli_demo_end_to_end(self) -> None:
        from sdd_agent.cli import run_demo

        demo = run_demo()
        self.assertEqual(demo["project"], "05-sdd-coding-agent")
        self.assertTrue(demo["tests_passed"])
        self.assertTrue(demo["pr_audit"]["approved"])


if __name__ == "__main__":
    unittest.main()
