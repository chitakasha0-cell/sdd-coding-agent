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
        return FeatureSpec(
            ticket_id=ticket_id,
            title=title,
            summary=prompt.strip(),
            target_files=target_files,
            acceptance_criteria=[
                f"Implement requested behavior for {title}",
                "Add or update automated tests covering happy path and boundary cases",
                "All verification commands exit with status 0",
            ],
            edge_cases=[
                "Handle empty or invalid input without unhandled exceptions",
                "Preserve backward compatibility with existing callers",
            ],
            verification_commands=verification_commands or ["python3 -m unittest discover -v"],
            agents_conventions=conventions,
        )


class SpecLinter:
    """Checks spec completeness across six criteria before launching coding execution."""

    def lint(self, spec: FeatureSpec) -> SpecLintResult:
        warnings: list[str] = []
        score = 0

        if len(spec.summary) >= 15:
            score += 1
        else:
            warnings.append("Summary is too brief (<15 chars).")

        if spec.target_files:
            score += 1
        else:
            warnings.append("No target_files declared; high risk of spec drift.")

        if len(spec.acceptance_criteria) >= 2:
            score += 1
        else:
            warnings.append("Need at least 2 explicit acceptance criteria.")

        if spec.edge_cases:
            score += 1
        else:
            warnings.append("No edge cases specified.")

        if spec.verification_commands:
            score += 1
        else:
            warnings.append("Missing verification_commands for automated test gate.")

        if not any(".." in p or p.startswith("/") for p in spec.target_files):
            score += 1
        else:
            warnings.append("target_files must be repo-relative paths.")

        return SpecLintResult(score=score, max_score=6, passed=score >= 5, warnings=warnings)
