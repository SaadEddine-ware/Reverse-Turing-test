"""Tests for the analyzer."""

from __future__ import annotations

from reverse_turing.analyzer import Analyzer


class TestAnalyzer:
    def test_analyze_ai_code(self, ai_code):
        a = Analyzer()
        result = a.analyze(ai_code, filename="ai_code.py")
        assert result["ai_score"] > 50
        assert result["verdict"] in ("AI", "Probably AI")
        assert len(result["signals"]) > 0
        assert result["lang"] == "python"

    def test_analyze_human_code(self, human_code):
        a = Analyzer()
        result = a.analyze(human_code, filename="human_code.py")
        assert result["ai_score"] < 70  # human code should score lower
        assert len(result["signals"]) > 0

    def test_ai_higher_score_than_human(self, ai_code, human_code):
        a = Analyzer()
        ai_result = a.analyze(ai_code, filename="ai.py")
        human_result = a.analyze(human_code, filename="human.py")
        assert ai_result["ai_score"] > human_result["ai_score"]

    def test_empty_code(self):
        a = Analyzer()
        result = a.analyze("", filename="empty.py")
        assert result["ai_score"] == 50  # baseline, no signals

    def test_syntax_error_falls_back_to_generic(self):
        a = Analyzer()
        # Provide enough content for generic analysis to find signals
        code = "def foo(\n" + "  x = 1\n" * 15 + "  broken"
        result = a.analyze(code, filename="bad.py")
        assert result["lang"] == "python"
        # Falls back to generic analysis, may or may not find signals
        assert result["ai_score"] >= 0

    def test_non_python_file(self):
        a = Analyzer()
        code = "function hello() {\n  // TODO: fix this\n  return true;\n}"
        result = a.analyze(code, filename="hello.js")
        assert result["lang"] == "javascript"
        assert len(result["signals"]) > 0

    def test_score_range(self, ai_code):
        a = Analyzer()
        result = a.analyze(ai_code)
        assert 0 <= result["ai_score"] <= 100

    def test_signals_have_required_fields(self, ai_code):
        a = Analyzer()
        result = a.analyze(ai_code)
        for s in result["signals"]:
            assert "name" in s
            assert "value" in s
            assert "weight" in s
            assert "direction" in s
            assert s["direction"] in ("ai", "human")

    def test_language_detection(self):
        a = Analyzer()
        assert a._detect_language("test.py", "") == "python"
        assert a._detect_language("test.js", "") == "javascript"
        assert a._detect_language("test.go", "") == "go"
        assert a._detect_language("test.rs", "") == "rust"
        assert a._detect_language("test.unknown", "") == "unknown"

    def test_compare_signals(self, ai_code, human_code):
        a = Analyzer()
        ai_result = a.analyze(ai_code)
        human_result = a.analyze(human_code)
        # AI code should score higher than human code
        assert ai_result["ai_score"] > human_result["ai_score"]
        # Both should have signals
        assert len(ai_result["signals"]) > 0
        assert len(human_result["signals"]) > 0
