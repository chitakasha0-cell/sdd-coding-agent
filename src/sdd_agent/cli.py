"""CLI demo for Project 05: Spec-Driven Coding & PR Review Agent."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from sdd_agent.auditor import PRDiffAuditor
from sdd_agent.spec import FeatureSpec, SpecGenerator, SpecLinter
from sdd_agent.worktree_runner import FilePatch, WorktreeRunner


def _init_sandbox_repo(repo_dir: Path) -> None:
    subprocess.run(["git", "init"], cwd=str(repo_dir), check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.name", "SDD Bot"],
        cwd=str(repo_dir),
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "sdd@example.com"],
        cwd=str(repo_dir),
        check=True,
        capture_output=True,
    )
    (repo_dir / "AGENTS.md").write_text("- Always include unit tests.\n", encoding="utf-8")
    (repo_dir / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
    (repo_dir / "test_calc.py").write_text(
        "import unittest\nfrom calc import add\nclass T(unittest.TestCase):\n"
        "    def test_add(self): self.assertEqual(add(2, 3), 5)\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "."], cwd=str(repo_dir), check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Initial sandbox repo"],
        cwd=str(repo_dir),
        check=True,
        capture_output=True,
    )


def run_demo() -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "sandbox"
        repo.mkdir()
        _init_sandbox_repo(repo)

        spec = SpecGenerator().generate(
            ticket_id="FEAT-101",
            title="Safe division helper",
            prompt="Add divide(a, b) with zero-division guard and unit test coverage.",
            target_files=["calc.py", "test_calc.py"],
            repo_path=repo,
            verification_commands=["python3 -m unittest discover -v"],
        )
        lint_res = SpecLinter().lint(spec)

        # Attempt 1 intentionally omits the zero guard so self-heal fixes it on Attempt 2
        initial = [
            FilePatch(
                relative_path="calc.py",
                content="def add(a: int, b: int) -> int:\n    return a + b\n\n"
                "def divide(a: float, b: float) -> float:\n    return a / b\n",
            ),
            FilePatch(
                relative_path="test_calc.py",
                content="import unittest\nfrom calc import add, divide\nclass T(unittest.TestCase):\n"
                "    def test_add(self): self.assertEqual(add(2, 3), 5)\n"
                "    def test_div_zero(self): self.assertRaises(ValueError, divide, 1, 0)\n",
            ),
        ]

        def repair(attempt: int, output: str, _: FeatureSpec) -> list[FilePatch]:
            return [
                FilePatch(
                    relative_path="calc.py",
                    content="def add(a: int, b: int) -> int:\n    return a + b\n\n"
                    "def divide(a: float, b: float) -> float:\n"
                    "    if b == 0:\n        raise ValueError('Cannot divide by zero')\n    return a / b\n",
                )
            ]

        run_res = WorktreeRunner(repo).run_with_self_heal(spec, initial, repair_fn=repair)
        audit = PRDiffAuditor().audit(spec, run_res)
        return {
            "project": "05-sdd-coding-agent",
            "spec_lint": lint_res.model_dump(),
            "worktree_attempts": run_res.attempts,
            "tests_passed": run_res.tests_passed,
            "changed_files": run_res.changed_files,
            "pr_audit": audit.model_dump(),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Spec-Driven Coding Agent CLI")
    parser.add_argument("--demo", action="store_true", help="Run SDD worktree self-heal demo")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(run_demo(), indent=2))


if __name__ == "__main__":
    main()
