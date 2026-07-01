"""Tests for report formatters."""

from __future__ import annotations

import json

from reverse_turing.analyzer import Analyzer
from reverse_turing.reporters import format_analysis, format_compare, format_json


class TestReporters:
    def test_format_analysis(self, ai_code):
        a = Analyzer()
        result = a.analyze(ai_code)
        output = format_analysis(result)
        assert "AI Score" in output
        assert "File:" in output

    def test_format_analysis_verbose(self, ai_code):
        a = Analyzer()
        result = a.analyze(ai_code)
        output = format_analysis(result, verbose=True)
        assert "Signal Breakdown" in output

    def test_format_compare(self, ai_code, human_code):
        a = Analyzer()
        r1 = a.analyze(ai_code)
        r2 = a.analyze(human_code)
        output = format_compare(r1, r2)
        assert "File A" in output
        assert "AI Score" in output

    def test_format_json(self, ai_code):
        a = Analyzer()
        result = a.analyze(ai_code)
        output = format_json(result)
        data = json.loads(output)
        assert "ai_score" in data
        assert "signals" in data
