"""Spec generator, AGENTS.md loader, and completeness linter for Spec-Driven Development."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class FeatureSpec(BaseModel):
    """Structured technical specification reviewed prior to agent coding."""

    ticket_id: str
    title: str
    summary: str
    target_files: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    edge_cases: list[str] = Field(default_factory=list)
    verification_commands: list[str] = Field(default_factory=list)
    agents_conventions: list[str] = Field(default_factory=list)


class SpecLintResult(BaseModel):
    score: int
    max_score: int = 6
    passed: bool
    warnings: list[str] = Field(default_factory=list)


class SpecGenerator:
    """Drafts a structured FeatureSpec grounded in repository AGENTS.md rules."""

    def load_agents_conventions(self, repo_path: str | Path) -> list[str]:
        agents_file = Path(repo_path) / "AGENTS.md"
        if not agents_file.is_file():
            return []
        lines = [
            ln.strip("- ").strip()
            for ln in agents_file.read_text(encoding="utf-8").splitlines()
            if ln.strip().startswith("- ")
        ]
        return lines[:6]

    def generate(
        self,
        *,
        ticket_id: str,
        title: str,
        prompt: str,
        target_files: list[str],
        repo_path: str | Path | None = None,
        verification_commands: list[str] | None = None,
    ) -> FeatureSpec:
        conventions = self.load_agents_conventions(repo_path) if repo_path else []
