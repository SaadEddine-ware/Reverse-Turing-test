#!/usr/bin/env python3
"""Reverse Turing test — analyzes code and scores how likely it's AI-written.

Analyzes AST, naming, comments, structure, and stylistic quirks.
Can also run challenges where you try to write code that passes as human.

Usage:
  python3 turing.py analyze file.py          Analyze a file
  python3 turing.py analyze -                Read from stdin
  python3 turing.py analyze -v file.py       Verbose breakdown
  python3 turing.py compare a.py b.py        Compare two files
  python3 turing.py hunt                     Challenge mode
  python3 turing.py hunt --list              List challenges
"""

import ast
import os
import sys
import re
import argparse
import textwrap
import math
from pathlib import Path
from collections import Counter, defaultdict


class Analyzer:
    # Signals weighted by confidence
    SIGNALS = []

    def analyze(self, code, filename='<unknown>'):
        lang = self._detect_language(filename, code)
        results = {'file': filename, 'lang': lang, 'ai_score': 0,
                   'signals': [], 'mutations': 0}
        if lang == 'python':
            self._analyze_python(code, results)
        else:
            self._analyze_generic(code, results)
        # Weighted score 0-100
        score = sum(s['weight'] * s['value'] for s in results['signals'])
        results['ai_score'] = max(0, min(100, 50 + score))
        results['verdict'] = 'AI' if results['ai_score'] > 60 else \
                             'Probably AI' if results['ai_score'] > 45 else \
                             'Probably Human' if results['ai_score'] > 30 else \
                             'Human'
        return results

    def _detect_language(self, filename, code):
        ext = Path(filename).suffix.lower()
        ext_map = {
            '.py': 'python', '.js': 'javascript', '.ts': 'typescript',
            '.go': 'go', '.rs': 'rust', '.c': 'c', '.cpp': 'cpp',
            '.h': 'c', '.hpp': 'cpp', '.java': 'java', '.rb': 'ruby',
            '.php': 'php', '.swift': 'swift', '.kt': 'kotlin',
            '.scala': 'scala', '.sh': 'bash', '.bash': 'bash',
            '.zsh': 'bash', '.pl': 'perl', '.lua': 'lua',
            '.r': 'r', '.m': 'matlab', '.sql': 'sql',
        }
        return ext_map.get(ext, 'unknown')

    def _add_signal(self, results, name, value, weight, detail=''):
        results['signals'].append({
            'name': name, 'value': value, 'weight': weight,
            'direction': 'ai' if value > 0 else 'human',
            'detail': detail,
        })

    def _analyze_python(self, code, results):
        try:
            tree = ast.parse(code)
        except SyntaxError:
            self._analyze_generic(code, results)
            return

        lines = code.split('\n')
        non_empty = [l for l in lines if l.strip()]
        total_lines = len(non_empty)
        if total_lines == 0:
            return

        # --- 1. Comment analysis ---
        comment_lines = 0
        for l in lines:
            stripped = l.strip()
            if stripped.startswith('#') or stripped.startswith('"""') or stripped.startswith("'''"):
                comment_lines += 1
        comment_ratio = comment_lines / total_lines if total_lines else 0

        # AI tends to comment 20-40% of lines; humans are sparser or heavier depending on style
        if comment_ratio > 0.35:
            self._add_signal(results, 'Comment density', 0.6, 8,
                             f'{comment_ratio:.0%} of lines are comments')
        elif comment_ratio < 0.05 and total_lines > 10:
            self._add_signal(results, 'Comment density', -0.4, 6,
                             f'Only {comment_ratio:.0%} comments — human-like sparsity')
        else:
            self._add_signal(results, 'Comment density', 0, 2, 'Normal')

        # --- 2. Docstring fanaticism ---
        docstrings = self._count_docstrings(tree)
        func_count = len([n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)])
        class_count = len([n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)])
        targets = func_count + class_count
        if targets > 0 and docstrings >= targets * 0.8:
            self._add_signal(results, 'Docstring coverage', 0.8, 10,
                             f'{docstrings}/{targets} have docstrings — AI-perfect')
        elif targets > 0 and docstrings == 0 and targets > 2:
            self._add_signal(results, 'Docstring coverage', -0.5, 6,
                             f'0/{targets} docstrings — lazy human')
        else:
            self._add_signal(results, 'Docstring coverage', 0, 2, 'Inconsistent')

        # --- 3. Variable naming entropy ---
        names = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id != '_']
        if names:
            name_lengths = [len(n) for n in names]
            avg_len = sum(name_lengths) / len(name_lengths)

            # Count single-letter vars and their reuse
            single_letter = [n for n in names if len(n) == 1]
            sl_ratio = len(single_letter) / len(names)

            # Measure naming consistency (are they all snake_case?)
            snake = sum(1 for n in names if re.match(r'^[a-z][a-z0-9_]*$', n))
            camel = sum(1 for n in names if re.match(r'^[a-z]+[A-Z][a-zA-Z0-9]*$', n))
            screaming = sum(1 for n in names if re.match(r'^[A-Z][A-Z0-9_]*$', n))
            total_typed = snake + camel + screaming
            dominant_style_ratio = max(snake, camel, screaming) / total_typed if total_typed else 0

            # AI tends to have longer names, high consistency, few single-letter
            if avg_len > 7 and dominant_style_ratio > 0.9 and sl_ratio < 0.05:
                self._add_signal(results, 'Naming patterns', 0.7, 12,
                                 f'Long names ({avg_len:.1f} avg), ultra-consistent, no single-letter vars')
            elif sl_ratio > 0.15:
                self._add_signal(results, 'Naming patterns', -0.6, 10,
                                 f'{sl_ratio:.0%} single-letter vars — human chaos')
            elif avg_len < 4:
                self._add_signal(results, 'Naming patterns', -0.3, 6,
                                 f'Short names ({avg_len:.1f} avg) — terse human')
            else:
                self._add_signal(results, 'Naming patterns', 0, 3, 'Normal')

        # --- 4. Type annotations ---
        # Count annotated function args and return types
        annotated_args = 0
        total_args = 0
        annotated_returns = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if node.returns:
                    annotated_returns += 1
                for arg in node.args.args + node.args.kwonlyargs:
                    total_args += 1
                    if arg.annotation:
                        annotated_args += 1
        if total_args > 0:
            ann_ratio = annotated_args / total_args
            if ann_ratio > 0.8:
                self._add_signal(results, 'Type annotations', 0.7, 10,
                                 f'{ann_ratio:.0%} args annotated — AI-perfect discipline')
            elif ann_ratio < 0.2 and total_args > 5:
                self._add_signal(results, 'Type annotations', -0.3, 5,
                                 f'Only {ann_ratio:.0%} annotated — human laziness')

        # --- 5. Error handling density ---
        try_count = len([n for n in ast.walk(tree) if isinstance(n, ast.Try)])
        if total_lines > 0:
            try_density = try_count / total_lines * 100
            if try_density > 15:
                self._add_signal(results, 'Error handling', 0.5, 8,
                                 f'{try_density:.0%} of lines are try/except — defensive AI')
            elif try_density == 0 and total_lines > 20:
                self._add_signal(results, 'Error handling', -0.2, 4,
                                 'No error handling at all — reckless human')

        # --- 6. Function length distribution ---
        func_lengths = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                end = node.end_lineno or 0
                start = node.lineno
                func_lengths.append(end - start)
        if func_lengths:
            mean_len = sum(func_lengths) / len(func_lengths)
            variance = sum((l - mean_len) ** 2 for l in func_lengths) / len(func_lengths)
            std_dev = math.sqrt(variance)
            # Low std_dev relative to mean = AI writes uniform-length functions
            if mean_len > 0 and std_dev / mean_len < 0.3 and len(func_lengths) > 3:
                self._add_signal(results, 'Function length uniformity', 0.6, 8,
                                 f'All functions ~{mean_len:.0f}±{std_dev:.0f} lines — suspiciously uniform')

        # --- 7. Imports ---
        imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
        if imports:
            import_lines = [n.lineno for n in imports]
            import_spread = max(import_lines) - min(import_lines) if len(import_lines) > 1 else 0
            # AI groups imports at top; humans spread them
            first_code_line = None
            for i, l in enumerate(lines):
                stripped = l.strip()
                if stripped and not stripped.startswith('#') and not stripped.startswith('"') and not stripped.startswith("'"):
                    if not any(l.strip().startswith(w) for w in ['import', 'from']):
                        first_code_line = i
                        break
            if first_code_line is not None and import_spread > 5:
                self._add_signal(results, 'Import structure', -0.5, 6,
                                 f'Imports spread over {import_spread} lines — organic human')
            elif first_code_line is not None and import_spread < 2 and len(imports) > 3:
                self._add_signal(results, 'Import structure', 0.3, 4,
                                 'All imports neatly at top — AI discipline')

        # --- 8. Stylistic inconsistency ---
        lines_with_tabs = sum(1 for l in lines if '\t' in l)
        uses_tabs = lines_with_tabs > 0
        lines_with_trailing_space = sum(1 for l in lines if l.rstrip() != l and l.strip())
        inconsistent_indent = 0
        for l in lines:
            stripped = l.lstrip()
            if stripped:
                indent = l[:len(l) - len(stripped)]
                if '\t' in indent and '    ' in indent:
                    inconsistent_indent += 1
        if uses_tabs:
            self._add_signal(results, 'Uses tabs', -0.3, 4, 'Tab user — heathen, but human')
        if inconsistent_indent > 0:
            self._add_signal(results, 'Mixed indentation', -0.6, 8,
                             f'{inconsistent_indent} lines with mixed tabs/spaces — gloriously chaotic')
        if lines_with_trailing_space > total_lines * 0.1:
            self._add_signal(results, 'Trailing whitespace', -0.4, 5,
                             'Trailing whitespace everywhere — no AI would do this')

        # --- 9. Return type annotation rate ---
        if func_count > 0:
            ret_ratio = annotated_returns / func_count
            if ret_ratio > 0.7:
                self._add_signal(results, 'Return type annotations', 0.5, 6,
                                 f'{ret_ratio:.0%} functions have return types — thorough AI')

        # --- 10. Personal quirks (anti-signals: things AI would never do) ---
        if re.search(r'\bteh\b|\bfo\b|\btaht\b|\bwokr\b|\bwdith\b|\bfuncton\b', code):
            self._add_signal(results, 'Typos in code', -0.8, 12, 'Contains obvious typos — definitely human')
        if re.search(r'\bTODO\b|\bFIXME\b|\bHACK\b|\bXXX\b', code):
            self._add_signal(results, 'TODOs/FIXMEs', -0.4, 6, 'Contains TODOs — organic development')
        if re.search(r'.{120,}', code):
            self._add_signal(results, 'Line length violations', -0.3, 4,
                             'Lines > 120 chars — no AI would break PEP 8 so casually')

        # --- 11. Number of top-level statements (AI writes fewer, more organized) ---
        top_level = list(ast.iter_child_nodes(tree))
        if len(top_level) > 15:
            self._add_signal(results, 'Top-level clutter', -0.3, 5,
                             f'{len(top_level)} top-level nodes — organic mess')

    def _count_docstrings(self, tree):
        count = 0
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
                if (node.body and isinstance(node.body[0], ast.Expr)
                        and isinstance(node.body[0].value, ast.Constant)):
                    count += 1
        return count

    def _analyze_generic(self, code, results):
        """Generic analysis for non-Python files using regex heuristics."""
        lines = code.split('\n')
        non_empty = [l for l in lines if l.strip()]
        total = len(non_empty)
        if total == 0:
            return

        # Comment ratio
        comment_markers = results['lang'] in ('javascript', 'typescript', 'go', 'rust', 'c',
                                               'cpp', 'java', 'swift', 'kotlin', 'scala', 'php')
        comment_chars = ['//', '#', '/*', '--'] if comment_markers else ['#', '//', '--', '%', ';']
        comment_lines = sum(1 for l in lines if l.strip() and any(l.strip().startswith(c) for c in comment_chars))
        cr = comment_lines / total if total else 0
        if cr > 0.35:
            self._add_signal(results, 'Comment density', 0.5, 6, f'{cr:.0%} comments')
        elif cr < 0.05 and total > 10:
            self._add_signal(results, 'Comment density', -0.3, 4, 'Sparse comments')

        # Variable name analysis (generic)
        var_pattern = r'\b[a-zA-Z_][a-zA-Z0-9_]*\s*(?==)'
        if results['lang'] in ('javascript', 'typescript', 'go', 'rust', 'java'):
            var_pattern = r'(?:let|var|const|val|var|let\s+mut)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
        vars_found = re.findall(var_pattern, code)
        if vars_found:
            avg_len = sum(len(v) for v in vars_found) / len(vars_found)
            if avg_len > 8:
                self._add_signal(results, 'Variable length', 0.4, 5, f'Avg {avg_len:.1f} chars — descriptive AI style')
            elif avg_len < 3:
                self._add_signal(results, 'Variable length', -0.4, 5, 'Short vars — human')

        # Typos
        if re.search(r'\bteh\b|\bfo\b|\btaht\b', code, re.I):
            self._add_signal(results, 'Typos', -0.7, 10, 'Contains typos — human')
        if re.search(r'\bTODO\b|\bFIXME\b|\bHACK\b', code):
            self._add_signal(results, 'TODOs', -0.3, 5, 'Contains TODOs')

        # Trailing whitespace
        tw = sum(1 for l in lines if l.rstrip() != l and l.strip())
        if tw > total * 0.1:
            self._add_signal(results, 'Trailing whitespace', -0.3, 4, 'Human messiness')


