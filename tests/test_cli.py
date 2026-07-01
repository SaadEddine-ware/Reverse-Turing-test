"""Tests for the CLI entry point."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def cmd():
    return [sys.executable, "-m", "reverse_turing.cli"]


class TestCli:
    def test_help(self, cmd):
        result = subprocess.run(cmd + ["--help"], capture_output=True, text=True)
        assert result.returncode == 0
        assert "Reverse Turing Test" in result.stdout

    def test_version(self, cmd):
        result = subprocess.run(cmd + ["--version"], capture_output=True, text=True)
        assert result.returncode == 0
        assert "1.0.0" in result.stdout

    def test_analyze_file(self, cmd):
        result = subprocess.run(
            cmd + ["analyze", str(FIXTURES_DIR / "ai_code.py")],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        assert "AI Score" in result.stdout

    def test_analyze_verbose(self, cmd):
        result = subprocess.run(
            cmd + ["analyze", "-v", str(FIXTURES_DIR / "ai_code.py")],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        assert "Signal Breakdown" in result.stdout

    def test_analyze_json(self, cmd):
        result = subprocess.run(
            cmd + ["analyze", "-f", "json", str(FIXTURES_DIR / "ai_code.py")],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        import json
        data = json.loads(result.stdout)
        assert "ai_score" in data
        assert "signals" in data

    def test_analyze_nonexistent(self, cmd):
        result = subprocess.run(
            cmd + ["analyze", "nonexistent.py"],
            capture_output=True, text=True
        )
        assert result.returncode == 1

    def test_compare(self, cmd):
        result = subprocess.run(
            cmd + ["compare", str(FIXTURES_DIR / "ai_code.py"), str(FIXTURES_DIR / "human_code.py")],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        assert "File A" in result.stdout or "AI Score" in result.stdout

    def test_hunt_list(self, cmd):
        result = subprocess.run(
            cmd + ["hunt", "--list"],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        assert "CHALLENGE" in result.stdout or "ID" in result.stdout
