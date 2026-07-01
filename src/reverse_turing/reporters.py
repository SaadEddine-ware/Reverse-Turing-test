"""Report formatters for analysis results."""

from __future__ import annotations

import json


def format_analysis(results: dict, verbose: bool = False) -> str:
    """Format analysis results as text."""
    lines = [
        f"  File:      {results['file']}",
        f"  Language:  {results['lang']}",
        f"  AI Score:  {results['ai_score']:.0f}/100",
        f"  Verdict:   {_colorize_verdict(results['verdict'])}",
    ]

    if verbose:
        lines.append("")
        lines.append("  --- Signal Breakdown ---")
        ai_signals = [s for s in results["signals"] if s["direction"] == "ai"]
        human_signals = [s for s in results["signals"] if s["direction"] == "human"]

        if ai_signals:
            lines.append("  \033[91mAI signals:\033[0m")
            for s in sorted(ai_signals, key=lambda x: -abs(x["value"] * x["weight"])):
                impact = s["value"] * s["weight"]
                bar = "█" * min(20, int(abs(impact) * 2))
                lines.append(f"    +{impact:>5.1f}  {s['name']:<30} {bar}")
                if s["detail"]:
                    lines.append(f"           {s['detail']}")

        if human_signals:
            lines.append("  \033[92mHuman signals:\033[0m")
            for s in sorted(human_signals, key=lambda x: -abs(x["value"] * x["weight"])):
                impact = s["value"] * s["weight"]
                bar = "█" * min(20, int(abs(impact) * 2))
                lines.append(f"    {impact:>+6.1f}  {s['name']:<30} {bar}")
                if s["detail"]:
                    lines.append(f"           {s['detail']}")

    return "\n".join(lines)


def format_compare(results_a: dict, results_b: dict) -> str:
    """Format comparison of two analysis results."""
    sa = results_a["ai_score"]
    sb = results_b["ai_score"]
    lines = [
        f"\n  {'':30} {'File A':>12} {'File B':>12}",
        f"  {'─' * 56}",
        f"  {'AI Score':30} {sa:>6.0f}/100    {sb:>6.0f}/100",
        f"  {'Verdict':30} {results_a['verdict']:>12} {results_b['verdict']:>12}",
    ]

    sigs_a = {s["name"]: s for s in results_a["signals"]}
    sigs_b = {s["name"]: s for s in results_b["signals"]}
    all_sigs = set(sigs_a.keys()) | set(sigs_b.keys())
    if all_sigs:
        lines.append("\n  Signal comparison:")
        for name in sorted(all_sigs):
            a_val = sigs_a[name]["value"] * sigs_a[name]["weight"] if name in sigs_a else 0
            b_val = sigs_b[name]["value"] * sigs_b[name]["weight"] if name in sigs_b else 0
            a_dir = "A" if a_val > 0 else "H" if a_val < 0 else "·"
            b_dir = "A" if b_val > 0 else "H" if b_val < 0 else "·"
            a_bar = "█" * min(15, int(abs(a_val)))
            b_bar = "█" * min(15, int(abs(b_val)))
            lines.append(f"  {name:<30} {a_dir} {a_bar:<15} {b_dir} {b_bar:<15}")

    return "\n".join(lines)


def format_json(results: dict) -> str:
    """Format results as JSON."""
    return json.dumps(results, indent=2)


def _colorize_verdict(verdict: str) -> str:
    colors = {
        "AI": "\033[91mAI-GENERATED\033[0m",
        "Probably AI": "\033[93mProbably AI-Generated\033[0m",
        "Probably Human": "\033[92mProbably Human-Written\033[0m",
        "Human": "\033[92mHuman-Written\033[0m",
    }
    return colors.get(verdict, verdict)
