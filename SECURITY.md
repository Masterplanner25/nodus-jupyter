# Security Policy

## Supported versions

Fixes go into a new release of the latest minor version. They are not backported.

| Version | Supported |
|---|---|
| 0.1.x | Yes |

## What a notebook cell can do

A cell runs with the same permissions as `nodus run`: **it is not sandboxed.** It can
read and write files, read environment variables, start subprocesses and open network
connections, as the user who started Jupyter. Running a notebook you did not write is
running its code; read it first.

Every cell re-runs all earlier successful cells before it runs (that is how state
persists, see the README). An earlier cell's side effects, such as a file write, a
subprocess or a network request, happen again each time a later cell runs.

The kernel adds no network listener of its own. Jupyter starts it and talks to it over
the ports in the connection file it writes; securing those is Jupyter's job.

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Report privately to: **shawnknight@the-master-plan.com**

Include a description, steps to reproduce, the nodus-jupyter and nodus-lang versions,
and the potential impact. You will receive a response within 72 hours.

A vulnerability in nodus-lang itself (the compiler or runtime that runs the cells)
belongs to [Nodus](https://github.com/Masterplanner25/Nodus/security); report it there.
