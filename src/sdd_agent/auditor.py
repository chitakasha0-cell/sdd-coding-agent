"""Diff-vs-Spec PR Auditor checking scope drift, security smells, and test gate status."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from sdd_agent.spec import FeatureSpec
from sdd_agent.worktree_runner import WorktreeRunResult

_SECURITY_SMELLS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^\+.*eval\(", re.MULTILINE), "Added call to eval() detected in diff."),
    (re.compile(r"^\+.*shell\s*=\s*True", re.MULTILINE), "Added subprocess shell=True detected in diff."),
    (re.compile(r"^\+.*sk-[A-Za-z0-9_-]{8,}", re.MULTILINE), "Hardcoded API key pattern detected in diff."),
]


class PRAuditReport(BaseModel):
    ticket_id: str
    approved: bool
    spec_drift_files: list[str] = Field(default_factory=list)
    security_findings: list[str] = Field(default_factory=list)
    tests_passed: bool
    summary: str


class PRDiffAuditor:
    """Audits worktree diffs against the approved FeatureSpec."""

    def audit(self, spec: FeatureSpec, run_result: WorktreeRunResult) -> PRAuditReport:
        allowed = set(spec.target_files)
        drift = [f for f in run_result.changed_files if f not in allowed]
        sec_findings = [msg for pat, msg in _SECURITY_SMELLS if pat.search(run_result.diff_text)]
