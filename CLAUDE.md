# nodus-jupyter — Claude instructions

## What this is, and where it sits

A Jupyter kernel for `.nd` code (`NodusKernel`, an `ipykernel` `Kernel` subclass), for
JupyterLab, Jupyter Notebook and VS Code notebooks. Published to **PyPI** as
`nodus-jupyter`; `python -m nodus_jupyter install` writes the `nodus` kernelspec,
`python -m nodus_jupyter run -f <connection file>` is what Jupyter launches.

- It depends on **`nodus-lang>=4.0.0`**, `ipykernel>=6.0` and `jupyter-client>=7.0`.
  The language lives at `C:\dev\Coding Language` (repo `Masterplanner25/Nodus`); its
  `CLAUDE.md` is the authority on the runtime and `.nd` syntax.
- It uses **nodus-lang internals, not the embedding API**: a `nodus.vm.vm.VM` and a
  `ModuleLoader` that owns it, calling `load_module_from_source` (the path `nodus run`
  takes), imported inside `_run_cell`. A refactor of any of them breaks this kernel with no public API
  having changed.
- It is a **registered dependent**: nodus-lang's release Gate 10a runs this suite
  (`tools/nodus_lang_dependents.json` there).
- Working notes: `docs/ecosystem/COMPANION_REPOS.md` § nodus-jupyter in the language repo.

## How a cell runs (read before changing `kernel.py`)

Every cell **re-compiles and re-runs every earlier successful cell** as a prefix, then a
sentinel `print`, then the new cell, and returns only the output after the sentinel. That
is how functions from earlier cells stay callable without rewriting bytecode addresses.
Consequences: earlier cells' side effects run again on every cell, and a cell that
raised is not added to the session.

The combined source is loaded with `ModuleLoader(vm=...).load_module_from_source`, so
imports are loaded and bound before the cell runs, and an import in an earlier cell
stays bound in later ones. **Do not go back to `ModuleLoader.compile_only`**: it compiles
the importing code only, and every imported name was undefined at run time (#7; nodus-lang's
`nodus dap` has the same defect, Masterplanner25/Nodus#1179). Relative imports resolve from
the kernel's working directory, and importing a local file writes nodus-lang's bytecode
cache under `.nodus/` there, as `nodus run` does.

The VM's only limit is the **call-depth cap**: `_run_cell` sets `max_frames` to
nodus-lang's `MAX_STACK_DEPTH` (10,000) itself (#1). A `VM` has defaulted to that since
nodus-lang 5.0.3, but the floor admits 4.x, where it was uncapped and runaway recursion
grew until the OS killed the kernel. `test_cap_does_not_rely_on_the_vm_default` patches
the default to `None` to prove the kernel sets its own. **No `max_steps` or deadline, by
the user's choice** (2026-12-08): long cells are legitimate, and Jupyter's interrupt stops
an infinite loop. Cells keep `nodus run`'s permissions (subprocess, network,
environment); denying them was considered for #1 and declined.

`language_info["version"]` (what `kernel_info_reply` sends) and `language_version` are
both `nodus.support.version.__version__`, the nodus-lang code actually loaded (#4). Not
`importlib.metadata`: in nodus-lang's `.venv` the editable install's metadata says
6.1.0 while the code is 6.4.0.

## Running and testing

```powershell
cd C:\dev\nodus-jupyter
PYTHONPATH="C:/dev/Coding Language/src" "C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
```

The unit tests need `ipykernel` installed, and build a `NodusKernel` with
`__new__` to skip its ZMQ setup, so they exercise `_run_cell`, completion and inspection,
not the wire protocol.

`live_test.py` (repo root, not collected by pytest) drives a real kernel through
`jupyter_client` using the installed **`nodus` kernelspec**:

```powershell
& "C:/dev/Coding Language/.venv/Scripts/python.exe" live_test.py
```

On this machine that kernelspec (`%APPDATA%\jupyter\kernels\nodus`) launches
`C:\dev\Coding Language\.venv\Scripts\python.exe -m nodus_jupyter`, and **nodus-jupyter
is not installed in that venv**. Both the tests and `live_test.py` work only because they
run from the repo root, which puts `nodus_jupyter` on the path; started from anywhere else
(a notebook in another directory), the kernel fails to import. `pip install -e .` into
`.venv` would fix that.

**CI** (`.github/workflows/ci.yml`) is one job named `test`: ruff 0.17.6 (rules stated in
`pyproject.toml`), pytest on 3.10 (no skips allowed) and on 3.11-3.13, again on 3.11 at the `nodus-lang==4.0.0` floor, build plus
`twine check`, then the built wheel installed in a fresh venv, its kernelspec written with
`python -m nodus_jupyter install --prefix <venv>`, and `live_test.py` run against it from
`/tmp`. That last step is the only check of the wire protocol. nodus-lang comes from PyPI,
so CI also catches a nodus-lang release that breaks the internals this kernel uses.

## Version: one place

`nodus_jupyter/__init__.py` (`__version__`, which `kernel.py` reports as
`implementation_version`). `pyproject.toml` reads it (`dynamic = ["version"]`), and CI
checks that the built wheel carries it.

## Release

1. Bump `__version__`, move `[Unreleased]` in `CHANGELOG.md` to the new version, and run
   the suite and `live_test.py`.
2. PR to `master` and merge it.
3. Clear `dist/`, then `python -m build` from a clean tree and
   `python -m twine check dist/*`.
4. `python -m twine upload dist/nodus_jupyter-X.Y.Z*` (account-scoped token in
   `~/.pypirc`). **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds.
6. `pip install nodus-jupyter==X.Y.Z` in a fresh venv to confirm. PyPI's JSON API and
   simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `master`, and it is protected** (since 2026-12-08): the `test`
  check is required, the branch must be up to date, admins included, no force-push or
  deletion. Every change goes through a PR; the user merges. Merged branches delete
  themselves. Commit with the
  `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>` trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge,
  even after "not". Only use them for issues the change resolves. Here `#1` is this
  repo's recursion issue; a nodus-lang issue needs `Masterplanner25/Nodus#N`.
- `CHANGELOG.md` gets its `[Unreleased]` entry in the same PR as the change. It starts
  after 0.1.0.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, replaced each session, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
