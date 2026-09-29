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
