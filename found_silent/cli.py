"""The `found-silent` command."""

from __future__ import annotations

import argparse
import io
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from emptyproof import api

from found_silent import __version__

DESIGN = "https://github.com/found-empty/found_silent/blob/main/docs/design.md"


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the command. Its exit status: 0; 1 where the project could not be read, or `check` fails; 2 for arguments
    it cannot use, a baseline that is none among them."""
    parser, commands = _parsers()
    given = parser.parse_args(arguments)
    command = commands[given.command]
    try:
        analysis = api.analyse(
            given.path,
            exclude=given.exclude,
            auxiliary=given.auxiliary,
            primary=given.primary,
            scored=False,  # pragma: no mutate (None is as false)
        )
    except api.UsageError as error:
        command.error(str(error))
    except OSError as error:
        return _failed(command, error)
    if analysis.error is not None:
        return _failed(command, analysis.error)
    return _RUN[given.command](analysis, given, command)


def _report(analysis: api.Analysis, given: argparse.Namespace, _: argparse.ArgumentParser) -> int:
    if not sys.stdout.isatty() and isinstance(sys.stdout, io.TextIOWrapper):
        # A report sent to a file is UTF-8, as emptyproof's is, whatever the locale's encoding.
        sys.stdout.reconfigure(encoding="utf-8")  # pragma: no mutate (the name's case is not told apart)
    sys.stdout.write(api.render_silences(analysis, given.format))
    return 0


def _check(analysis: api.Analysis, given: argparse.Namespace, command: argparse.ArgumentParser) -> int:
    """The ratchet (docs/design.md): fail where a count rose above the baseline's, or something was not read."""
    now = api.silence_counts(api.silences(analysis))
    file = Path(given.baseline)
    before = _baseline(file, command, starting=given.update)
    for missed in now.incomplete:
        at = f"{missed.path}:{missed.line}"
        _say(command, f"{at}: {missed.subject} not read ({missed.reason}): may hide {missed.hides}")
    if now.incomplete and not given.allow_unknown:
        _say(command, "what was not read may hide silences; --allow-unknown checks the rest")
        return 1
    if before is None:
        return _written(file, now, "Started", command)
    changes = api.compare_silence_counts(before, now)
    for each in changes.rose:
        _say(command, f"{each.category} {each.tool} rose from {each.before} to {each.now}")
    if changes.rose and before.incomplete:
        _say(command, "the baseline was started with something not read: a rise may be of silences it hid")
    for each in changes.fell:
        print(f"{each.category} {each.tool} fell from {each.before} to {each.now}")
    if not changes.rose and not changes.fell:
        print("No count of silences rose above the baseline.")
    unwritten = _lowered(file, before, now, given, command) if changes.fell else 0
    return 1 if changes.rose else unwritten


def _lowered(
    file: Path,
    before: api.SilenceCounts,
    now: api.SilenceCounts,
    given: argparse.Namespace,
    command: argparse.ArgumentParser,
) -> int:
    """Lower the baseline where asked to; emptyproof's API says not to while something is not read. The exit
    status."""
    if now.incomplete:
        print("The baseline is not lowered while something is not read.")
    elif not given.update:
        print("Lower the baseline with --update.")
    else:
        return _written(file, api.lower_silence_counts(before, now), "Lowered", command)
    return 0


def _baseline(file: Path, command: argparse.ArgumentParser, *, starting: bool) -> api.SilenceCounts | None:
    """The baseline in `file`; None where there is none and `--update` starts one."""
    try:
        text = file.read_bytes().decode()
    except FileNotFoundError:
        if not starting:
            command.error(f"no baseline at {file}: start one with --update")
        return None
    except (OSError, ValueError) as error:  # a name no file can have, or bytes that are no UTF-8
        command.error(f"{file}: not a baseline of silence counts: {error}")
    try:
        return api.read_silence_counts(text)
    except api.UsageError as error:
        command.error(f"{file}: {error}")


def _written(file: Path, counts: api.SilenceCounts, did: str, command: argparse.ArgumentParser) -> int:
    """Write the baseline and say what was done; the exit status."""
    try:
        # The same bytes on every platform, with no line ending of the platform's.
        file.write_bytes(f"{json.dumps(counts.as_dict(), indent=2)}\n".encode())
    except OSError as error:
        return _failed(command, error)
    print(f"{did} the baseline {file}.")
    return 0


def _say(command: argparse.ArgumentParser, text: str) -> None:
    print(f"{command.prog}: {text}", file=sys.stderr)


_RUN = {"report": _report, "check": _check}


def _failed(command: argparse.ArgumentParser, error: Exception) -> int:
    """Say what could not be read or written: a project not read is no project of no silences. The exit status."""
    print(f"{command.prog}: error: {error}", file=sys.stderr)
    return 1


def _parsers() -> tuple[argparse.ArgumentParser, dict[str, argparse.ArgumentParser]]:
    """The command's parser and each of its commands'."""
    parser = argparse.ArgumentParser(
        prog="found-silent",
        description="Count every way a codebase silences its own checks.",
        epilog=f"The design: {DESIGN}",
    )
    parser.add_argument("--version", action="version", version=f"found-silent {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    summary = "list every silence, with what each reaches"
    report = commands.add_parser("report", help=summary, description=f"{summary.capitalize()}.")
    _path(report)
    report.add_argument("--format", choices=api.FORMATS, default="text", help="how to print it (default: text)")
    _selection(report)
    summary = "fail when a count of silences rises above a baseline"
    check = commands.add_parser("check", help=summary, description=f"{summary.capitalize()}.")
    _path(check)
    check.add_argument("--baseline", required=True, metavar="FILE", help="the counts no count may rise above")
    check.add_argument(
        "--update", action="store_true", help="lower FILE where counts fell, or start it; never raises a count"
    )
    check.add_argument(
        "--allow-unknown", action="store_true", help="do not fail for what was not read; the rest is checked"
    )
    _selection(check)
    return parser, {"report": report, "check": check}


def _path(command: argparse.ArgumentParser) -> None:
    command.add_argument("path", nargs="?", default=".", help="the project's directory (default: where this runs)")


def _selection(command: argparse.ArgumentParser) -> None:
    """The options that say which code counts, as emptyproof has them."""
    command.add_argument("--exclude", action="append", default=[], metavar="DIR", help="leave DIR out; may be repeated")
    command.add_argument(
        "--auxiliary",
        action="append",
        default=[],
        metavar="WHAT",
        help="count this code as auxiliary: a role, a language or a directory; may be repeated",
    )
    command.add_argument(
        "--primary",
        action="append",
        default=[],
        metavar="WHAT",
        help="count only this code as the product's: a language or a directory; not with --auxiliary",
    )
