<p align="center">
  <img src="./assets/reverse-turing-test-banner.svg" alt="Reverse Turing Test: heuristic AI versus human code scoring using AST and style signals" width="100%">
</p>

<p align="center">
  <strong>Score source code for AI-like style, with the signals shown openly.</strong>
</p>

<p align="center">
  <img alt="Version 1.0.0" src="https://img.shields.io/badge/version-v1.0.0-bd93f9?style=for-the-badge&labelColor=0d1117">
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-28c840?style=for-the-badge&labelColor=0d1117">
  <img alt="Standard library only" src="https://img.shields.io/badge/dependencies-stdlib%20only-febc2e?style=for-the-badge&labelColor=0d1117">
  <img alt="License GPL-3.0" src="https://img.shields.io/badge/license-GPL--3.0-ff2e88?style=for-the-badge&labelColor=0d1117">
  <img alt="Heuristic" src="https://img.shields.io/badge/analysis-heuristic-8b949e?style=for-the-badge&labelColor=0d1117">
</p>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#what-it-does">What it does</a> •
  <a href="#install">Install</a> •
  <a href="#usage">Usage</a> •
  <a href="#scoring">Scoring</a> •
  <a href="#limitations">Limitations</a> •
  <a href="#troubleshooting">Troubleshooting</a> •
  <a href="#development">Development</a>
</p>

---

## Overview

**Reverse Turing Test** analyzes a source file and reports how closely its style matches patterns commonly associated with AI-generated code. Python files are inspected with the AST; other supported extensions use lighter regex-based checks. Each signal contributes a weighted positive or negative value to a score from 0 to 100.

This is a heuristic experiment, not an authorship checker. Use the result as a prompt for review, not as a verdict about who wrote the code.

<p align="center">
  <img src="./assets/reverse-turing-test-demo.svg" alt="Terminal analysis output showing an AI score, verdict, and verbose signal breakdown" width="900">
</p>

<details>
<summary><strong>Text transcript</strong></summary>

```text
$ reverse-turing analyze example.py
  File:      example.py
  Language:  python
  AI Score:  61/100
  Verdict:   AI-GENERATED

$ reverse-turing analyze -v example.py
  --- Signal Breakdown ---
  AI signals:
    +8.0  Docstring coverage
    +3.0  Return type annotations
```

</details>

## What it does

- **Python AST analysis** - checks comments, docstrings, naming, annotations, try/except density, function length uniformity, import placement, indentation, typos, TODOs, and top-level clutter.
- **Other languages** - regex-based checks for comment density, variable naming, typos, TODO markers, and trailing whitespace based on the file extension.
- **Weighted scoring** - starts at 50 and adds `signal.value * signal.weight`, clamped to the 0-100 range.
- **Verbose breakdown** - shows which signals pushed the score toward AI or human patterns and why.
- **Comparison** - reports two files side by side with their differing signals.
- **Challenge mode** - eight prompts ask you to write code that scores as human.
- **Text or JSON output** - `-f text` for people, `-f json` for scripts; `-` reads from stdin.

## Why use it

- **Code review** - surface a style signal worth discussing in a pull request.
- **Education** - see which habits the heuristic treats as "AI-perfect" or "human chaos".
- **Research** - inspect the individual signals instead of trusting a single number.
- **Fun** - try the `hunt` challenges and see if your code passes as human.

## Install

### Requirements

| Requirement | Details |
|---|---|
| Python | 3.9+ (`requires-python` in `pyproject.toml`) |
| Dependencies | None at runtime; uses `ast`, `re`, `json`, and `pathlib` from the standard library |
| Package index | Not currently published on PyPI; install from source |

### From source

```bash
git clone https://github.com/SaadEddine-ware/Reverse-Turing-test.git
cd Reverse-Turing-test
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
reverse-turing --version
```

## Usage

```bash
# Analyze a file
reverse-turing analyze example.py

# Show every contributing signal
reverse-turing analyze -v example.py

# Machine-readable output
reverse-turing analyze -f json example.py

# Read from stdin
cat example.py | reverse-turing analyze -

# Compare two files
reverse-turing compare ai_code.py human_code.py

# Challenge mode
reverse-turing hunt --list
reverse-turing hunt --id 3
reverse-turing hunt
```

