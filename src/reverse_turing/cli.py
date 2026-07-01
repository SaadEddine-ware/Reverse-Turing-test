"""Command-line interface for reverse-turing."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from reverse_turing import __version__
from reverse_turing.analyzer import Analyzer
from reverse_turing.challenges import CHALLENGES
from reverse_turing.reporters import format_analysis, format_compare, format_json


def cmd_analyze(args: argparse.Namespace) -> int:
    """Analyze a file for AI-likeness."""
    analyzer = Analyzer()
    if args.file == "-":
        code = sys.stdin.read()
        result = analyzer.analyze(code, filename="<stdin>")
    else:
        path = Path(args.file)
        if not path.exists():
            print(f"[!] File not found: {args.file}", file=sys.stderr)
            return 1
        code = path.read_text(encoding="utf-8", errors="ignore")
        result = analyzer.analyze(code, filename=args.file)

    if args.format == "json":
        print(format_json(result))
    else:
        print(format_analysis(result, verbose=args.verbose))
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    """Compare two files."""
    for f in [args.file_a, args.file_b]:
        if not Path(f).exists():
            print(f"[!] File not found: {f}", file=sys.stderr)
            return 1

    analyzer = Analyzer()
    code_a = Path(args.file_a).read_text(encoding="utf-8", errors="ignore")
    code_b = Path(args.file_b).read_text(encoding="utf-8", errors="ignore")
    result_a = analyzer.analyze(code_a, filename=args.file_a)
    result_b = analyzer.analyze(code_b, filename=args.file_b)

    if args.format == "json":
        print(format_json({"file_a": result_a, "file_b": result_b}))
    else:
        print(format_compare(result_a, result_b))
    return 0


def cmd_hunt(args: argparse.Namespace) -> int:
    """Challenge mode — write code that passes as human."""
    if args.list:
        print(f"\n  {'ID':>3}  {'Title':<30} {'Target Score':>13}")
        print(f"  {'─' * 50}")
        for c in CHALLENGES:
            print(f"  {c['id']:>3}  {c['title']:<30} ≤ {c['min_score']:>3}/100 AI score")
        print()
        return 0

    analyzer = Analyzer()
    attempt = 0

    while True:
        c = CHALLENGES[attempt % len(CHALLENGES)]
        if args.id:
            match = [x for x in CHALLENGES if x["id"] == args.id]
            if not match:
                print(f"[!] No challenge with id {args.id}")
                return 1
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
                line = input("  > ")
                lines.append(line)
        except EOFError:
            pass
        except KeyboardInterrupt:
            print("\n  Bye!")
            break

        code = "\n".join(lines)
        if not code.strip():
            print("  [empty, skipping]")
            if args.id:
                break
            attempt += 1
            continue

        result = analyzer.analyze(code, filename="<hunt>")
        passed = result["ai_score"] <= c["min_score"]
        print()
        print(f"  {'─' * 50}")
        print(f"  AI Score: {result['ai_score']:.0f}/100  (target ≤ {c['min_score']})")
        print(f"  Result:   {'PASSED ✓' if passed else 'FAILED ✗'}")
        if passed:
            print("  You write like a human!")
        else:
            print("  Too clean. Be messier.")
        print()

        if args.id:
            break
        attempt += 1

    return 0


def main(argv: list[str] | None = None) -> int:
    """Main entry point for the `reverse-turing` CLI command."""
    parser = argparse.ArgumentParser(
        prog="reverse-turing",
        description="Reverse Turing Test — detect if code is AI or human-written",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  reverse-turing analyze file.py           Analyze a file
  reverse-turing analyze -v file.py        Verbose breakdown
  reverse-turing compare a.py b.py         Compare two files
  reverse-turing hunt                      Challenge mode
  reverse-turing hunt --list               List challenges
""",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="cmd")

    p_analyze = sub.add_parser("analyze", help="Analyze a file for AI-likeness")
    p_analyze.add_argument("file", help="File to analyze (use - for stdin)")
    p_analyze.add_argument("-v", "--verbose", action="store_true", help="Show signal breakdown")
    p_analyze.add_argument("-f", "--format", choices=["text", "json"], default="text", help="Output format")

    p_compare = sub.add_parser("compare", help="Compare two files")
    p_compare.add_argument("file_a", help="First file")
    p_compare.add_argument("file_b", help="Second file")
    p_compare.add_argument("-f", "--format", choices=["text", "json"], default="text", help="Output format")

    p_hunt = sub.add_parser("hunt", help="Challenge mode — write code that passes as human")
    p_hunt.add_argument("--id", type=int, help="Specific challenge ID")
    p_hunt.add_argument("--list", action="store_true", help="List challenges")

    args = parser.parse_args(argv)

    if not args.cmd:
        parser.print_help()
        return 0

    handlers = {"analyze": cmd_analyze, "compare": cmd_compare, "hunt": cmd_hunt}
    return handlers[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
