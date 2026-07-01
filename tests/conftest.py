"""Shared test fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def ai_code():
    return (FIXTURES_DIR / "ai_code.py").read_text(encoding="utf-8")


@pytest.fixture
def human_code():
    return (FIXTURES_DIR / "human_code.py").read_text(encoding="utf-8")


@pytest.fixture
def ai_code_path():
    return str(FIXTURES_DIR / "ai_code.py")


@pytest.fixture
def human_code_path():
    return str(FIXTURES_DIR / "human_code.py")