`hunt` prompts for code on stdin (Ctrl+D to finish on Unix, Ctrl+C to quit). In loop mode it advances through the eight challenges and checks each attempt against that challenge's target score. The eight prompts are: cursed one-liner, over-engineered FizzBuzz, deliberate bug, terrible variable names, gaslight comments, junior-style code, maximum entropy, and the interview problem.

### Python API

```python
from reverse_turing import Analyzer

result = Analyzer().analyze(code, filename="example.py")

print(result["ai_score"])  # 0-100
print(result["verdict"])   # "AI", "Probably AI", "Probably Human", or "Human"
print(result["signals"])   # list of weighted signal dicts
```

The result also includes `file` and `lang` (the language inferred from the filename extension).

## Scoring

| Score | Verdict | Meaning in this tool |
|---|---|---|
| `> 60` | AI-GENERATED | Strongly matches the AI-style heuristics |
| `> 45` | Probably AI-Generated | Leans toward AI patterns |
| `> 30` | Probably Human-Written | Leans toward human patterns |
| `<= 30` | Human-Written | Strongly matches the human-style heuristics |

### Selected Python signals

| Signal | Direction | Weight | What triggers it |
|---|---|---:|---|
| Docstring coverage | AI | 10 | At least 80 percent of functions and classes documented |
| Naming patterns | AI | 12 | Long, consistent names and few single-letter variables |
| Type annotations | AI | 10 | Most arguments annotated |
| Comment density | AI | 8 | More than 35 percent of non-empty lines are comments |
| Error handling | AI | 8 | High `try`/`except` density |
| Function length uniformity | AI | 8 | Low variance in function lengths |
| Typos in code | Human | 12 | Words such as `teh`, `taht`, or `functon` |
| Mixed indentation | Human | 8 | Tabs and spaces mixed in the same indent |
| TODOs/FIXMEs | Human | 6 | TODO, FIXME, HACK, or XXX markers |
| Trailing whitespace | Human | 5 | More than 10 percent of lines end in whitespace |
| Top-level clutter | Human | 5 | More than 15 top-level AST nodes |

Signals with a neutral value still appear in verbose output. Non-Python files use a smaller set: comment density, variable length, typos, TODOs, and trailing whitespace.

## Behavior notes

- Language detection uses the filename extension; unknown extensions fall back to generic regex analysis.
- A Python file with a syntax error falls back to the generic analyzer instead of failing the command.
- Verbose output groups signals by direction and sorts them by absolute contribution.
- JSON output uses `file`, `lang`, `ai_score`, `verdict`, and `signals` keys; the short verdict labels differ from the colored text report labels.
- `analyze` returns exit code 0 for a completed analysis and 1 when the input file does not exist.

## Limitations

- The tool recognizes style patterns, not the origin of code, and does not call any model or external service.
- A human who follows best practices consistently will look "AI" to these heuristics.
- An AI can be prompted to add typos, TODOs, and inconsistent formatting and score as "human".
- Scores are signals for discussion. Do not use them as evidence of authorship or as an automated gate.

## Troubleshooting

<details>
<summary><strong>File not found</strong></summary>

`analyze` and `compare` check paths before reading them and print `[!] File not found`. Use a path relative to the current directory or an absolute path.

</details>

<details>
<summary><strong>Language shows as unknown</strong></summary>

Language is inferred from the filename suffix. Extensions such as `.py`, `.js`, `.ts`, `.go`, `.rs`, `.java`, `.sh`, and many others are mapped; anything else gets the generic regex analysis. Use a file with a recognized extension if you want the mapping applied.

</details>

<details>
<summary><strong>Python output looks too simple</strong></summary>

The analyzer only parses valid Python with `ast.parse`. If parsing fails, it silently uses the generic checks. Add `-v` to see which signals were actually produced.

</details>

<details>
<summary><strong>Using the tool in a script</strong></summary>

Use `reverse-turing analyze -f json <file>` and read `ai_score` and `signals` from the JSON document. The command exits with 0 for a completed analysis regardless of score.

</details>

## Development

```bash
git clone https://github.com/SaadEddine-ware/Reverse-Turing-test.git
cd Reverse-Turing-test
python -m pip install -e .
python -m pytest tests -q
```

Tests use sample AI and human code in `tests/fixtures/` and cover the analyzer, reporters, and CLI. There is no CI workflow in this repository.

## License

GPL-3.0-or-later as declared in `pyproject.toml`. No LICENSE file is present in the repository; check the project metadata before reuse.