def print_analysis(results, verbose=False):
    score = results['ai_score']
    verdict = results['verdict']

    print(f"  File:      {results['file']}")
    print(f"  Language:  {results['lang']}")
    print(f"  AI Score:  {score:.0f}/100")
    print(f"  Verdict:   ", end='')
    if verdict == 'AI':
        print('\033[91mAI-GENERATED\033[0m')
    elif verdict == 'Probably AI':
        print('\033[93mProbably AI-Generated\033[0m')
    elif verdict == 'Probably Human':
        print('\033[92mProbably Human-Written\033[0m')
    else:
        print('\033[92mHuman-Written\033[0m')

    if verbose:
        print(f"\n  --- Signal Breakdown ---")
        ai_signals = [s for s in results['signals'] if s['direction'] == 'ai']
        human_signals = [s for s in results['signals'] if s['direction'] == 'human']
        if ai_signals:
            print(f"  \033[91mAI signals:\033[0m")
            for s in sorted(ai_signals, key=lambda x: -abs(x['value'] * x['weight'])):
                impact = s['value'] * s['weight']
                bar = '■' * min(20, int(abs(impact) * 2))
                print(f"    +{impact:>5.1f}  {s['name']:<30} {bar}")
                if s['detail']:
                    print(f"           {s['detail']}")
        if human_signals:
            print(f"  \033[92mHuman signals:\033[0m")
            for s in sorted(human_signals, key=lambda x: -abs(x['value'] * x['weight'])):
                impact = s['value'] * s['weight']
                bar = '■' * min(20, int(abs(impact) * 2))
                print(f"    {impact:>+6.1f}  {s['name']:<30} {bar}")
                if s['detail']:
                    print(f"           {s['detail']}")
        neutral = [s for s in results['signals'] if s['direction'] == 'neutral']
        if neutral:
            print(f"  \033[90mNeutral:\033[0m")
            for s in neutral:
                print(f"    {s['name']:<38} {s['detail']}")


