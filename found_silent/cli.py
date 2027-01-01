"""The `found-silent` command."""

from __future__ import annotations

import argparse
import io
import sys
from collections.abc import Sequence

from emptyproof import api

from found_silent import __version__

DESIGN = "https://github.com/found-empty/found_silent/blob/main/docs/design.md"


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the command. Its exit status: 0, 1 where the project could not be read, 2 for arguments it cannot use."""
    parser, report = _parsers()
    given = parser.parse_args(arguments)
    try:
        analysis = api.analyse(
            given.path,
            exclude=given.exclude,
            auxiliary=given.auxiliary,
            primary=given.primary,
            scored=False,  # pragma: no mutate (None is as false)
        )
    except api.UsageError as error:
        report.error(str(error))
    except OSError as error:
        return _unread(report, error)
    if analysis.error is not None:
        return _unread(report, analysis.error)
    if not sys.stdout.isatty() and isinstance(sys.stdout, io.TextIOWrapper):
        # A report sent to a file is UTF-8, as emptyproof's is, whatever the locale's encoding.
        sys.stdout.reconfigure(encoding="utf-8")  # pragma: no mutate (the name's case is not told apart)
    sys.stdout.write(api.render_silences(analysis, given.format))
    return 0


def _unread(report: argparse.ArgumentParser, error: Exception) -> int:
    """Say that nothing was read, which is no project of no silences; the exit status."""
    print(f"{report.prog}: error: {error}", file=sys.stderr)
    return 1


def _parsers() -> tuple[argparse.ArgumentParser, argparse.ArgumentParser]:
    """The command's parser and its `report` command's."""
    parser = argparse.ArgumentParser(
        prog="found-silent",
        description="Count every way a codebase silences its own checks.",
        epilog=f"The design: {DESIGN}",
    )
    parser.add_argument("--version", action="version", version=f"found-silent {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    summary = "list every silence, with what each reaches"
    report = commands.add_parser("report", help=summary, description=f"{summary.capitalize()}.")
    report.add_argument("path", nargs="?", default=".", help="the project's directory (default: where this runs)")
    report.add_argument("--format", choices=api.FORMATS, default="text", help="how to print it (default: text)")
    # As emptyproof has them.
    report.add_argument("--exclude", action="append", default=[], metavar="DIR", help="leave DIR out; may be repeated")
    report.add_argument(
        "--auxiliary",
        action="append",
        default=[],
        metavar="WHAT",
        help="count this code as auxiliary: a role, a language or a directory; may be repeated",
    )
    report.add_argument(
        "--primary",
        action="append",
        default=[],
        metavar="WHAT",
        help="count only this code as the product's: a language or a directory; not with --auxiliary",
    )
    return parser, report
