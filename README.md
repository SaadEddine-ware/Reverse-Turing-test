# Reverse Turing Test

**Detect if code is AI or human-written using AST analysis and stylistic quirks.**

## What It Does

This tool analyzes source code and scores how likely it is to be AI-generated. It examines multiple signals — comment patterns, naming conventions, type annotations, error handling, and stylistic inconsistencies — to determine whether code was written by a human or an AI.

## Why Use It?

- **Code review** — identify AI-generated code in pull requests
- **Education** — understand the stylistic differences between human and AI code
- **Fun** — challenge yourself to write code that passes as human
- **Research** — study patterns in AI-generated vs human-written code

## How It Works

The analyzer examines code through multiple lenses:

### For Python (AST-based)
1. **Parse the AST** — structural analysis of the code
2. **Comment analysis** — AI comments 20-40% of lines; humans vary widely
3. **Docstring coverage** — AI documents everything; humans are inconsistent
4. **Naming patterns** — AI uses long, consistent names; humans use short/chaotic names
5. **Type annotations** — AI annotates everything; humans skip them
6. **Error handling** — AI is defensively typed; humans skip try/except
7. **Function length** — AI writes uniform functions; humans vary wildly
8. **Import structure** — AI groups imports at top; humans spread them
9. **Style inconsistencies** — tabs, trailing whitespace, mixed indentation
10. **Personal quirks** — typos, TODOs, line length violations

### For Other Languages (regex-based)
- Comment patterns for JS/TS/Go/Rust/C/Java
- Variable naming analysis
- Typo detection
- Whitespace analysis

Each signal has a **value** (positive = AI-like, negative = human-like) and a **weight** (how much it matters). The final score is:

```
score = 50 + sum(signal.value * signal.weight)
```

## Scoring

| Score | Verdict | What It Means |
|-------|---------|---------------|
| 60-100 | AI-GENERATED | Very likely written by AI |
| 45-60 | Probably AI-Generated | Tends toward AI patterns |
| 30-45 | Probably Human-Written | Tends toward human patterns |
| 0-30 | Human-Written | Very likely written by a human |

## Installation

```bash
pip install reverse-turing
```

## Quick Start

```bash
# Analyze a file
reverse-turing analyze file.py

# Verbose breakdown
reverse-turing analyze -v file.py

# Compare two files
reverse-turing compare ai_code.py human_code.py

# Challenge mode
reverse-turing hunt
```

## Usage

### Analyze a File

```bash
reverse-turing analyze file.py           # Basic analysis
reverse-turing analyze -v file.py        # Verbose with signal breakdown
reverse-turing analyze -f json file.py   # JSON output
reverse-turing analyze -                 # Read from stdin
```

Example output:
```
  File:      example.py
  Language:  python
  AI Score:  61/100
  Verdict:   AI-GENERATED

  --- Signal Breakdown ---
  AI signals:
    +  8.0  Docstring coverage             ████████████████
           8/7 have docstrings — AI-perfect
    +  3.0  Return type annotations        ██████
           Return types annotated — thorough AI
  Human signals:
      +0.0  Comment density
           Normal
```

### Compare Two Files

```bash
reverse-turing compare a.py b.py
```

Shows side-by-side comparison of AI scores and signal differences.

### Challenge Mode

```bash
reverse-turing hunt              # Start challenge mode
reverse-turing hunt --list       # List all challenges
reverse-turing hunt --id 3       # Specific challenge
```

Challenges include:
1. Write a cursed one-liner
2. Over-engineer FizzBuzz
3. Write a deliberate bug
4. Terrible variable names
5. Gaslight comments
6. Write like a junior
7. Maximum entropy
8. The interview problem

## Python API

```python
from reverse_turing import Analyzer

a = Analyzer()
result = a.analyze(code, filename="example.py")

print(result["ai_score"])   # 0-100
print(result["verdict"])    # "AI", "Probably AI", etc.
print(result["signals"])    # List of detection signals
```

## Signal Reference

### AI Signals (positive value)
| Signal | Weight | What It Means |
|--------|--------|---------------|
| Docstring coverage | 10 | Nearly every function has a docstring |
| Naming patterns | 12 | Long, consistent variable names |
| Type annotations | 10 | Arguments and returns are annotated |
| Error handling | 8 | Lots of try/except blocks |
| Function length uniformity | 8 | All functions are similar length |
| Import structure | 4 | All imports at top, neatly organized |
| Return type annotations | 6 | Functions have return type hints |

### Human Signals (negative value)
| Signal | Weight | What It Means |
|--------|--------|---------------|
| Typos in code | 12 | Contains "teh", "taht", etc. |
| TODOs/FIXMEs | 6 | Contains TODO comments |
| Mixed indentation | 8 | Tabs and spaces mixed |
| Single-letter variables | 10 | Lots of `x`, `i`, `j` |
| No docstrings | 6 | Functions lack documentation |
| Trailing whitespace | 5 | Lines end with spaces |
| Line length violations | 4 | Lines over 120 chars |

## Architecture

```
src/reverse_turing/
  __init__.py      Public API
  analyzer.py      Core analysis engine (AST + regex)
  challenges.py    Challenge mode definitions
  reporters.py     Text/JSON formatters
  cli.py           CLI entry point
tests/
  fixtures/        Sample AI and human code
  test_analyzer.py Analyzer tests
  test_cli.py      CLI tests
  test_reporters.py Report tests
```

## Limitations

- The tool analyzes stylistic patterns, not actual AI model outputs
- A human can write code that scores as "AI" if they follow best practices consistently
- An AI can produce "human-like" code if prompted to include typos and inconsistencies
- The scoring is heuristic — treat results as signals, not definitive answers

## License

GPLv3
