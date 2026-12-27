# Found Silent design

Decided 2026-12-27: Found Silent is not a separate tool. It becomes a report mode of emptyproof, `emptyproof --silences`, designed in [found-empty/emptyproof#974](https://github.com/found-empty/emptyproof/issues/974).

## Why

emptyproof already collects most of what Found Silent was to count:

- inline suppressions (blanket or naming rules, with or without a reason) for about 15 tools;
- rules turned off in tool configuration;
- compiler warnings turned off in build files and on command lines;
- CI steps whose failure cannot fail the pipeline.

Its markers are data files, and its own comment and string splitter keeps a marker inside a string literal from counting.

The biggest silences are in configuration: one `-bugprone-*` in `.clang-tidy`, or one `ignore = ["ALL"]`, outweighs every inline marker. Finding them, and the files and lines they reach, takes emptyproof's readers of build files, tool settings and CI workflows across every ecosystem. A separate tool would need a copy of those readers, or emptyproof's whole fact layer, so one fact database it is.

The README's "built on lizard" had no basis: emptyproof does its own comment splitting.

## What carries over

The README's categories, the "blanket or specific" and "explained or bare" signals, expected failures reported as signals rather than verdicts, and environment-dependent skips. All of them are in #974 or listed there as later readers.