def print_compare(results_a, results_b):
    sa = results_a['ai_score']
    sb = results_b['ai_score']
    print(f"\n  {'':30} {'File A':>12} {'File B':>12}")
    print(f"  {'─'*56}")
    print(f"  {'AI Score':30} {sa:>6.0f}/100    {sb:>6.0f}/100")
    print(f"  {'Verdict':30} {results_a['verdict']:>12} {results_b['verdict']:>12}")

    # Compare signals
    sigs_a = {s['name']: s for s in results_a['signals']}
    sigs_b = {s['name']: s for s in results_b['signals']}
    all_sigs = set(sigs_a.keys()) | set(sigs_b.keys())
    if all_sigs:
        print(f"\n  Signal comparison:")
        for name in sorted(all_sigs):
            a_val = sigs_a[name]['value'] * sigs_a[name]['weight'] if name in sigs_a else 0
            b_val = sigs_b[name]['value'] * sigs_b[name]['weight'] if name in sigs_b else 0
            a_dir = 'A' if a_val > 0 else 'H' if a_val < 0 else '·'
            b_dir = 'A' if b_val > 0 else 'H' if b_val < 0 else '·'
            a_bar = '■' * min(15, int(abs(a_val)))
            b_bar = '■' * min(15, int(abs(b_val)))
            print(f"  {name:<30} {a_dir} {a_bar:<15} {b_dir} {b_bar:<15}")


