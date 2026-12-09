# nodus-jupyter

> **Status:** v0.1.0 — published on [PyPI](https://pypi.org/project/nodus-jupyter/).

Jupyter kernel for the [Nodus](https://github.com/Masterplanner25/Nodus) language. Write and run `.nd` files directly in JupyterLab, Jupyter Notebook, or VS Code notebooks.

## Install

```
pip install nodus-jupyter
python -m nodus_jupyter install
```

Then start Jupyter and select **Nodus** from the kernel list.

`install` writes a kernelspec named `nodus` whose command is the Python that ran
`install` (`<that python> -m nodus_jupyter run -f {connection_file}`), so run it with
the interpreter that has `nodus-jupyter` installed. Without options it installs the
kernelspec system-wide; `--user` installs it for the current user only, and
`--prefix <dir>` under a prefix (for example a virtual environment's `sys.prefix`).

## Features

- **Persistent state** — variables and functions defined in one cell are available in all subsequent cells. This works by re-running every earlier successful cell, silently, before each new cell, so earlier cells' side effects (file writes, tool calls, network requests) happen again each time. A cell that raised an error is not kept.
- **Imports** — `import "std:strings" as s`, `import "./helper.nd" as h` and flat `import "./helper.nd"` work as they do under `nodus run`, and stay bound in later cells. A relative path resolves from the notebook's directory (the kernel's working directory), and importing a local file writes nodus-lang's bytecode cache under `.nodus/` there, as `nodus run` does.
- **Tab completion** — keywords, builtins, stdlib modules, and user-defined names
- **Hover docs** — inspect builtin functions and stdlib modules inline
- **Multiline detection** — more open than closed `{`, `(` or `[` marks the input incomplete, so the console continues the line

## Requirements

- Python ≥ 3.10
- `nodus-lang >= 4.0.0`
- `ipykernel >= 6.0`
- `jupyter-client >= 7.0`

## Example

```nodus
# Cell 1
fn greet(name) {
    return "Hello, \(name)!"
}
```

```nodus
# Cell 2 — function from Cell 1 is available
print(greet("Nodus"))
```

Cell 2 prints:

```text
Hello, Nodus!
```

## Limits

Call depth is capped at 10,000 frames, the same cap as `nodus run`: runaway recursion
stops the cell with `Call stack overflow`, and the kernel and its session survive.
Cells have no step or time limit, because long-running cells are legitimate. Stop an
infinite loop with Jupyter's interrupt.

## VS Code

Works in VS Code notebooks: once the kernelspec is installed, select the Nodus kernel in the notebook kernel picker (provided by VS Code's Jupyter extension). The [Nodus Language](https://marketplace.visualstudio.com/items?itemName=MasterplanInfiniteWeave.nodus-lang) extension highlights the cells, whose language is `nodus`.

## License

MIT
