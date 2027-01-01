"""What the tests of more than one command share."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
from emptyproof import api

COULD_NOT_EXTRACT = "the facts could not be extracted: structure raised ValueError: boom"


def fail_extraction(monkeypatch: pytest.MonkeyPatch, project: Path) -> None:
    """Have emptyproof fail to read `project` at all; the command then says `COULD_NOT_EXTRACT`."""
    failed = api.ExtractionError("structure", ValueError("boom"))
    unread = dataclasses.replace(api.analyse(project), error=failed)
    monkeypatch.setattr(api, "analyse", lambda path, **options: unread)
