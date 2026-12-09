# Contributing to nodus-jupyter

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-jupyter.git
cd nodus-jupyter
pip install -e ".[dev]" ruff==0.17.6
```

`nodus-lang`, `ipykernel` and `jupyter-client` are runtime dependencies, so they come
with the package. To test against an unreleased nodus-lang, install its checkout
afterwards: `pip install -e path/to/nodus-lang`.

## Running tests and lint

```bash
pytest -q
ruff check .            # rule set stated in pyproject.toml
```

The unit tests build `NodusKernel` with `__new__`, skipping its ZMQ setup, so they test
`_run_cell`, completion and inspection but not the Jupyter wire protocol.
`live_test.py` covers that: it starts a real kernel through `jupyter_client` and runs
cells in it.

```bash
python -m nodus_jupyter install --user   # writes the `nodus` kernelspec for this python
python live_test.py
```

Run `install` with the Python that has your checkout installed: the kernelspec launches
whichever interpreter ran it.

## Code rules

- The kernel uses nodus-lang internals (`ModuleLoader.load_module_from_source`, `VM`),
  not the embedding API, so a nodus-lang release can break the kernel without any public
  API changing. CI installs nodus-lang from PyPI to catch that.
- The language version the kernel reports comes from `nodus.support.version`, the code
  that runs the cells, not from installed package metadata, which an editable install
  can leave stale.
- `live_test.py` matches IOPub messages to its own request by
  `parent_header.msg_id`. Any request it adds (such as `kernel_info`) sends its own
  busy and idle status there.
- A cell's output is everything after the sentinel `print` that separates the replayed
  earlier cells from the new one. Anything that changes how cells are joined has to keep
  that boundary.

## Submitting changes

`master` is protected: every change, the maintainer's included, goes through a pull
request, and nothing merges until the `test` check passes on a branch up to date with
`master`. Use "Update branch" on the PR if it falls behind.

1. Create a branch from `master` (or from a fork).
2. Add tests for any new behaviour, and run a new negative test against the unfixed
   code to see it fail.
3. Add an entry under `## [Unreleased]` in `CHANGELOG.md` in the same pull request, for
   any change a user could notice. Reference the issue number.
4. Bump the version only in a release, and only in `nodus_jupyter/__init__.py`:
   `pyproject.toml` reads it from there.
5. Open a pull request saying what changes and why. CI (`.github/workflows/ci.yml`) runs
   the `test` job: ruff, pytest on Python 3.10 (failing on any skip) and on 3.11-3.13, again at the nodus-lang 4.0.0 floor, a
   build checked with `twine check`, and `live_test.py` against the built wheel in a
   fresh virtual environment.

## Security

Report vulnerabilities privately, as `SECURITY.md` describes, not in a public issue.
