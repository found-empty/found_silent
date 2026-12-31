"""The `found-silent` command."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from found_silent import __version__


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the command. It has no subcommand yet (docs/design.md): it says so, with its usage."""
    parser = _parser()
    parser.parse_args(arguments)
    parser.print_help()
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="found-silent",
        description="Count every way a codebase silences its own checks.",
        epilog="Nothing is built yet: the design is in docs/design.md.",
    )
    parser.add_argument("--version", action="version", version=f"found-silent {__version__}")
    return parser