# ---- Challenge Mode ----

CHALLENGES = [
    {
        'id': 1,
        'title': 'Write a cursed one-liner',
        'description': 'One line of Python that works but looks like a crime against readability.',
        'min_score': 30,
        'hint': 'Use walrus operator, nested comprehensions, or lambda tricks.',
    },
    {
        'id': 2,
        'title': 'Over-engineer FizzBuzz',
        'description': 'Solve FizzBuzz using the most absurd architecture you can imagine.',
        'min_score': 30,
        'hint': 'Abstract base classes, strategy pattern, factory, observer...',
    },
    {
        'id': 3,
        'title': 'Deliberate bug',
        'description': 'Write a function that looks correct but has a subtle bug.',
        'min_score': 25,
        'hint': 'Off-by-one, shadowed variable, mutable default arg.',
    },
    {
        'id': 4,
        'title': 'Terrible variable names',
        'description': 'Working code with the worst variable names imaginable.',
        'min_score': 20,
        'hint': 'Themed names (cheese names, Star Wars characters, etc.).',
    },
    {
        'id': 5,
        'title': 'Gaslight comments',
        'description': 'Function where comments confidently say the wrong thing.',
        'min_score': 25,
        'hint': 'Comments that describe different logic than the actual code.',
    },
    {
        'id': 6,
        'title': 'Write like a junior',
        'description': 'Code that works but looks like a beginner wrote it.',
        'min_score': 15,
        'hint': 'No error handling, global variables, inconsistent naming.',
    },
    {
        'id': 7,
        'title': 'Maximum entropy',
        'description': 'Mix tabs, spaces, short vars, typos, trailing space — go wild.',
        'min_score': 10,
        'hint': 'Do everything wrong. Make it work though.',
    },
    {
        'id': 8,
        'title': 'The interview problem',
        'description': 'Solve a LeetCode-style problem with production-grade over-engineering.',
        'min_score': 40,
        'hint': 'Type hints, docstrings, error handling, logging, tests in docstring.',
    },
]


