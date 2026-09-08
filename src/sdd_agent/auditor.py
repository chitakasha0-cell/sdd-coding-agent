"""Diff-vs-Spec PR Auditor checking scope drift, security smells, and test gate status."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from sdd_agent.spec import FeatureSpec
from sdd_agent.worktree_runner import WorktreeRunResult
