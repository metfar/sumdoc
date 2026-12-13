# sumweld — integrated in SumDoc 0.3.2.10

**SUM — Compare, align, edit, unite.**

Source: supplied sumweld 0.1.0a1 (2026-12-10). The editor (`app.py`) and table (`table.py`) are unchanged. The original distribution had no `.git` directory. Its documentation, examples, license, test report and package specification are preserved in `examples/sumweld/`; the SumDoc Git history is retained. No commit or push is made.

## Installation and migration

Use the same environment as the consolidated SUM packages: sumdiff >=0.2.10, sumtui >=0.8.0a34, sumui >=0.1.0a22; GUI additionally needs sumgui >=0.2.0a33 and its backend. Rich >=13 is explicit because the table imports it. SumDoc requires Python >=3.10.

If the old standalone `sumweld` distribution is installed, uninstall it **before** installing SumDoc to avoid two packages claiming the same launcher. Existing documents are not migrated or modified. Python imports change from `sumweld.app` to `sumdoc.sumweld.app`; no duplicate top-level package is installed.

```sh
python -m pip uninstall sumweld  # only if previously installed
python -m pip install -e '.[weld]'
# or: python -m pip install -e '.[weld-gui]'
# with all local dependencies already installed: python -m pip install --no-deps -e .
```

## Usage

```sh
sumdoc sumweld examples/sumweld/song/french.txt examples/sumweld/song/phonetics.txt examples/sumweld/song/spanish.txt
sumweld --compare examples/sumweld/code/a.py examples/sumweld/code/b.py examples/sumweld/code/c.py
sumweld --gui examples/sumweld/code/a.py examples/sumweld/code/b.py
python -m sumdoc.sumweld --version
```

The multicall `--version` displays SumDoc's version; the module command displays the original editor version. The default mode is parallel (line numbers); `--compare` / `--diff` aligns against a reference. The default backend is the original shared SUM backend selection. The original editor has no noninteractive output mode. The adapter rejects `-o`, `-d` and `--force`: files are saved explicitly by the editor, and the disk hash guard must remain effective. `--debug`, `--theme`, `--ignore-whitespace` and backend switches remain with the original parser.

## Controls and behavior

See [original README](examples/sumweld/ORIGINAL_README.md) for the complete controls and limitations. F4 switches table/full editors, F6 switches column, F7/Shift+F7 navigate differences, F8 transfers a difference, Ctrl+S saves the active document. A comparison is reference-anchored, not a semantic N-way merge. The disk snapshot is read-only. Changes remain in memory until saved.

## Verification

`tests/test_weld.py` is the original seven-test suite with the package import changed and a skip when optional dependencies are absent. `tests/test_weld_integration.py` checks registration, multicall routing and output-option rejection. Run with real consolidated dependencies:

```sh
python -m pytest -q tests/test_weld.py tests/test_weld_integration.py
python -m pytest -q
```

The original historical test report is not a new test result. Current verification is limited by unavailable SUM packages in the build environment; consult the separate verification log for results and do not treat mocked routing tests as UI validation. No new editing behavior or noninteractive CLI, TUI or GUI implementation has been added.
