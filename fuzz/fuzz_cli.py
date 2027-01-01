"""Fuzzes the command with arguments from outside, one to a line.

Run: python fuzz/fuzz_cli.py "$(mktemp -d)" fuzz/corpus -max_total_time=60 (new inputs go to the first folder)"""

import contextlib
import io
import sys

import atheris

with atheris.instrument_imports():
    from found_silent import cli


def one_input(data: bytes) -> None:
    """The command answers, or refuses its arguments (argparse exits): nothing else is raised."""
    arguments = data.decode("utf-8", errors="replace").split("\n")
    if any(each.startswith(("/", "~", "\\")) or ".." in each or ":" in each for each in arguments):
        # A path out of the folder this runs in: `report` would read whatever is there.
        return
    if any(each.startswith("--u") for each in arguments):
        # `check --update`, however abbreviated, writes its baseline.
        return
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            status: object = cli.main(arguments)
        except SystemExit as stopped:
            status = stopped.code
    assert status in (0, 1, 2), status


if __name__ == "__main__":
    atheris.Setup(sys.argv, one_input)
    atheris.Fuzz()
