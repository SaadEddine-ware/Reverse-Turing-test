"""Challenge mode definitions."""

from __future__ import annotations

CHALLENGES = [
    {
        "id": 1,
        "title": "Write a cursed one-liner",
        "description": "One line of Python that works but looks like a crime against readability.",
        "min_score": 30,
        "hint": "Use walrus operator, nested comprehensions, or lambda tricks.",
    },
    {
        "id": 2,
        "title": "Over-engineer FizzBuzz",
        "description": "Solve FizzBuzz using the most absurd architecture you can imagine.",
        "min_score": 30,
        "hint": "Abstract base classes, strategy pattern, factory, observer...",
    },
    {
        "id": 3,
        "title": "Deliberate bug",
        "description": "Write a function that looks correct but has a subtle bug.",
        "min_score": 25,
        "hint": "Off-by-one, shadowed variable, mutable default arg.",
    },
    {
        "id": 4,
        "title": "Terrible variable names",
        "description": "Working code with the worst variable names imaginable.",
        "min_score": 20,
        "hint": "Themed names (cheese names, Star Wars characters, etc.).",
    },
    {
        "id": 5,
        "title": "Gaslight comments",
        "description": "Function where comments confidently say the wrong thing.",
        "min_score": 25,
        "hint": "Comments that describe different logic than the actual code.",
    },
    {
        "id": 6,
        "title": "Write like a junior",
        "description": "Code that works but looks like a beginner wrote it.",
        "min_score": 15,
        "hint": "No error handling, global variables, inconsistent naming.",
    },
    {
        "id": 7,
        "title": "Maximum entropy",
        "description": "Mix tabs, spaces, short vars, typos, trailing space — go wild.",
        "min_score": 10,
        "hint": "Do everything wrong. Make it work though.",
    },
    {
        "id": 8,
        "title": "The interview problem",
        "description": "Solve a LeetCode-style problem with production-grade over-engineering.",
        "min_score": 40,
        "hint": "Type hints, docstrings, error handling, logging, tests in docstring.",
    },
]
