# Contributing to Copper and Code Studio

Thank you for your interest. This is a personal project, kept by one person: answers may take some
days, and not every proposal will be taken.

## Reporting a bug

Open an issue with the **Bug** template. Say:

- the version (**Help → About Copper and Code Studio**, or `copper-and-code-studio --version`) and how you installed it:
  the AppImage, the portable package for Windows, or from the sources;
- the operating system;
- what you did, what you expected and what happened, with the text of any error;
- if the bug needs a project, the smallest `project.json` that shows it.

A problem with a board (the firmware, the upload, the display) goes in the **Board** template,
with the board's name and what `import os; os.uname()` prints on it. Problems of the
firmware itself belong to
[copper-and-code-mcu-boards](https://github.com/Copper-And-Code/copper-and-code-mcu-boards) or
[copper-and-code-linux-boards](https://github.com/Copper-And-Code/copper-and-code-linux-boards).

A security problem is not reported in an issue: see [SECURITY.md](SECURITY.md).

## Building and testing

[Building, testing and packaging](docs/development.md) has everything: what to install, how to
build the runtime, how to run the test suite and the self-test. Before a pull request:

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q
```

The suite must pass, and a change in behaviour comes with a test. The CI runs the whole suite and
the self-test on Linux. On Windows it runs the self-test and the parts of the suite listed in
`.github/workflows/ci.yml`; to run one of them there, in PowerShell:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"; .venv\Scripts\python -m pytest -q tests/test_model.py
```

## Pull requests

- One change per pull request, with a description of what it changes and why.
- Code, comments, commit messages and documents in English. A document with an Italian version
  (`README.it.md`, the `docs/*.it.md` files) takes the same change in Italian, if you can: the
  site's tests check that each `docs/*.it.md` keeps the headings and code blocks of its English page.
  If you cannot, say so and it will be done.
- What you write in a document is what you checked: a claim that was not verified stays out, or
  says that it was not verified.
- The IDE is GPL-3.0-or-later, and the code it generates and the examples are MIT
  ([LICENSING.md](LICENSING.md)): a contribution is accepted under the licence of the folder it
  goes into.

## Contributions written with an AI assistant

They are welcome: most of this project was written by AI agents under the author's direction
([How it was built](docs/how-it-was-built.md)). Say so in the pull request, with the tool you
used, and read and test what you submit as if you had written it yourself: you answer for it.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).
