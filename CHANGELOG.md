# Changelog

Format: [Keep a Changelog](https://keepachangelog.com)
Versioning: [Semantic Versioning](https://semver.org)

This file starts after 0.1.0, the only release before it; that release's history is in
the git log.

## [Unreleased]

## [0.1.1] — 2026-12-08

A patch: imports work in notebook cells (#7), runaway recursion cannot take the kernel
down on any nodus-lang the dependency floor admits (#1), the kernel reports the
nodus-lang version it runs (#4), and the packaging metadata is current. A local import
now writes nodus-lang's `.nodus/` bytecode cache in the notebook's directory, as
`nodus run` does.

### Changed

- **Packaging metadata is current.** The license is an SPDX expression (`MIT`) with
  `LICENSE` shipped in the distribution, the project lists keywords, classifiers and
  Issues/Changelog links, and the version is read from `nodus_jupyter.__version__`, so
  it is stated in one place.

### Fixed

- **#1: runaway recursion in a cell is an error, not a dead kernel, on every nodus-lang
  the dependency floor admits.** The kernel now caps call depth at nodus-lang's
  `MAX_STACK_DEPTH` (10,000 frames, the `nodus run` cap) itself. With nodus-lang 5.0.3 or
  later a VM already had that cap by default, so the cell stopped with `Call stack
  overflow`; with 4.0.0 to 5.0.2 recursion grew until the OS killed the kernel and the
  session with it. Cells still have no step or time limit.

- **#7: imports work in a notebook cell.** No import did before: a stdlib module with an
  alias, a local file with an alias and a flat import of a local file all compiled and
  then failed with `Undefined variable` or `Undefined function`, because the kernel
  compiled cells with `ModuleLoader.compile_only`, which does not load imports. Cells now
  load through `load_module_from_source`, as `nodus run` does. An import in one cell stays
  bound in later cells. Relative paths resolve from the notebook's directory, and
  importing a local file now writes nodus-lang's bytecode cache under `.nodus/` there.
  An import that is not found is reported without the `Compile error:` prefix it had.

- **#4: `kernel_info_reply` reports the nodus-lang version that runs the cells.**
  `language_info` had no `version`, so under messaging protocol 5.x the reply carried
  no language version at all, and the only version string, the `language_version`
  attribute, was a hard-coded `"4.0"`. Both now come from the loaded nodus-lang's
  `nodus.support.version`, so a notebook's metadata records which version produced
  it.

### Tooling

- **CI.** The repository had none. One `test` job runs ruff, the suite on Python 3.10
  to 3.13 and again at the `nodus-lang==4.0.0` floor, builds the distribution with
  `twine check` and a metadata check, and runs `live_test.py` against a real kernel
  from the built wheel.
