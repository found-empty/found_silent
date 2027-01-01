"""The `found-silent` command."""

from __future__ import annotations

import runpy
import sys

import pytest

import found_silent
from found_silent.cli import DESIGN, main


@pytest.fixture(autouse=True)
def _plain_help(monkeypatch: pytest.MonkeyPatch) -> None:
    """argparse colours its help (Python 3.14) and wraps it by what the environment says."""
    monkeypatch.setenv("PYTHON_COLORS", "0")
    monkeypatch.setenv("COLUMNS", "200")


def test_the_version_is_the_package_s(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["--version"])
    assert stopped.value.code == 0
    assert capsys.readouterr().out == f"found-silent {found_silent.__version__}\n"


def test_with_no_command_it_is_refused_with_its_usage(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main([])
    assert stopped.value.code == 2
    shown = capsys.readouterr()
    assert shown.out == ""
    assert shown.err.startswith("usage: found-silent [-h] [--version] {report,check} ...\n")
    assert "the following arguments are required: command" in shown.err


def test_the_help_says_what_it_counts_and_where_the_design_is(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["--help"])
    assert stopped.value.code == 0
    shown = capsys.readouterr().out
    assert "\n\nCount every way a codebase silences its own checks.\n\n" in shown
    assert "    report        list every silence, with what each reaches\n" in shown
    assert "    check         fail when a count of silences rises above a baseline\n" in shown
    assert shown.endswith(f"\n\nThe design: {DESIGN}\n")


def test_an_unknown_command_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["count"])
    assert stopped.value.code == 2
    assert "invalid choice: 'count'" in capsys.readouterr().err


def test_the_module_runs_as_the_command(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["found-silent", "--version"])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_module("found_silent", run_name="__main__")
    assert stopped.value.code == 0
    assert capsys.readouterr().out.startswith("found-silent ")


REPORT_HELP = """\
usage: found-silent report [-h] [--format {text,markdown,json,html}] [--exclude DIR]
                           [--auxiliary WHAT] [--primary WHAT]
                           [path]

List every silence, with what each reaches.

positional arguments:
  path                  the project's directory (default: where this runs)

options:
  -h, --help            show this help message and exit
  --format {text,markdown,json,html}
                        how to print it (default: text)
  --exclude DIR         leave DIR out; may be repeated
  --auxiliary WHAT      count this code as auxiliary: a role, a language or a directory; may be
                        repeated
  --primary WHAT        count only this code as the product's: a language or a directory; not with
                        --auxiliary
"""


def test_report_s_help_names_each_option(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COLUMNS", "100")
    with pytest.raises(SystemExit) as stopped:
        main(["report", "--help"])
    assert stopped.value.code == 0
    assert capsys.readouterr().out == REPORT_HELP


CHECK_HELP = """\
usage: found-silent check [-h] --baseline FILE [--update] [--allow-unknown] [--exclude DIR]
                          [--auxiliary WHAT] [--primary WHAT]
                          [path]

Fail when a count of silences rises above a baseline.

positional arguments:
  path              the project's directory (default: where this runs)

options:
  -h, --help        show this help message and exit
  --baseline FILE   the counts no count may rise above
  --update          lower FILE where counts fell, or start it; never raises a count
  --allow-unknown   do not fail for what was not read; the rest is checked
  --exclude DIR     leave DIR out; may be repeated
  --auxiliary WHAT  count this code as auxiliary: a role, a language or a directory; may be
                    repeated
  --primary WHAT    count only this code as the product's: a language or a directory; not with
                    --auxiliary
"""


def test_check_s_help_names_each_option(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COLUMNS", "100")
    with pytest.raises(SystemExit) as stopped:
        main(["check", "--help"])
    assert stopped.value.code == 0
    assert capsys.readouterr().out == CHECK_HELP