def cmd_hunt(args):
    if args.list:
        print(f"\n  {'ID':>3}  {'Title':<30} {'Target Score':>13}")
        print(f"  {'─'*50}")
        for c in CHALLENGES:
            print(f"  {c['id']:>3}  {c['title']:<30} ≤ {c['min_score']:>3}/100 AI score")
        print()
        return

    import tempfile
    analyzer = Analyzer()
    score = 0
    attempt = 0

    while True:
        c = CHALLENGES[attempt % len(CHALLENGES)]
        if args.id:
            match = [x for x in CHALLENGES if x['id'] == args.id]
            if not match:
                print(f"[!] No challenge with id {args.id}")
                return
            c = match[0]
        print(f"\n  ╔══ CHALLENGE {c['id']}: {c['title']} ═══╗")
        print(f"  ║  {c['description']}")
        print(f"  ║  Target: ≤ {c['min_score']}/100 AI score")
        print(f"  ║  Hint: {c['hint']}")
        print(f"  ╚══════════════════════════════════╝")
        print(f"\n  Write your code (Ctrl+D when done, Ctrl+C to quit):")
        print()

        lines = []
        try:
            while True:
                line = input('  > ')
                lines.append(line)
        except EOFError:
            pass
        except KeyboardInterrupt:
            print('\n  Bye!')
            break

        code = '\n'.join(lines)
        if not code.strip():
            print('  [empty, skipping]')
            if args.id:
                break
            attempt += 1
            continue

        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            f.flush()
            result = analyzer.analyze(code, filename=f.name)
            os.unlink(f.name)

        passed = result['ai_score'] <= c['min_score']
        print()
        print(f"  {'─'*50}")
        print(f"  AI Score: {result['ai_score']:.0f}/100  (target ≤ {c['min_score']})")
        print(f"  Result:   {'PASSED ✓' if passed else 'FAILED ✗'}")
        if passed:
            print(f"  You write like a human!")
        else:
            print(f"  Too clean. Be messier.")
        print()

        if args.id:
            break
        attempt += 1


