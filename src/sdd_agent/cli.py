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
