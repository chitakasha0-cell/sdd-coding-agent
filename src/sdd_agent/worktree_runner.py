"""Isolated git worktree executor with self-healing test-and-repair loop."""

from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, Field

from sdd_agent.spec import FeatureSpec


class FilePatch(BaseModel):
    relative_path: str
    content: str


class WorktreeRunResult(BaseModel):
    branch_name: str
    worktree_path: str
    attempts: int
    tests_passed: bool
    test_output: str
    changed_files: list[str] = Field(default_factory=list)
    diff_text: str = ""


RepairFn = Callable[[int, str, FeatureSpec], list[FilePatch]]


class WorktreeRunner:
    """Runs code patches and verification commands inside an isolated git worktree."""

    def __init__(self, repo_path: str | Path) -> None:
        self.repo_path = Path(repo_path).resolve()

    def _git(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=str(cwd or self.repo_path),
            text=True,
            capture_output=True,
            check=True,
        )

    def _apply_patches(self, worktree_dir: Path, patches: list[FilePatch]) -> None:
        for patch in patches:
            rel = Path(patch.relative_path)
            dest = (worktree_dir / rel).resolve()
            if dest != worktree_dir and worktree_dir not in dest.parents:
                raise PermissionError(f"Patch path escapes worktree: {patch.relative_path}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(patch.content, encoding="utf-8")

    def run_with_self_heal(
        self,
        spec: FeatureSpec,
        initial_patches: list[FilePatch],
        *,
        repair_fn: RepairFn | None = None,
        max_attempts: int = 3,
        cleanup: bool = True,
    ) -> WorktreeRunResult:
        branch = f"sdd/{spec.ticket_id.lower()}-{uuid.uuid4().hex[:6]}"
        wt_dir = (self.repo_path.parent / f".wt-{branch.replace('/', '-')}").resolve()

        self._git("worktree", "add", "-b", branch, str(wt_dir), "HEAD")
        test_output = ""
        tests_passed = False
        attempts = 0
        run_env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

        try:
            current_patches = initial_patches
            for attempt in range(1, max_attempts + 1):
                attempts = attempt
                self._apply_patches(wt_dir, current_patches)
                all_ok = True
                outputs: list[str] = []
                for cmd in spec.verification_commands:
                    proc = subprocess.run(
                        cmd,
                        cwd=str(wt_dir),
                        shell=True,
                        text=True,
                        capture_output=True,
                        env=run_env,
                        check=False,
                    )
                    outputs.append(f"$ {cmd}\n{proc.stdout}{proc.stderr}".strip())
                    if proc.returncode != 0:
                        all_ok = False
                        break
                test_output = "\n---\n".join(outputs)
                if all_ok:
                    tests_passed = True
                    break
                if repair_fn is None or attempt >= max_attempts:
                    break
                current_patches = repair_fn(attempt, test_output, spec)

            for cache_dir in wt_dir.rglob("__pycache__"):
                shutil.rmtree(cache_dir, ignore_errors=True)
            self._git("add", "-A", cwd=wt_dir)
            diff_proc = subprocess.run(
                ["git", "diff", "--cached"],
                cwd=str(wt_dir),
                text=True,
                capture_output=True,
                check=True,
            )
            names_proc = subprocess.run(
                ["git", "diff", "--cached", "--name-only"],
                cwd=str(wt_dir),
                text=True,
                capture_output=True,
                check=True,
            )
            changed = [ln.strip() for ln in names_proc.stdout.splitlines() if ln.strip()]
            return WorktreeRunResult(
                branch_name=branch,
                worktree_path=str(wt_dir),
                attempts=attempts,
                tests_passed=tests_passed,
                test_output=test_output,
                changed_files=changed,
                diff_text=diff_proc.stdout,
            )
        finally:
            if cleanup:
                subprocess.run(
                    ["git", "worktree", "remove", "--force", str(wt_dir)],
                    cwd=str(self.repo_path),
                    capture_output=True,
                    check=False,
                )
                if wt_dir.exists():
                    shutil.rmtree(wt_dir, ignore_errors=True)
                subprocess.run(
                    ["git", "branch", "-D", branch],
                    cwd=str(self.repo_path),
                    capture_output=True,
                    check=False,
                )
