"""How emptyproof, whose API gives every silence, is depended on."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"
# Until emptyproof's first release: one commit of its main branch, by its full id.
PINNED = re.compile(r"emptyproof @ git\+https://github\.com/found-empty/emptyproof@[0-9a-f]{40}")


def test_emptyproof_is_pinned_to_one_commit() -> None:
    dependencies = tomllib.loads(PROJECT.read_text(encoding="utf-8"))["project"]["dependencies"]
    assert [bool(PINNED.fullmatch(each)) for each in dependencies] == [True]
