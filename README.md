# Spec-Driven Coding & PR Review Agent

Implements **Spec-Driven Development (SDD)** and **AI Software Factory** workflows: turns feature tickets into linted technical specifications, implements changes inside isolated `git worktree` branches with a self-healing test loop, and audits `git diff` against the approved spec before merging.

## Features
- **Spec Generator & Completeness Linter:** Enforces `AGENTS.md` conventions, explicit target files, edge cases, and verification commands before coding starts.
- **Isolated Git Worktree Runner:** Creates temporary `git worktree` branches, applies edits safely, runs test suites, and retries via a self-healing repair callback.
- **Diff-vs-Spec PR Auditor:** Flags out-of-scope file modifications (spec drift), hardcoded secrets, and unsafe calls (`eval`, `shell=True`).

## Quickstart
```bash
PYTHONPATH=src python3 -m sdd_agent.cli --demo
```

## Standalone Setup & Verification

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Run unit and integration tests
make test

# Run lint checks
make lint
```

## Optional Live LLM Configuration

Copy `.env.example` to `.env` and set `LLM_BASE_URL` (e.g., Ollama `http://localhost:11434/v1`) or `OPENAI_API_KEY` to switch from `LocalEngineProvider` to a live model backend.
