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