def main():
    parser = argparse.ArgumentParser(
        description='Reverse Turing Test — detect if code is AI or human-written',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              python3 turing.py analyze file.py
              python3 turing.py analyze -v file.py
              python3 turing.py analyze - < file.py
              python3 turing.py compare a.py b.py
              python3 turing.py hunt
              python3 turing.py hunt --id 3
        """))
    sub = parser.add_subparsers(dest='cmd')

    p_analyze = sub.add_parser('analyze', help='Analyze a file for AI-likeness')
    p_analyze.add_argument('file', help='File to analyze (use - for stdin)')
    p_analyze.add_argument('-v', '--verbose', action='store_true', help='Show signal breakdown')

    p_compare = sub.add_parser('compare', help='Compare two files')
    p_compare.add_argument('file_a', help='First file')
    p_compare.add_argument('file_b', help='Second file')

    p_hunt = sub.add_parser('hunt', help='Challenge mode — write code that passes as human')
    p_hunt.add_argument('--id', type=int, help='Specific challenge ID')
    p_hunt.add_argument('--list', action='store_true', help='List challenges')

    args = parser.parse_args()

    if args.cmd == 'analyze':
        analyzer = Analyzer()
        if args.file == '-':
            code = sys.stdin.read()
            result = analyzer.analyze(code, filename='<stdin>')
        else:
            if not os.path.exists(args.file):
                print(f"[!] File not found: {args.file}")
                sys.exit(1)
            code = Path(args.file).read_text()
            result = analyzer.analyze(code, filename=args.file)
        print_analysis(result, verbose=args.verbose)

    elif args.cmd == 'compare':
        if not os.path.exists(args.file_a):
            print(f"[!] File not found: {args.file_a}"); sys.exit(1)
        if not os.path.exists(args.file_b):
            print(f"[!] File not found: {args.file_b}"); sys.exit(1)
        analyzer = Analyzer()
        code_a = Path(args.file_a).read_text()
        code_b = Path(args.file_b).read_text()
        result_a = analyzer.analyze(code_a, filename=args.file_a)
        result_b = analyzer.analyze(code_b, filename=args.file_b)
        print_compare(result_a, result_b)

    elif args.cmd == 'hunt':
        cmd_hunt(args)

    else:
        parser.print_help()


if __name__ == '__main__':
    main()
