# Found Silent

**Count every way your codebase silences its own checks.**

Found Silent finds the suppressions, disabled warnings, skipped tests and ignored failures in a project, in any language, and reports them under one shared set of categories. You get one comparable number instead of a dozen tool-specific ones, and a list of where each silence lives.

Part of [Found Empty](https://found-empty.com), a family of tools that check whether a project's safety gates actually do anything.

> **Status: first commands.** `found-silent report` and `found-silent check` work; the categories below and the signals are not built yet, and nothing is released. Where this README goes beyond them, it describes what the tool will do, per the [design](docs/design.md). Feedback on the design is very welcome in the issues.

## Why

Every check a project runs has an off switch: `// NOLINT`, `# noqa`, `# type: ignore`, `-Wno-…`, `@pytest.mark.skip`, `continue-on-error`. Each is reasonable on its own. Together they decide how much of your "enforced" checking actually happens.

Existing tools each count one linter's markers in one language. Ruff can flag unused `noqa` comments, ESLint can report unused disable directives, Rust has `#[expect]`, and ratchet tools such as Betterer stop counts rising. None of them gives you the whole picture across a project, and almost none look at the biggest silences of all: the ones in configuration files and build flags, where one line can switch off a check for thousands of files.

## What it counts

| Category | Examples |
| --- | --- |
| Lint silenced | `NOLINT`, `# noqa`, `eslint-disable`, `#[allow]`, `nolint`, `NOSONAR` |
| Type check silenced | `# type: ignore`, `@ts-ignore`, `as any`, `Any` |
| Compiler warning silenced | `-Wno-…`, `#pragma warning(disable)`, `#pragma GCC diagnostic ignored` |
| Security scanner silenced | Inline ignores and baseline files for scanners |
| Coverage excluded | `# pragma: no cover`, `LCOV_EXCL_*`, excluded directories |
| Test disabled | GoogleTest `DISABLED_`, Catch2 `[.]`, `pytest.mark.skip`, `@Disabled`, `xit`, tests inside `#if 0` |
| Test disabled on some platforms | `skipif(sys.platform …)`, `#ifdef _WIN32` around a test, `if(NOT WIN32)` around `add_test` |
| Test skipped by the environment | Skips that depend on `shutil.which`, `find_spec`, `os.environ` or a helper such as `is_available()` |
| Expected failure | `xfail`, CTest `WILL_FAIL`, Catch2 `[!shouldfail]` and `[!mayfail]`, `should_panic` |
| CI failure ignored | `continue-on-error`, `\|\| true`, `allow_failure` |

For each finding it also records two things that matter more than the count:

- **Blanket or specific.** `# noqa` with no code and `// NOLINT` with no check name silence everything on the line.
- **Explained or bare.** Whether a reason, comment or issue link sits next to it.

## Expected failures: signals, not verdicts

An expected failure is sometimes a real test (it checks that an error is reported) and sometimes a skip in disguise. Found Silent reports the signals and lets you decide:

| Looks legitimate | Looks like a disguised skip |
| --- | --- |
| A negative test: checks an error is reported | The marker tolerates either outcome (`xfail` without `strict`, `[!mayfail]`), so the test can never fail the build |
| A reason and an open issue are attached | No reason, or the linked issue is closed |
| Narrow: one case, one expected error | Broad: a whole file, or any exception accepted |

## Skips that depend on the environment

The hardest silences to see are tests that skip themselves at run time. A real case from [Mutant Strain](https://github.com/cpp-best-practices/mutant_strain/pull/142): 29 tests guarded by "skip unless cppcheck is on the PATH" were skipped in every CI job for six weeks, because no job installed cppcheck. Every gate stayed green: pytest counts a skip as a pass, the logs showed only "29 skipped", and coverage was 100% thanks to tests that replaced the real program with a stand-in.

Found Silent flags skips whose condition probes the machine, and records which program or package each one needs, so you (or [emptywatch](https://github.com/found-empty/emptywatch)) can check that something in CI actually provides it.

## Example

A project of two Python files, one rule group switched off in `pyproject.toml`:

```text
$ found-silent report
Silences: 5, reaching 42 of 49 lines

Configuration (one line here silences many files):
  pyproject.toml:7: ruff check D off everywhere (non-bug lint rules, no reason)
    reaches 2 files, 42 lines: extra/b.py (1 line), src/a.py (41 lines)

Inline:
  flake8: 2 silences (1 of everything, 2 with no reason; 47.6 per thousand lines)
    no reason (2: extra/b.py:1, src/a.py:1)
  ruff check: 2 silences (1 of everything, 2 with no reason; 47.6 per thousand lines)
    no reason (2: extra/b.py:1, src/a.py:1)

Totals (a file's lines count once):
  product: 5 silences reach 42 of 49 lines
```

## Usage

```sh
pip install git+https://github.com/found-empty/found_silent

found-silent report           # every silence, configuration first, with what each reaches
found-silent report --format json   # or markdown, html
found-silent check --baseline silences.json --update   # start the baseline, or lower it where counts fell
found-silent check --baseline silences.json            # fail if any count rose above it
```

`check` is a ratchet: it counts silences by category and tool, and a rise in any one count fails. `--update` lowers the baseline where counts fell and never raises one, so progress is locked in. Where something could not be read, `check` fails unless `--allow-unknown`. To accept a rise, delete the baseline and start it again.

## Design

- **Built on emptyproof.** Found Silent calls [emptyproof](https://github.com/found-empty/emptyproof)'s public API and keeps no readers of its own: `found-silent report` and `emptyproof --silences` give the same answers.
- **Markers are data, in emptyproof.** Each ecosystem's markers live in emptyproof's data files, so adding a language or a tool is a small pull request there, and both tools gain it.
- **Comments are understood, not grepped.** emptyproof separates comments and strings from code in each language without needing a build. A `NOLINT` inside a string literal is not a suppression.
- **Configuration is read too.** Build files, linter configs, baseline files and CI workflows have their own readers, because that's where the biggest silences live.
- **No exemptions for itself.** The silences in Found Silent's own code and configuration are counted like anything else.
- **Counting, not judging dead suppressions.** Where a tool can already find suppressions that no longer suppress anything (Ruff's `RUF100`, ESLint's `--report-unused-disable-directives`, Rust's `#[expect]`, golangci-lint's `nolintlint`), Found Silent reports whether that option is switched on.

## The Found Empty family

| Tool | What it does |
| --- | --- |
| [emptyproof](https://github.com/found-empty/emptyproof) | Checks whether a project's practices are enforced, not just present |
| [Mutant Strain](https://github.com/found-empty/mutant_strain) | Mutation testing for C++: do your tests prove anything? |
| [One More Warning](https://github.com/found-empty/one_more_warning) | Proposes the next compiler warning to enable |
| **Found Silent** | Counts every way a codebase silences its own checks |
| [emptywatch](https://github.com/found-empty/emptywatch) | Verifies settings and merge history match what the project claims |

Found Silent keeps the others honest: a new warning climbed with [One More Warning](https://github.com/found-empty/one_more_warning) only counts if the suppression count didn't rise to get there.
