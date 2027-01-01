"""`found-silent report`: every silence, as emptyproof's API gives them."""

from __future__ import annotations

import dataclasses
import io
import sys
from pathlib import Path

import emptyproof.cli
import pytest
from emptyproof import api

from found_silent.cli import main

FILES = {
    "pyproject.toml": '[project]\nname = "p"\nversion = "1"\n\n[tool.ruff.lint]\nselect = ["ALL"]\nignore = ["D"]\n',
    # Enough of it that code named auxiliary is counted apart.
    "src/a.py": "import os  # noqa: F401\n" + "X = 1\n" * 40,
    "extra/b.py": "import sys  # noqa\n",
}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name, text in FILES.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def _emptyproof(capsys: pytest.CaptureFixture[str], *arguments: str) -> str:
    """What `emptyproof --silences` prints, given the same arguments."""
    assert emptyproof.cli.main([*arguments, "--silences"]) == 0
    return capsys.readouterr().out


def _report(capsys: pytest.CaptureFixture[str], *arguments: str) -> str:
    assert main(["report", *arguments]) == 0
    return capsys.readouterr().out


def test_it_lists_every_silence_with_what_each_reaches(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    shown = _report(capsys, str(project))
    assert shown.startswith("Silences: 5, reaching 42 of 49 lines\n")
    assert "  pyproject.toml:7: ruff check D off everywhere" in shown
    assert "    reaches 2 files, 42 lines: extra/b.py (1 line), src/a.py (41 lines)\n" in shown


@pytest.mark.parametrize("format", ["text", "json", "markdown", "html"])
def test_each_format_is_what_emptyproof_prints(project: Path, capsys: pytest.CaptureFixture[str], format: str) -> None:
    expected = _emptyproof(capsys, str(project), "--format", format)
    assert _report(capsys, str(project), "--format", format) == expected


@pytest.mark.parametrize(
    "options",
    [
        ("--exclude", "extra"),
        ("--auxiliary", "extra/"),
        ("--primary", "src/"),
        ("--exclude", "src", "--exclude", "x"),
    ],
)
def test_its_options_are_emptyproof_s(
    project: Path, capsys: pytest.CaptureFixture[str], options: tuple[str, ...]
) -> None:
    plain = _report(capsys, str(project))
    expected = _emptyproof(capsys, str(project), *options)
    assert _report(capsys, str(project), *options) == expected != plain


def test_the_project_is_where_it_runs_unless_named(
    project: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    expected = _report(capsys, str(project))
    monkeypatch.chdir(project)
    assert _report(capsys) == expected


@pytest.mark.parametrize(
    ("arguments", "refused"),
    [
        (("nowhere",), "nowhere is not a directory"),
        ((".", "--auxiliary", "python", "--primary", "python"), "--primary and --auxiliary cannot be given together"),
        ((".", "--format", "yaml"), "invalid choice: 'yaml'"),
    ],
)
def test_what_emptyproof_cannot_use_is_refused(
    project: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    arguments: tuple[str, ...],
    refused: str,
) -> None:
    monkeypatch.chdir(project)
    with pytest.raises(SystemExit) as stopped:
        main(["report", *arguments])
    assert stopped.value.code == 2
    shown = capsys.readouterr()
    assert shown.out == ""
    assert "found-silent report: error: " in shown.err
    assert refused in shown.err


def test_a_project_emptyproof_could_not_read_is_an_error_not_a_project_of_no_silences(
    project: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    failed = api.ExtractionError("structure", ValueError("boom"))
    unread = dataclasses.replace(api.analyse(project), error=failed)
    monkeypatch.setattr(api, "analyse", lambda path, **options: unread)
    assert main(["report", str(project)]) == 1
    shown = capsys.readouterr()
    assert shown.out == ""
    assert shown.err == (
        "found-silent report: error: the facts could not be extracted: structure raised ValueError: boom\n"
    )


def test_nothing_is_scored(project: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    analysed = []
    render = api.render_silences

    def rendered(analysis: api.Analysis, format: api.Format = "text") -> str:
        analysed.append(analysis)
        return render(analysis, format)

    monkeypatch.setattr(api, "render_silences", rendered)
    _report(capsys, str(project))
    assert [api.score(each) for each in analysed] == [None]


class _Terminal(io.TextIOWrapper):
    def isatty(self) -> bool:
        return True


@pytest.mark.parametrize(("stream", "dot"), [(io.TextIOWrapper, b" \xc2\xb7 "), (_Terminal, b" \xb7 ")])
def test_a_report_sent_to_a_file_is_utf_8_whatever_the_locale_and_a_terminal_keeps_its_own(
    project: Path, monkeypatch: pytest.MonkeyPatch, stream: type[io.TextIOWrapper], dot: bytes
) -> None:
    written = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", stream(written, encoding="cp1252"))
    assert main(["report", str(project), "--format", "html"]) == 0
    sys.stdout.flush()
    assert dot in written.getvalue()
    assert b'<meta charset="utf-8">' in written.getvalue()


def test_a_report_sent_to_what_has_no_encoding_is_written_as_it_is(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    written = io.StringIO()
    monkeypatch.setattr(sys, "stdout", written)
    assert main(["report", str(project), "--format", "html"]) == 0
    assert " \u00b7 " in written.getvalue()


def test_a_project_that_cannot_be_opened_is_an_error(
    project: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def denied(path: object, **options: object) -> api.Analysis:
        raise PermissionError(13, "Permission denied", str(path))

    monkeypatch.setattr(api, "analyse", denied)
    assert main(["report", str(project)]) == 1
    shown = capsys.readouterr()
    assert shown.out == ""
    assert shown.err == f"found-silent report: error: [Errno 13] Permission denied: '{project}'\n"
