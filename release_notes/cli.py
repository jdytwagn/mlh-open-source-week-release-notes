"""Command-line interface for the release notes generator."""

import argparse
import sys
from pathlib import Path

from release_notes.generate import ValidationError, load_changes, render_release


def build_parser():
    parser = argparse.ArgumentParser(
        prog="release_notes",
        description=(
            "Generate a Markdown release draft from a JSON list of change records. "
            "Records are grouped, in order, into Features, Fixes, and Docs."
        ),
        epilog=(
            "Each record is a JSON object:\n"
            "  category   required   feature (or features), fix (or fixes), or docs\n"
            "  summary    required   non-empty string\n"
            "  pr         optional   positive integer\n"
            "\n"
            "Example:\n"
            "  python -m release_notes sample/changes.json\n"
            "  python -m release_notes sample/changes.json -o RELEASE.md --title \"1.4.0\""
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "input",
        help="UTF-8 JSON file containing an array of change records",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="PATH",
        help="write Markdown to PATH instead of stdout",
    )
    parser.add_argument(
        "--title",
        default="Release Notes",
        help="heading text (default: %(default)s)",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        records = load_changes(args.input)
        markdown = render_release(records, title=args.title)
    except ValidationError as exc:
        for message in exc.messages:
            print(f"error: {message}", file=sys.stderr)
        return 1

    if args.output:
        destination = Path(args.output)
        try:
            destination.write_text(markdown, encoding="utf-8")
        except OSError as exc:
            reason = exc.strerror or str(exc)
            print(f"error: could not write {destination}: {reason}", file=sys.stderr)
            return 1
        return 0

    sys.stdout.write(markdown)
    return 0
