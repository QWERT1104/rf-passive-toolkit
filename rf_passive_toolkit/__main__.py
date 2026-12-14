"""Command line for RF sweep tables."""
import argparse
import csv
import sys
from pathlib import Path

from .analysis import analyze, summarize


def main():
    parser = argparse.ArgumentParser(description="Analyze single-ended Touchstone files.")
    parser.add_argument("kind", choices=("capacitor", "inductor", "windings", "line", "hybrid"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--ports", nargs="+", required=True, type=int,
                        help="one-based port order, e.g. near+ near- far+ far- for line")
    parser.add_argument("--short", nargs="+", type=int, default=[],
                        help="line ground ports to short to the reference")
    parser.add_argument("--target", type=int, choices=(-90, 90), default=90,
                        help="hybrid coupled phase relative to through")
    parser.add_argument("--summary", action="store_true", help="finite min, median, max")
    parser.add_argument("-o", "--output", type=Path, help="new CSV file (default stdout)")
    args = parser.parse_args()
    try:
        rows = analyze(args.file, args.kind, args.ports, short=args.short, target=args.target)
        if args.summary:
            rows = summarize(rows)
        stream = args.output.open("x", newline="", encoding="utf-8") if args.output else sys.stdout
        try:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        finally:
            if args.output:
                stream.close()
    except (ValueError, OSError, IndexError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

