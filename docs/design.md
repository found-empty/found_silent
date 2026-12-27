# Found Silent design

Status: initial design, for review. Nothing here is built yet. The first section is undecided and shapes the rest; the rest holds whichever way it goes.

## How Found Silent relates to emptyproof (undecided)

emptyproof already finds most of what Found Silent counts: inline suppressions with blanket and explained flags, diagnostics disabled in configuration (`.clang-tidy`, `pyproject.toml`, `-Wno-` flags), skipped files, and ignored CI failures (`continue-on-error`, `|| true`). Its markers are data (`policy/comments.toml`, `suppression_checks.toml`, `inert_commands.toml`), and its hand-written comment and string splitter keeps a `NOLINT` inside a string from counting. The biggest silences, the configuration-level ones, depend on emptyproof's readers of build files, linter settings and CI workflows across every ecosystem.

Three shapes:

| Option | Found Silent is | For | Against |
| --- | --- | --- | --- |
| A. Move the engine here | the owner of markers, the splitter and the silence readers; emptyproof depends on it | one home for every marker; Found Silent useful on its own | configuration silences need emptyproof's settings and build readers, so either those move too or Found Silent stays inline-only; every marker fix is a release here plus a version bump there, which moves emptyproof's signed-off reports |
| B. A front end on emptyproof | emptyproof's fact database with its own questions, categories, report and ratchet; new silence readers (test skips, environment probes) land in emptyproof | one fact database, as emptyproof's architecture intends; configuration silences in every ecosystem from day one; emptyproof's tests-run check gains the test-skip facts | installing Found Silent installs emptyproof; the repository holds little code of its own |
| C. A shared core | a third package with the fact model and readers, which both tools depend on | the cleanest split | the largest refactor, for no user-visible gain yet |

**Recommendation: B now.** The silences are facts emptyproof already collects; Found Silent asks different questions of them (how many, of what kind, rising or falling) where emptyproof asks whether a practice is enforced. Keeping one fact database avoids two readers of the same files drifting apart. If a third tool ever needs the facts without emptyproof's checks, extract the core then (C). Under B the README's "Built on lizard" changes: emptyproof's own splitter does the comment work, and lizard is used only for function boundaries (`--by-function`).

## Proposed

### Stack

Python 3.10+, packaged for `pip install found-silent`, with emptyproof's gates: ruff, mypy strict, pytest with branch coverage, mutation testing, and emptyproof itself on CI.

### Categories

The README's ten categories are the report's rows. Each marker in the data files names its category, so a new marker needs no code. A finding records its category, file and line, tool, rule (or none: blanket), whether it is explained, and its scope: a line, a file, or many files (configuration).

### Configuration silences first

The report lists configuration-level silences before counts, with what each one reaches (all targets, one target, the whole project), since one line there can outweigh every inline marker.

### Expected failures

Reported as signals, never judged, as the README says: tolerant or strict, reason or none, linked issue open or closed (closed only with `--fetch`, since it needs the network), narrow or broad.

### Environment-dependent skips

A skip whose condition probes the machine (`shutil.which`, `find_spec`, `os.environ`, a helper that calls one) records what it needs: a program, a package or a variable. Found Silent reports the need; whether CI provides it is emptyproof's question (does any job install it?) and emptywatch's (did the tests run?).

### The ratchet

`check` compares counts per category with a baseline file in the repository (`.found-silent.toml`). It fails when any count rises. When a count falls, `check --update` lowers the baseline; it never raises it. A project can raise it only by editing the file, so the rise shows in review.

### No exemptions

Found Silent counts its own suppressions, and lizard's `#lizard forgives`, like anything else.

## Not decided yet

- Whether counts are reported per kloc, per tool, or both, by default.
- Whether a marker the tool itself reports as unused (Ruff's `RUF100`) is counted, or listed apart.
