"""`found-silent check`: the ratchet, on emptyproof's counts and comparison."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest
from emptyproof import api

from found_silent.cli import main
from tests.support import COULD_NOT_EXTRACT, fail_extraction

FILES = {
    "pyproject.toml": '[project]\nname = "p"\nversion = "1"\n\n[tool.ruff.lint]\nselect = ["ALL"]\nignore = ["D"]\n',
    "src/a.py": "import os  # noqa: F401\nimport re  # type: ignore[import]\n",
}
MORE = "import os  # noqa: F401\nimport re  # type: ignore[import]\nimport sys  # noqa: F401\n"
FEWER = "import re  # type: ignore[import]\n"
# A bare or coded `noqa` is ruff's and flake8's alike.
ROSE = "found-silent check: inline flake8 rose from 1 to 2\nfound-silent check: inline ruff check rose from 1 to 2\n"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name, text in FILES.items():
        (tmp_path / "p" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "p" / name).write_text(text, encoding="utf-8")
    return tmp_path / "p"


@pytest.fixture
def baseline(project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    """A baseline of the project as it starts."""
    file = tmp_path / "silences.json"
    assert main(["check", str(project), "--baseline", str(file), "--update"]) == 0
    capsys.readouterr()
    return file


def _check(capsys: pytest.CaptureFixture[str], project: Path, baseline: Path, *options: str) -> tuple[int, str, str]:
    status = main(["check", str(project), "--baseline", str(baseline), *options])
    shown = capsys.readouterr()
    return status, shown.out, shown.err


def _counts(baseline: Path) -> dict[tuple[str, str], int]:
    read = api.read_silence_counts(baseline.read_text(encoding="utf-8"))
    return {(each.category, each.tool): each.silences for each in read.counts}


def test_update_starts_a_baseline_of_the_counts_emptyproof_gives(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    counts = api.silence_counts(api.silences(api.analyse(project, scored=False)))
    assert baseline.read_bytes() == f"{json.dumps(counts.as_dict(), indent=2)}\n".encode()
    assert _counts(baseline)[("inline", "ruff check")] == 1
    assert _check(capsys, project, baseline) == (0, "No count of silences rose above the baseline.\n", "")


def test_starting_a_baseline_says_so(project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "new.json"
    assert _check(capsys, project, file, "--update") == (0, f"Started the baseline {file}.\n", "")


def test_a_count_that_rose_fails_and_is_named(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / "src/a.py").write_text(MORE, encoding="utf-8")
    before = baseline.read_text(encoding="utf-8")
    status, out, err = _check(capsys, project, baseline)
    assert (status, out) == (1, "")
    assert err == ROSE
    assert baseline.read_text(encoding="utf-8") == before


def test_a_rise_fails_whatever_fell_and_update_never_raises(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / "src/a.py").write_text("import os  # noqa: F401\nimport sys  # noqa: F401\n", encoding="utf-8")
    status, out, err = _check(capsys, project, baseline, "--update")
    assert status == 1
    assert err == ROSE
    assert out == f"inline mypy fell from 1 to 0\nLowered the baseline {baseline}.\n"
    assert _counts(baseline)[("inline", "ruff check")] == 1
    assert ("inline", "mypy") not in _counts(baseline)


def test_a_count_that_fell_passes_and_only_update_lowers_the_baseline(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / "src/a.py").write_text(FEWER, encoding="utf-8")
    before = baseline.read_text(encoding="utf-8")
    assert _check(capsys, project, baseline) == (0, f"{FELL}Lower the baseline with --update.\n", "")
    assert baseline.read_text(encoding="utf-8") == before
    assert _check(capsys, project, baseline, "--update") == (0, f"{FELL}Lowered the baseline {baseline}.\n", "")
    assert ("inline", "ruff check") not in _counts(baseline)
    assert _check(capsys, project, baseline) == (0, "No count of silences rose above the baseline.\n", "")


def test_with_nothing_to_lower_update_leaves_the_baseline_as_it_is(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    baseline.write_text(baseline.read_text(encoding="utf-8").replace("\n", "\n\n"), encoding="utf-8")
    before = baseline.read_text(encoding="utf-8")
    assert _check(capsys, project, baseline, "--update")[0] == 0
    assert baseline.read_text(encoding="utf-8") == before


def test_without_a_baseline_it_is_refused(project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "none.json"
    with pytest.raises(SystemExit) as stopped:
        main(["check", str(project), "--baseline", str(file)])
    assert stopped.value.code == 2
    assert f"found-silent check: error: no baseline at {file}: start one with --update\n" in capsys.readouterr().err
    assert not file.exists()


def test_a_baseline_that_cannot_be_written_is_an_error(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "missing" / "silences.json"
    status, out, err = _check(capsys, project, file, "--update")
    assert (status, out) == (1, "")
    assert err.startswith(f"found-silent check: error: [Errno 2] No such file or directory: {str(file)!r}")


def test_a_lowered_baseline_that_cannot_be_written_is_an_error(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    (project / "src/a.py").write_text(FEWER, encoding="utf-8")

    def denied(self: Path, data: bytes) -> int:
        raise PermissionError(13, "Permission denied", str(self))

    monkeypatch.setattr(Path, "write_bytes", denied)
    status, _, err = _check(capsys, project, baseline, "--update")
    assert status == 1
    assert err == f"found-silent check: error: [Errno 13] Permission denied: {str(baseline)!r}\n"


def test_the_baseline_must_be_named(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["check", str(project)])
    assert stopped.value.code == 2
    assert "the following arguments are required: --baseline" in capsys.readouterr().err


def test_a_baseline_with_a_byte_order_mark_is_refused_as_emptyproof_s_reader_does(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    baseline.write_bytes(b"\xef\xbb\xbf" + baseline.read_bytes())
    with pytest.raises(SystemExit) as stopped:
        main(["check", str(project), "--baseline", str(baseline)])
    assert stopped.value.code == 2
    assert "not a baseline of silence counts: not JSON" in capsys.readouterr().err


def test_a_name_no_file_can_have_is_no_baseline(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Found by the fuzzer: a null byte in the name is no `OSError`."""
    with pytest.raises(SystemExit) as stopped:
        main(["check", str(project), "--baseline", "a\0b", "--update"])
    assert stopped.value.code == 2
    assert "not a baseline of silence counts: embedded null byte" in capsys.readouterr().err


