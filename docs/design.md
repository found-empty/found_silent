# Found Silent design

Status: `found-silent report` and `found-silent check` are built; the rest is for review.

## Decided (2026-12-27)

- **A tool of its own, on emptyproof's engine.** Found Silent is its own package and command, `found-silent`, with its own name and README. It depends on emptyproof and calls its public API ([found-empty/emptyproof#975](https://github.com/found-empty/emptyproof/issues/975)). It doesn't keep a copy of emptyproof's readers.
- **Either way in, the same answers.** `found-silent report` and `emptyproof --silences` print what one function finds, `emptyproof.api.silences` ([found-empty/emptyproof#974](https://github.com/found-empty/emptyproof/issues/974)). Each can do everything the other can, and a test in this repository checks that their outputs match.
- **No lizard.** The README's "built on lizard" had no basis: emptyproof does its own comment and string splitting.
- **emptyproof at one commit (2027-01-01).** Until emptyproof's first release, Found Silent pins one commit of its `main` branch by its full id, and moves the pin when emptyproof's silences change. PyPI takes no package with such a pin, so Found Silent's own first release waits for emptyproof's; from then it pins a version range of emptyproof's API. ([#5](https://github.com/found-empty/found_silent/issues/5))
- **`found-silent report [PATH]` (built).** Every silence, configuration-level first, with what each reaches. It takes `--format text|json|markdown|html`, and `--exclude`, `--auxiliary` and `--primary` as emptyproof does. A project emptyproof could not read at all is an error (exit 1), never a project of no silences; what it could not read in part is listed under "Not read", and the exit status stays 0; a missing command is refused (exit 2). ([#3](https://github.com/found-empty/found_silent/issues/3))
- **`found-silent check [PATH] --baseline FILE` (built, decided 2027-01-01).** The ratchet.
  - The comparison lives in emptyproof's API ([found-empty/emptyproof#1033](https://github.com/found-empty/emptyproof/issues/1033)), so emptyproof can share it.
  - One count per category (`inline`, `configuration`, `ci`) and tool. A rise in any one fails (exit 1), whatever fell elsewhere.
  - The baseline is a small JSON file of those counts, with a format version. `--update` starts it, and lowers it where counts fell; it never raises a count.
  - Where something was not read, a lower count is not known to be fewer: `check` fails unless `--allow-unknown`, and the baseline is not lowered.

## Why on emptyproof

emptyproof already collects most of what Found Silent counts:

- inline suppressions, blanket or naming rules, with or without a reason, for about 15 tools;
- rules turned off in tool configuration;
- compiler warnings turned off in build files and on command lines;
- CI steps whose failure cannot fail the pipeline.

The biggest silences are in configuration: one `-bugprone-*` in `.clang-tidy`, or one `ignore = ["ALL"]`, outweighs every inline marker. Finding them, and the files and lines they reach, needs emptyproof's readers of build files, tool settings and CI workflows across every ecosystem. One engine keeps the two tools from drifting apart.

## Proposed (**to review**)

### What this repository holds

The command-line front end, the README and docs, and tests of the front end. Every silence reader, marker table and category lives in emptyproof, so a new marker or language is a pull request there, and both tools gain it.

### The README

Its categories, the "blanket or specific" and "explained or bare" signals, expected failures reported as signals rather than verdicts, and environment-dependent skips all stay. #974 lists which of them emptyproof reads already and which need new readers.
