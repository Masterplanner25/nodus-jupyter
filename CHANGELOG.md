# Changelog

Format: [Keep a Changelog](https://keepachangelog.com)
Versioning: [Semantic Versioning](https://semver.org)

This file starts after 0.1.0, the only release before it; that release's history is in
the git log.

## [Unreleased]

### Changed

- **Packaging metadata is current.** The license is an SPDX expression (`MIT`) with
  `LICENSE` shipped in the distribution, the project lists keywords, classifiers and
  Issues/Changelog links, and the version is read from `nodus_jupyter.__version__`, so
  it is stated in one place.

### Fixed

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
