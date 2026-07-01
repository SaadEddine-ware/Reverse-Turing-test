"""Core analysis engine — AST, naming, comments, stylistic quirks."""

from __future__ import annotations

import ast
import math
import re
from pathlib import Path


class Analyzer:
    """Analyze code and score how likely it is AI-generated."""

    EXT_MAP: dict[str, str] = {
        ".py": "python", ".js": "javascript", ".ts": "typescript",
        ".go": "go", ".rs": "rust", ".c": "c", ".cpp": "cpp",
        ".h": "c", ".hpp": "cpp", ".java": "java", ".rb": "ruby",
        ".php": "php", ".swift": "swift", ".kt": "kotlin",
        ".scala": "scala", ".sh": "bash", ".bash": "bash",
        ".zsh": "bash", ".pl": "perl", ".lua": "lua",
        ".r": "r", ".m": "matlab", ".sql": "sql",
    }

    def analyze(self, code: str, filename: str = "<unknown>") -> dict:
        """Analyze code and return results with AI score."""
        lang = self._detect_language(filename, code)
        results: dict = {"file": filename, "lang": lang, "ai_score": 0, "signals": []}

        if lang == "python":
            self._analyze_python(code, results)
        else:
            self._analyze_generic(code, results)

        score = sum(s["weight"] * s["value"] for s in results["signals"])
        results["ai_score"] = max(0, min(100, 50 + score))
        results["verdict"] = (
            "AI" if results["ai_score"] > 60
            else "Probably AI" if results["ai_score"] > 45
            else "Probably Human" if results["ai_score"] > 30
            else "Human"
        )
        return results

    def _detect_language(self, filename: str, code: str) -> str:
        ext = Path(filename).suffix.lower()
        return self.EXT_MAP.get(ext, "unknown")

    def _add_signal(self, results: dict, name: str, value: float, weight: int, detail: str = "") -> None:
        results["signals"].append({
            "name": name, "value": value, "weight": weight,
            "direction": "ai" if value > 0 else "human",
            "detail": detail,
        })

    # ------------------------------------------------------------------
    # Python-specific analysis
    # ------------------------------------------------------------------

    def _analyze_python(self, code: str, results: dict) -> None:
        try:
            tree = ast.parse(code)
        except SyntaxError:
            self._analyze_generic(code, results)
            return

        lines = code.split("\n")
        non_empty = [l for l in lines if l.strip()]
        total_lines = len(non_empty)
        if total_lines == 0:
            return

        self._check_comment_density(code, lines, total_lines, results)
        self._check_docstrings(tree, results)
        self._check_naming(tree, results)
        self._check_type_annotations(tree, results)
        self._check_error_handling(tree, total_lines, results)
        self._check_function_lengths(tree, results)
        self._check_imports(tree, lines, results)
        self._check_style_inconsistencies(lines, total_lines, results)
        self._check_personal_quirks(code, results)
        self._check_top_level_clutter(tree, results)

    def _check_comment_density(self, code: str, lines: list[str], total: int, results: dict) -> None:
        comment_lines = sum(
            1 for l in lines
            if l.strip().startswith(("#", '"""', "'''"))
        )
        ratio = comment_lines / total if total else 0
        if ratio > 0.35:
            self._add_signal(results, "Comment density", 0.6, 8, f"{ratio:.0%} comments")
        elif ratio < 0.05 and total > 10:
            self._add_signal(results, "Comment density", -0.4, 6, f"Only {ratio:.0%} comments — human-like sparsity")
        else:
            self._add_signal(results, "Comment density", 0, 2, "Normal")

    def _check_docstrings(self, tree: ast.Module, results: dict) -> None:
        docstrings = self._count_docstrings(tree)
        func_count = sum(1 for n in ast.walk(tree) if isinstance(n, ast.FunctionDef))
        class_count = sum(1 for n in ast.walk(tree) if isinstance(n, ast.ClassDef))
        targets = func_count + class_count
        if targets > 0 and docstrings >= targets * 0.8:
            self._add_signal(results, "Docstring coverage", 0.8, 10, f"{docstrings}/{targets} have docstrings — AI-perfect")
        elif targets > 0 and docstrings == 0 and targets > 2:
            self._add_signal(results, "Docstring coverage", -0.5, 6, f"0/{targets} docstrings — lazy human")
        else:
            self._add_signal(results, "Docstring coverage", 0, 2, "Inconsistent")

    def _check_naming(self, tree: ast.Module, results: dict) -> None:
        names = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id != "_"]
        if not names:
            return
        avg_len = sum(len(n) for n in names) / len(names)
        single_letter = [n for n in names if len(n) == 1]
        sl_ratio = len(single_letter) / len(names)
        snake = sum(1 for n in names if re.match(r"^[a-z][a-z0-9_]*$", n))
        camel = sum(1 for n in names if re.match(r"^[a-z]+[A-Z][a-zA-Z0-9]*$", n))
        screaming = sum(1 for n in names if re.match(r"^[A-Z][A-Z0-9_]*$", n))
        total_typed = snake + camel + screaming
        dominant = max(snake, camel, screaming) / total_typed if total_typed else 0

        if avg_len > 7 and dominant > 0.9 and sl_ratio < 0.05:
            self._add_signal(results, "Naming patterns", 0.7, 12, f"Long names ({avg_len:.1f} avg), ultra-consistent")
        elif sl_ratio > 0.15:
            self._add_signal(results, "Naming patterns", -0.6, 10, f"{sl_ratio:.0%} single-letter vars — human chaos")
        elif avg_len < 4:
            self._add_signal(results, "Naming patterns", -0.3, 6, f"Short names ({avg_len:.1f} avg) — terse human")
        else:
            self._add_signal(results, "Naming patterns", 0, 3, "Normal")

    def _check_type_annotations(self, tree: ast.Module, results: dict) -> None:
        annotated_args = 0
        total_args = 0
        annotated_returns = 0
        func_count = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_count += 1
                if node.returns:
                    annotated_returns += 1
                for arg in node.args.args + node.args.kwonlyargs:
                    total_args += 1
                    if arg.annotation:
                        annotated_args += 1
        if total_args > 0:
            ratio = annotated_args / total_args
            if ratio > 0.8:
                self._add_signal(results, "Type annotations", 0.7, 10, f"{ratio:.0%} args annotated — AI-perfect")
            elif ratio < 0.2 and total_args > 5:
                self._add_signal(results, "Type annotations", -0.3, 5, f"Only {ratio:.0%} annotated — human laziness")
        if func_count > 0 and annotated_returns / func_count > 0.7:
            self._add_signal(results, "Return type annotations", 0.5, 6, "Return types annotated — thorough AI")

    def _check_error_handling(self, tree: ast.Module, total: int, results: dict) -> None:
        try_count = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Try))
        if total > 0:
            density = try_count / total * 100
            if density > 15:
                self._add_signal(results, "Error handling", 0.5, 8, f"High try/except density — defensive AI")
            elif density == 0 and total > 20:
                self._add_signal(results, "Error handling", -0.2, 4, "No error handling — reckless human")

    def _check_function_lengths(self, tree: ast.Module, results: dict) -> None:
        func_lengths = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                func_lengths.append((node.end_lineno or 0) - node.lineno)
        if len(func_lengths) > 3:
            mean_len = sum(func_lengths) / len(func_lengths)
            variance = sum((l - mean_len) ** 2 for l in func_lengths) / len(func_lengths)
            std_dev = math.sqrt(variance)
            if mean_len > 0 and std_dev / mean_len < 0.3:
                self._add_signal(results, "Function length uniformity", 0.6, 8, f"Uniform ~{mean_len:.0f} lines — suspiciously consistent")

    def _check_imports(self, tree: ast.Module, lines: list[str], results: dict) -> None:
        imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
        if not imports:
            return
        import_lines = [n.lineno for n in imports]
        spread = max(import_lines) - min(import_lines) if len(import_lines) > 1 else 0
        first_code = None
        for i, l in enumerate(lines):
            s = l.strip()
            if s and not s.startswith(("#", '"', "'")) and not s.startswith(("import", "from")):
                first_code = i
                break
        if first_code is not None and spread > 5:
            self._add_signal(results, "Import structure", -0.5, 6, f"Imports spread over {spread} lines — organic human")
        elif first_code is not None and spread < 2 and len(imports) > 3:
            self._add_signal(results, "Import structure", 0.3, 4, "All imports at top — AI discipline")

    def _check_style_inconsistencies(self, lines: list[str], total: int, results: dict) -> None:
        uses_tabs = any("\t" in l for l in lines)
        trailing_ws = sum(1 for l in lines if l.rstrip() != l and l.strip())
        mixed_indent = sum(
            1 for l in lines
            if l.strip() and "\t" in l[: len(l) - len(l.lstrip())] and "    " in l[: len(l) - len(l.lstrip())]
        )
        if uses_tabs:
            self._add_signal(results, "Uses tabs", -0.3, 4, "Tab user — heathen, but human")
        if mixed_indent > 0:
            self._add_signal(results, "Mixed indentation", -0.6, 8, f"{mixed_indent} lines with mixed tabs/spaces")
        if trailing_ws > total * 0.1:
            self._add_signal(results, "Trailing whitespace", -0.4, 5, "Trailing whitespace — no AI would do this")

    def _check_personal_quirks(self, code: str, results: dict) -> None:
        if re.search(r"\bteh\b|\bfo\b|\btaht\b|\bwokr\b|\bwdith\b|\bfuncton\b", code):
            self._add_signal(results, "Typos in code", -0.8, 12, "Contains typos — definitely human")
        if re.search(r"\bTODO\b|\bFIXME\b|\bHACK\b|\bXXX\b", code):
            self._add_signal(results, "TODOs/FIXMEs", -0.4, 6, "Contains TODOs — organic development")
        if re.search(r".{120,}", code):
            self._add_signal(results, "Line length violations", -0.3, 4, "Lines > 120 chars — casual human")

    def _check_top_level_clutter(self, tree: ast.Module, results: dict) -> None:
        top_level = list(ast.iter_child_nodes(tree))
        if len(top_level) > 15:
            self._add_signal(results, "Top-level clutter", -0.3, 5, f"{len(top_level)} top-level nodes — organic mess")

    def _count_docstrings(self, tree: ast.Module) -> int:
        count = 0
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
                if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                    count += 1
        return count

    # ------------------------------------------------------------------
    # Generic (non-Python) analysis
    # ------------------------------------------------------------------

    def _analyze_generic(self, code: str, results: dict) -> None:
        lines = code.split("\n")
        non_empty = [l for l in lines if l.strip()]
        total = len(non_empty)
        if total == 0:
            return

        c_langs = {"javascript", "typescript", "go", "rust", "c", "cpp", "java", "swift", "kotlin", "scala", "php"}
        comment_chars = ["//", "#", "/*", "--"] if results["lang"] in c_langs else ["#", "//", "--", "%", ";"]
        cr = sum(1 for l in non_empty if any(l.strip().startswith(c) for c in comment_chars)) / total
        if cr > 0.35:
            self._add_signal(results, "Comment density", 0.5, 6, f"{cr:.0%} comments")
        elif cr < 0.05 and total > 10:
            self._add_signal(results, "Comment density", -0.3, 4, "Sparse comments")

        var_pattern = r"\b[a-zA-Z_][a-zA-Z0-9_]*\s*(?==)"
        if results["lang"] in ("javascript", "typescript", "go", "rust", "java"):
            var_pattern = r"(?:let|var|const|val)\s+([a-zA-Z_][a-zA-Z0-9_]*)"
        vars_found = re.findall(var_pattern, code)
        if vars_found:
            avg_len = sum(len(v) for v in vars_found) / len(vars_found)
            if avg_len > 8:
                self._add_signal(results, "Variable length", 0.4, 5, f"Avg {avg_len:.1f} chars — descriptive AI")
            elif avg_len < 3:
                self._add_signal(results, "Variable length", -0.4, 5, "Short vars — human")

        if re.search(r"\bteh\b|\bfo\b|\btaht\b", code, re.I):
            self._add_signal(results, "Typos", -0.7, 10, "Contains typos — human")
        if re.search(r"\bTODO\b|\bFIXME\b|\bHACK\b", code):
            self._add_signal(results, "TODOs", -0.3, 5, "Contains TODOs")

        tw = sum(1 for l in non_empty if l.rstrip() != l)
        if tw > total * 0.1:
            self._add_signal(results, "Trailing whitespace", -0.3, 4, "Human messiness")
