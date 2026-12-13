# sumdoc.sumFormulae — v0.5

## Installation

From the SumDoc project root (the directory containing `pyproject.toml`):

```sh
python3 -m pip install -e .
# Optional Braille rendering:
python3 -m pip install -e '.[formulae]'
# Optional SymPy pretty-print API:
python3 -m pip install -e '.[formulae-symbolic]'
```

Existing SumDoc dependencies (`sumcore`, `sumui`, etc.) are unchanged. The formula engine itself needs only the Python standard library for text and supported conversions. Braille uses Matplotlib and Pillow; the optional `render_pretty()` API uses SymPy.

## CLI

```sh
sumdoc sumFormulae --demo
sumFormulae 'e^(iπ)+1=0'
sumformulae --mode ascii '(sin x)/x'
sumFormulae --render braille '\frac{\sin x}{x}' --columns 80
sumFormulae --input starmath --convert latex '{sin x} over x'
sumFormulae --input latex --convert starmath '\frac{\sin x}{x}'
sumFormulae --convert mathml 'e^(iπ)' -o euler.mml
sumFormulae --convert mathml 'e^(iπ)' -d output --name euler
printf '%s\n' '{sin x} over x' | sumFormulae --input starmath --convert latex -
```

`--input auto` and `--render unicode` are defaults; `--mode` aliases `--render`. Use `--input latex` to preserve explicit LaTeX token rules. `--convert` selects notation output instead of visual rendering. Output defaults to stdout; diagnostics go to stderr. `-o -` explicitly selects stdout. `-d` uses `formula` as basename unless `--name` is given. Existing files require `--force`. For an expression beginning with a dash, group it in braces (for example, `{-x}`) to avoid option parsing. SumDoc's multicall `--version` reports the package version; the standalone engine reports its own version.

The source file also remains executable independently: `python3 src/sumdoc/sumFormulae.py --demo`.

## Python API

```python
from sumdoc.sumFormulae import render, convert, parse_formula;

print(render(r'\frac{\sin x}{x}'));
print(convert('{sin x} over x', 'latex', 'starmath'));
print(render('e^(iπ)', mode='unicode', input_format='natural'));
```

## Scope and outstanding work

- Restricted LaTeX/MathText, StarMath and Presentation MathML; not a complete implementation of those languages. Natural is input only, with partial conversion support.
- The legacy text renderer and conversion presentation tree are not fully unified. MathText Braille has different coverage. Natural division and complex grouped scripts may render correctly but fail conversion.
- No symbolic simplification or evaluation; source ordering is preserved in the supported presentation subset.
- No ODF/DOCX extraction or OMML support, matrix/advanced typographic fidelity, TUI/GUI or live LibreOffice compatibility certification yet.
- Unicode alignment depends on terminal font and character width. Braille is an approximate raster presentation.

## Tests

```sh
python3 -m pytest -q tests/test_sumFormulae.py tests/test_formulae_integration.py
python3 -m pytest -q
```

Integration tests require the real SumDoc dependencies. The engine can also be tested standalone in an isolated directory by importing the source file directly.