def test_a_directory_is_no_baseline_and_none_is_started_over_it(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["check", str(project), "--baseline", str(tmp_path), "--update"])
    assert stopped.value.code == 2
    assert f"found-silent check: error: {tmp_path}: not a baseline of silence counts: " in capsys.readouterr().err


@pytest.mark.parametrize("text", ["{", '{"format": "silences"}', "\xff"])
def test_what_is_no_baseline_is_refused(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    file = tmp_path / "bad.json"
    file.write_bytes(text.encode("latin-1"))
    with pytest.raises(SystemExit) as stopped:
        main(["check", str(project), "--baseline", str(file), "--update"])
    assert stopped.value.code == 2
    assert f"found-silent check: error: {file}: not a baseline of silence counts: " in capsys.readouterr().err
    assert file.read_bytes() == text.encode("latin-1")


def _unread(monkeypatch: pytest.MonkeyPatch) -> None:
    """Have emptyproof say a workflow was not read."""
    counted = api.silence_counts
    missed = api.Unread(path=".github/workflows/ci.yml", line=3, subject="its jobs", reason="no YAML", hides="jobs")

    def incomplete(found: api.Silences) -> api.SilenceCounts:
        return dataclasses.replace(counted(found), incomplete=(missed,))

    monkeypatch.setattr(api, "silence_counts", incomplete)


NOT_READ = "found-silent check: .github/workflows/ci.yml:3: its jobs not read (no YAML): may hide jobs\n"
FELL = "inline flake8 fell from 1 to 0\ninline ruff check fell from 1 to 0\n"


@pytest.mark.parametrize(
    ("options", "status", "out", "err"),
    [
        # A lower count is not known to be fewer.
        ((), 1, "", "found-silent check: what was not read may hide silences; --allow-unknown checks the rest\n"),
        (("--allow-unknown",), 0, f"{FELL}The baseline is not lowered while something is not read.\n", ""),
    ],
)
def test_something_not_read_fails_unless_allowed_and_lowers_nothing(
    project: Path,
    baseline: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    options: tuple[str, ...],
    status: int,
    out: str,
    err: str,
) -> None:
    _unread(monkeypatch)
    (project / "src/a.py").write_text(FEWER, encoding="utf-8")
    before = baseline.read_bytes()
    for update in ((), ("--update",)):
        assert _check(capsys, project, baseline, *options, *update) == (status, out, NOT_READ + err)
        assert baseline.read_bytes() == before


def test_a_rise_fails_with_something_not_read_allowed_and_says_where_the_baseline_had_some(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _unread(monkeypatch)
    file = tmp_path / "started.json"
    assert _check(capsys, project, file, "--update", "--allow-unknown")[0] == 0
    (project / "src/a.py").write_text(MORE, encoding="utf-8")
    status, _, err = _check(capsys, project, file, "--allow-unknown")
    assert status == 1
    known = "found-silent check: the baseline was started with something not read: a rise may be of silences it hid\n"
    assert err == NOT_READ + ROSE + known


def test_a_baseline_it_cannot_use_is_refused_before_what_was_not_read(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _unread(monkeypatch)
    with pytest.raises(SystemExit) as stopped:
        main(["check", str(project), "--baseline", str(tmp_path / "none.json")])
    assert stopped.value.code == 2


def test_no_baseline_is_started_while_something_is_not_read(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _unread(monkeypatch)
    file = tmp_path / "new.json"
    assert _check(capsys, project, file, "--update")[0] == 1
    assert not file.exists()
    status, out, _ = _check(capsys, project, file, "--update", "--allow-unknown")
    assert (status, out) == (0, f"Started the baseline {file}.\n")
    assert api.read_silence_counts(file.read_text(encoding="utf-8")).incomplete != ()


def test_its_project_options_are_report_s(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    (project / "extra").mkdir()
    (project / "extra/b.py").write_text("import sys  # noqa\n", encoding="utf-8")
    assert _check(capsys, project, baseline)[0] == 1
    assert _check(capsys, project, baseline, "--exclude", "extra")[0] == 0
    monkeypatch.chdir(project)
    assert main(["check", "--baseline", str(baseline), "--exclude", "extra"]) == 0


def test_a_project_that_could_not_be_read_is_an_error(
    project: Path, baseline: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    fail_extraction(monkeypatch, project)
    status, out, err = _check(capsys, project, baseline, "--update")
    assert (status, out) == (1, "")
    assert err == f"found-silent check: error: {COULD_NOT_EXTRACT}\n"
