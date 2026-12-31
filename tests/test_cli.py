"""The `found-silent` command."""

from __future__ import annotations

import runpy
import sys

import pytest

import found_silent
from found_silent.cli import main


def test_the_version_is_the_package_s(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["--version"])
    assert stopped.value.code == 0
    assert capsys.readouterr().out == f"found-silent {found_silent.__version__}\n"


def test_with_no_command_yet_it_shows_its_usage_and_where_the_design_is(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    shown = capsys.readouterr().out
    assert shown.startswith("usage: found-silent [-h] [--version]\n")
    assert "\n\nCount every way a codebase silences its own checks.\n\n" in shown
    assert shown.endswith("\n\nNothing is built yet: the design is in docs/design.md.\n")


def test_an_unknown_argument_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["report"])
    assert stopped.value.code == 2
    assert "unrecognized arguments: report" in capsys.readouterr().err


def test_the_module_runs_as_the_command(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["found-silent"])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_module("found_silent", run_name="__main__")
    assert stopped.value.code == 0
    assert capsys.readouterr().out.startswith("usage: found-silent ")
