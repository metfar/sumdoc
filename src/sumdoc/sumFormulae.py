#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#pylint:disable=W0301
#  
#  Copyright 2018- William Martinez Bas <metfar@gmail.com>
#  
#  This program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation; either version 2 of the License, or
#  (at your option) any later version.
#  
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#  
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, write to the Free Software
#  Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston,
#  MA 02110-1301, USA.
#  
#
#import warnings;
#warnings.filterwarnings("ignore", category=UserWarning);

"""sumFormulae: terminal formula renderer for SUM / sumdoc (v0.5).""";

import argparse;
import re;
from dataclasses import dataclass;
import unicodedata;
from io import BytesIO;
from shutil import get_terminal_size;
import sys;

__version__ = "0.5";


def render_braille(formula, columns=80, size=24, dpi=120, threshold=100):
    """Rasterize MathText and encode 2 x 4 pixel blocks as Braille.""";
    from matplotlib.mathtext import math_to_image;
    from matplotlib.font_manager import FontProperties;
    from PIL import Image, ImageOps;
    if columns < 1 or size <= 0 or dpi <= 0 or not 1 <= threshold <= 255:
        raise ValueError("Invalid render dimensions or threshold");
    formula = formula.strip();
    if not formula:
        raise ValueError("Empty formula");
    if not (formula.startswith('$') and formula.endswith('$')):
        formula = '$' + formula + '$';
    with BytesIO() as buffer:
        math_to_image(formula, buffer, prop=FontProperties(size=size, math_fontfamily='stix'),
                      dpi=dpi, format='png', color='black');
        buffer.seek(0);
        rgba = Image.open(buffer).convert('RGBA');
        white = Image.new('RGBA', rgba.size, 'white');
        ink = ImageOps.invert(Image.alpha_composite(white, rgba).convert('L'));
    bbox = ink.getbbox();
    if bbox is None:
        return '';
    ink = ink.crop(bbox);
    if ink.width > 2 * columns:
        height = max(1, round(ink.height * (2 * columns) / ink.width));
        ink = ink.resize((2 * columns, height), Image.Resampling.LANCZOS);
    width = ink.width + (-ink.width % 2);
    height = ink.height + (-ink.height % 4);
    canvas = Image.new('L', (width, height), 0);
    canvas.paste(ink, (0, 0));
    pixels = canvas.load();
    bits = ((0, 3), (1, 4), (2, 5), (6, 7));
    lines = [];
    for y in range(0, height, 4):
        line = [];
        for x in range(0, width, 2):
            mask = 0;
            for dy in range(4):
                for dx in range(2):
                    if pixels[x + dx, y + dy] >= threshold:
                        mask |= 1 << bits[dy][dx];
            line.append(chr(0x2800 + mask) if mask else ' ');
        lines.append(''.join(line).rstrip());
    return '\n'.join(lines);


def render_pretty(expression, unicode=True):
    """Compose a SymPy expression, not an untrusted source string.""";
    import sympy as sp;
    return sp.pretty(expression, use_unicode=unicode, wrap_line=False);


def demo_pretty(unicode=True):
    """Use explicitly constructed symbolic expressions for the demo.""";
    import sympy as sp;
    E, m, c, T, L, g, v, gamma = sp.symbols('E m c T L g v gamma');
    formulas = (sp.Eq(E, m*c**2, evaluate=False),
                sp.Eq(T, 2*sp.pi*sp.sqrt(L/g), evaluate=False),
                sp.Eq(gamma, 1/sp.sqrt(1-v**2/c**2), evaluate=False));
    return '\n\n'.join(render_pretty(expr, unicode) for expr in formulas);


# Text layout preserves source order; no symbolic evaluation or eval().
def cell_width(text):
    return sum(0 if unicodedata.category(c) in ('Mn', 'Me') else 2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1 for c in text);


def pad(text, width, center=False):
    missing = width - cell_width(text);
    left = missing // 2 if center else 0;
    return ' ' * left + text + ' ' * (missing - left);


@dataclass(frozen=True)
class Box:
    rows: tuple;
    baseline: int = 0;

    @property
    def width(self):
        return max(map(cell_width, self.rows), default=0);

    @property
    def height(self):
        return len(self.rows);

    def line(self, y):
        return pad(self.rows[y], self.width) if 0 <= y < self.height else ' ' * self.width;


def atom(text):
    return Box((text,));


def join(*boxes):
    if not boxes:
        return atom('');
    top = max(b.baseline for b in boxes);
    bottom = max(b.height - b.baseline - 1 for b in boxes);
    return Box(tuple(''.join(b.line(y - top + b.baseline) for b in boxes)
                     for y in range(top + bottom + 1)), top);


def fraction(a, b, unicode):
    width = max(a.width, b.width, 1);
    # Make the outer bar longer than any nested fraction bar.
    if a.height > 1 or b.height > 1:
        width += 2;
    return Box(tuple(pad(row, width, True) for row in a.rows) +
               (('─' if unicode else '-') * width,) +
               tuple(pad(row, width, True) for row in b.rows), a.height);


def delimit(b, left, right, unicode):
    """Keep explicit delimiters visible, extending them around tall boxes.""";
    if b.height == 1:
        return join(atom(left), b, atom(right));
    if unicode and (left, right) == ('(', ')'):
        l, r = ('⎛', '⎜', '⎝'), ('⎞', '⎟', '⎠');
    elif unicode and (left, right) == ('[', ']'):
        l, r = ('⎡', '⎢', '⎣'), ('⎤', '⎥', '⎦');
    elif (left, right) == ('(', ')'):
        l, r = ('/', '|', '\\'), ('\\', '|', '/');
    else:
        l, r = (left, '|', left), (right, '|', right);
    rows = tuple(l[0 if y == 0 else 2 if y == b.height-1 else 1] + b.line(y) +
                 r[0 if y == 0 else 2 if y == b.height-1 else 1] for y in range(b.height));
    return Box(rows, b.baseline);


def radical(b, unicode, index=None):
    # Monospaced radical with a continuous vinculum over the radicand.
    prefix = '√' if unicode else '\\/';
    width = cell_width(prefix);
    rows = (' ' * width + ('‾' if unicode else '_') * b.width,);
    rows += tuple((prefix if y == b.baseline else ' ' * width) + b.line(y)
                  for y in range(b.height));
    root = Box(rows, b.baseline + 1);
    return join(scripts(atom(''), None, index, unicode), root) if index else root;


SUPERS = dict(zip('0123456789+-=()in', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁱⁿ'));
SUBS = dict(zip('0123456789+-=()ae hijklmnoprstuvx'.replace(' ', ''), '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ'));


def compact_script(b, mapping):
    if b is None:
        return '';
    if b.height == 1 and all(c in mapping for c in b.rows[0]):
        return ''.join(mapping[c] for c in b.rows[0]);
    return None;


def scripts(base, sub, sup, unicode):
    if unicode and sub is None and sup is not None:
        compact = compact_script(sup, SUPERS);
        if compact is not None:
            return join(base, atom(compact));
    if unicode and sup is None and sub is not None:
        compact = compact_script(sub, SUBS);
        if compact is not None:
            return join(base, atom(compact));
    width = max(sub.width if sub else 0, sup.width if sup else 0);
    above = sup.rows if sup else ();
    below = sub.rows if sub else ();
    side = Box(tuple(pad(row, width) for row in above) + (' ' * width,) +
               tuple(pad(row, width) for row in below), len(above));
    return join(base, side);


GREEK = dict(zip('alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi omicron pi varpi rho varrho sigma varsigma tau upsilon phi varphi chi psi omega'.split(),
                 'α β γ δ ε ϵ ζ η θ ϑ ι κ λ μ ν ξ ο π ϖ ρ ϱ σ ς τ υ ϕ φ χ ψ ω'.split()));
GREEK.update(dict(zip('Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega'.split(), 'Γ Δ Θ Λ Ξ Π Σ Υ Φ Ψ Ω'.split())));
SYMBOLS = {'sum': '∑', 'prod': '∏', 'int': '∫', 'oint': '∮', 'partial': '∂', 'nabla': '∇', 'hbar': 'ℏ', 'infty': '∞', 'cdot': '·', 'times': '×', 'geq': '≥', 'leq': '≤', 'neq': '≠', 'approx': '≈', 'pm': '±', 'mp': '∓', 'Rightarrow': '⇒', 'rightarrow': '→', 'to': '→', 'leftarrow': '←', 'Leftrightarrow': '⇔'};
ASCII_SYMBOLS = {'sum': 'sum', 'prod': 'prod', 'int': 'int', 'oint': 'oint', 'partial': 'partial', 'nabla': 'nabla', 'hbar': 'hbar', 'infty': 'inf', 'cdot': '*', 'times': 'x', 'geq': '>=', 'leq': '<=', 'neq': '!=', 'approx': '~=', 'pm': '+/-', 'mp': '-/+', 'Rightarrow': '=>', 'rightarrow': '->', 'to': '->', 'leftarrow': '<-', 'Leftrightarrow': '<=>'};
FUNCTIONS = set('sin cos tan cot sec csc sinh cosh tanh log ln exp lim max min det gcd'.split());


def natural_aliases(source):
    """Recognize standalone pi spellings in natural notation only.""";
    return re.sub(r'(?<![\w\\%])(?:pi|Pi|PI)(?!\w)', 'π', source);


class FormulaParser:
    """Restricted MathText/LaTeX presentation parser; never evaluates input.""";
    def __init__(self, source, unicode=True, natural=False):
        self.natural = natural;
        self.source = (natural_aliases(source) if natural else source).strip();
        if self.source.startswith('$') and self.source.endswith('$'):
            self.source = self.source[1:-1];
        self.pos = 0;
        self.unicode = unicode;

    def peek(self):
        return self.source[self.pos:self.pos+1];

    def spaces(self):
        while self.peek() and self.peek().isspace():
            self.pos += 1;

    def error(self, message):
        raise ValueError(f'{message} at character {self.pos + 1}');

    def parse(self):
        result = self.sequence();
        if self.pos != len(self.source):
            self.error('Unexpected token');
        if not result.width:
            self.error('Empty formula');
        return result;

    def sequence(self, stop=''):
        """Compose additive terms and explicit products; slash is a real operator.""";
        output = [];
        term = [];
        while True:
            self.spaces();
            ch = self.peek();
            if not ch or ch == stop:
                break;
            if ch in '})]^_':
                self.error('Unexpected delimiter or script');
            if ch == '/':
                self.pos += 1;
                term.append(('/', None, None));
                continue;
            start = self.pos;
            name = self.function_name();
            bare = None;
            if ch in '([':
                closing = ')' if ch == '(' else ']';
                bare = self.group(ch, closing);
                base = delimit(bare, ch, closing, self.unicode);
            elif name and ch != '\\':
                self.pos += len(name);
                base = atom(name + ' ');
            else:
                base = self.primary();
            source = self.source[start:self.pos];
            sub = sup = None;
            self.spaces();
            while self.peek() in ('_', '^'):
                kind = self.peek();
                self.pos += 1;
                arg = self.script_argument();
                if kind == '_':
                    if sub is not None:
                        self.error('Duplicate subscript');
                    sub = arg;
                else:
                    if sup is not None:
                        self.error('Duplicate superscript');
                    sup = arg;
                self.spaces();
            if sub is not None or sup is not None:
                base = scripts(base, sub, sup, self.unicode);
                bare = None;
                name = None;
            if source in ('+', '-', '=', '<', '>', '*', ',', ';',
                          r'\cdot', r'\times', r'\geq', r'\leq', r'\neq',
                          r'\approx', r'\pm', r'\mp', r'\Rightarrow',
                          r'\rightarrow', r'\to', r'\leftarrow', r'\Leftrightarrow'):
                # Unary signs belong to their operand, not to a preceding term.
                if source in ('+', '-') and (not term or term[-1][0] == '/'):
                    term.append(('atom', atom('−' if source == '-' and self.unicode else source), None));
                    continue;
                if term:
                    output.append(self.term(term));
                    term = [];
                output.append(base);
            else:
                term.append(('function' if name else 'group' if bare is not None else 'atom', base, bare));
        if term:
            output.append(self.term(term));
        return join(*output);

    def function_name(self):
        """Recognize a complete conventional function name, not sinx or cost.""";
        match = re.match(r'\\?([A-Za-z]+)', self.source[self.pos:]);
        return match.group(1) if match and match.group(1) in FUNCTIONS else None;

    def term(self, tokens, strip_group=False):
        """Implicit products bind more tightly than slash; slash associates left.""";
        # An unparenthesized leading function takes the following quotient.
        # An explicitly delimited argument, e.g. sin(x)/x, ends at its closing delimiter.
        if (len(tokens) > 1 and tokens[0][0] == 'function'
                and tokens[1][0] not in ('group', '/')
                and any(t[0] == '/' for t in tokens[1:])):
            function = tokens[0][1];
            arg = self.term(tokens[1:]);
            return join(function, delimit(arg, '(', ')', self.unicode));
        if not any(t[0] == '/' for t in tokens):
            if strip_group and len(tokens) == 1 and tokens[0][2] is not None:
                return tokens[0][2];
            return join(*(t[1] for t in tokens));
        parts = [[]];
        for token in tokens:
            if token[0] == '/':
                parts.append([]);
            else:
                parts[-1].append(token);
        if any(not part for part in parts):
            self.error('Missing division operand');
        result = self.term(parts[0], True);
        for part in parts[1:]:
            result = fraction(result, self.term(part, True), self.unicode);
        return result;

    def group(self, opening='{', closing='}'):
        self.spaces();
        if self.peek() != opening:
            self.error(f'Expected {opening}');
        self.pos += 1;
        b = self.sequence(closing);
        if self.peek() != closing:
            self.error(f'Expected {closing}');
        self.pos += 1;
        return b;

    def script_argument(self):
        self.spaces();
        if self.natural and self.peek() == '(':
            b = self.group('(', ')');
            if not b.width:
                self.error('Empty script');
            return b;
        if self.natural:
            match = re.match(r'[0-9]+(?:\.[0-9]+)?', self.source[self.pos:]);
            if match:
                self.pos += len(match.group());
                return atom(match.group());
        if self.peek() in ('(', ')', '[', ']'):
            self.error('Use braces for a compound script or natural notation');
        b = self.argument();
        if not b.width:
            self.error('Empty script');
        return b;

    def argument(self):
        self.spaces();
        if not self.peek() or self.peek() in '}_^]':
            self.error('Missing argument');
        return self.group() if self.peek() == '{' else self.primary();

    def primary(self):
        ch = self.peek();
        if ch == '{':
            return self.group();
        if ch != '\\':
            self.pos += 1;
            if not ch.isprintable() or ch == '$':
                self.error('Invalid character');
            if not self.unicode and not ch.isascii():
                reverse = {value: key for key, value in GREEK.items()};
                reverse.update({value: ASCII_SYMBOLS[key] for key, value in SYMBOLS.items()});
                if ch not in reverse:
                    self.error(f'No ASCII mapping for {ch}');
                ch = reverse[ch];
            if ch in '=+-<>':
                ch = ' ' + ('−' if ch == '-' and self.unicode else ch) + ' ';
            return atom(ch);
        self.pos += 1;
        start = self.pos;
        while self.peek() and self.peek().isascii() and self.peek().isalpha():
            self.pos += 1;
        name = self.source[start:self.pos];
        if not name:
            name = self.peek();
            if not name:
                self.error('Incomplete command');
            self.pos += 1;
        if name in ('frac', 'dfrac', 'tfrac'):
            return fraction(self.argument(), self.argument(), self.unicode);
        if name == 'sqrt':
            self.spaces();
            index = self.group('[', ']') if self.peek() == '[' else None;
            return radical(self.argument(), self.unicode, index);
        if name in ('mathrm', 'mathbf', 'mathit', 'mathsf', 'text', 'operatorname'):
            return self.group();
        if name in ('vec', 'hat', 'bar', 'dot', 'ddot', 'overline'):
            b = self.argument();
            mark = {'vec': '\u20d7', 'hat': '\u0302', 'bar': '\u0304', 'dot': '\u0307', 'ddot': '\u0308'};
            if self.unicode and name in mark and b.height == b.width == 1:
                return atom(b.rows[0] + mark[name]);
            line = {'vec': '→' if self.unicode else '>', 'hat': '^', 'dot': '.', 'ddot': '..'}.get(name, ('─' if self.unicode else '-') * b.width);
            width = max(cell_width(line), b.width);
            return Box((pad(line, width, True),) + tuple(pad(row, width, True) for row in b.rows), b.baseline+1);
        if name in GREEK:
            return atom(GREEK[name] if self.unicode else name);
        if name in SYMBOLS:
            value = SYMBOLS[name] if self.unicode else ASCII_SYMBOLS[name];
            return atom(' ' + value + ' ' if name in ('cdot', 'times', 'geq', 'leq', 'neq', 'approx', 'pm', 'mp', 'Rightarrow', 'rightarrow', 'to', 'leftarrow', 'Leftrightarrow') else value);
        if name in FUNCTIONS:
            return atom(name + ' ');
        if name in (',', ';', ':', ' ', 'quad', 'qquad'):
            return atom('  ' if name in ('quad', 'qquad') else ' ');
        if name == '!':
            return atom('');
        if name in ('{', '}', '%', '#', '_', '$', '&', '|'):
            return atom(name);
        if name in ('left', 'right'):
            self.spaces();
            delimiter = self.peek();
            if delimiter and delimiter in '()[]|.':
                self.pos += 1;
                return atom('' if delimiter == '.' else delimiter);
            if delimiter == '\\':
                return self.primary();
            self.error('Unsupported delimiter');
        self.error(f'Unsupported command \\{name}');


def render_text(formula, unicode=True, natural=False):
    """Render source notation directly into a monospaced text block.""";
    if not isinstance(formula, str):
        raise TypeError('Formula must be a string');
    b = FormulaParser(formula, unicode, natural).parse();
    return '\n'.join(row.rstrip() for row in b.rows);


# Presentation tree for a deliberately restricted interchange profile.
# Tuples contain node type followed by immutable children or a token value.
FORMATS = ('latex', 'starmath', 'mathml');
INPUT_FORMATS = (*FORMATS, 'natural');
CONVERT_SYMBOLS = {'times': 'times', 'cdot': 'cdot', 'geq': '>=', 'leq': '<=', 'neq': '<>', 'approx': 'approx', 'pm': '+-', 'mp': '-+', 'infty': 'infinity', 'partial': 'partial', 'nabla': 'nabla', 'sum': 'sum', 'prod': 'prod', 'int': 'int', 'oint': 'lint'};
CONVERT_ACCENTS = ('vec', 'hat', 'bar', 'dot', 'ddot', 'overline');
STAR_ACCENTS = {'overline': 'overline', **{k:k for k in CONVERT_ACCENTS if k != 'overline'}};
STAR_GREEK = {k if k.islower() else k.upper(): k for k in GREEK if not k.startswith('var')};
STAR_SYMBOLS = {v:k for k,v in CONVERT_SYMBOLS.items()};
TOKEN = re.compile(r'\\[A-Za-z]+|%[A-Za-z]+|>=|<=|<>|\+\-|-\+|[A-Za-z]+|[0-9]+(?:\.[0-9]+)?|[^\s]');


def row(nodes):
    items = [];
    for n in nodes:
        if n[0] == 'row':
            items.extend(n[1:]);
        else:
            items.append(n);
    if not items:
        raise ValueError('Empty expression in interchange profile');
    return items[0] if len(items) == 1 else ('row', *items);


class InterchangeParser:
    """Read a conservative shared presentation subset, without evaluation.""";
    def __init__(self, source, fmt):
        self.star = fmt == 'starmath';
        self.natural = fmt == 'natural';
        source = (natural_aliases(source) if self.natural else source).strip();
        if not self.star and source.startswith('$') and source.endswith('$'):
            source = source[1:-1];
        self.tokens = [];
        for t in TOKEN.findall(source):
            if not self.star and t.isascii() and t.isalpha() and not (self.natural and t in FUNCTIONS):
                self.tokens.extend(t);
            else:
                self.tokens.append(t);
        self.i = 0;

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else '';

    def take(self):
        t = self.peek();
        if not t:
            raise ValueError('Unexpected end of formula');
        self.i += 1;
        return t;

    def expect(self, token):
        if self.take() != token:
            raise ValueError(f'Expected {token}');

    def parse(self):
        n = self.sequence();
        if self.peek():
            raise ValueError(f'Unexpected token {self.peek()}');
        return n;

    def sequence(self, stop=''):
        # Explicit over is parsed as a binary operator in StarMath only.
        # Do not absorb implicit neighbours into its operands.
        nodes = [];
        while self.peek() and self.peek() != stop:
            n = self.item();
            while self.star and self.peek() == 'over':
                if nodes and (nodes[-1][0] == 'op' and nodes[-1][1] == '*' or nodes[-1][0] == 'symbol' and nodes[-1][1] in ('times', 'cdot')):
                    raise ValueError('Group the numerator explicitly when mixing over and multiplication');
                self.take();
                denominator = self.item();
                if n[0] == 'op' or denominator[0] == 'op':
                    raise ValueError('Group compound fraction operands explicitly');
                n = ('frac', n, denominator);
            nodes.append(n);
        return row(nodes);

    def group(self, end):
        n = self.sequence(end);
        self.expect(end);
        return n;

    def argument(self):
        if not self.star and not self.natural and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', self.peek()) and len(self.peek()) > 1:
            token = self.peek();
            self.tokens[self.i:self.i+1] = [token[0], token[1:]];
        return self.primary();

    def item(self):
        n = self.primary();
        sub = sup = None;
        while self.peek() in ('^', '_') or (self.star and self.peek() in ('sub', 'sup')):
            op = self.take();
            # StarMath reads complete tokens; braces delimit compound arguments.
            if self.natural and self.peek() == '(':
                self.take();
                arg = self.group(')');
            else:
                if not self.star and not self.natural and self.peek() in ('(', '['):
                    raise ValueError('Use braces for a compound LaTeX script');
                arg = self.argument();
            if op in ('_', 'sub'):
                if sub is not None:
                    raise ValueError('Duplicate subscript');
                sub = arg;
            else:
                if sup is not None:
                    raise ValueError('Duplicate superscript');
                sup = arg;
        return ('scripts', n, sub, sup) if sub is not None or sup is not None else n;

    def primary(self):
        t = self.take();
        if t == '{':
            return self.group('}');
        if t in ('(', '['):
            close = ')' if t == '(' else ']';
            return ('delim', t, close, self.group(close));
        if self.star and t == 'left':
            left = self.take();
            if left not in ('(', '['):
                raise ValueError('Unsupported scalable delimiter');
            n = self.group('right');
            right = self.take();
            if (left, right) not in (('(', ')'), ('[', ']')):
                raise ValueError('Mismatched scalable delimiter');
            return ('delim', left, right, n);
        name = t[1:] if t.startswith('\\') else t;
        if not self.star and name in ('frac', 'dfrac', 'tfrac'):
            return ('frac', self.argument(), self.argument());
        if name == 'sqrt' or (self.star and name == 'nroot'):
            index = None;
            if self.star and name == 'nroot':
                index = self.primary();
            elif not self.star and self.peek() == '[':
                self.take();
                index = self.group(']');
            return ('root', self.argument(), index);
        if name in CONVERT_ACCENTS:
            return ('accent', name, self.argument());
        if self.star and t.startswith('%'):
            if t[1:] in STAR_GREEK:
                return ('greek', STAR_GREEK[t[1:]]);
            raise ValueError(f'Unsupported StarMath symbol {t}');
        if not self.star and t.startswith('\\') and name in GREEK and name in STAR_GREEK.values():
            return ('greek', name);
        if self.natural and t in GREEK.values():
            names = {value: key for key, value in GREEK.items() if key in STAR_GREEK.values()};
            if t not in names:
                raise ValueError(f'Unsupported interchange Greek symbol {t}');
            return ('greek', names[t]);
        if (self.star or self.natural or t.startswith('\\')) and name in FUNCTIONS:
            return ('function', name);
        if self.star and t in STAR_SYMBOLS:
            return ('symbol', STAR_SYMBOLS[t]);
        if not self.star and t.startswith('\\') and name in CONVERT_SYMBOLS:
            return ('symbol', name);
        if re.fullmatch(r'[A-Za-z]|[0-9]+(?:\.[0-9]+)?', t):
            return ('atom', t);
        if t in ('+', '-', '=', '<', '>', ',', '.','!'):
            return ('op', t);
        raise ValueError(f'Unsupported interchange token {t!r}');


def emit_formula(n, fmt):
    star = fmt == 'starmath';
    def emit(x):
        return emit_formula(x, fmt);
    def group(x):
        return '{' + emit(x) + '}';
    kind, *args = n;
    if kind in ('atom', 'op'):
        return args[0];
    if kind == 'greek':
        return ('%' + (args[0] if args[0].islower() else args[0].upper())) if star else '\\' + args[0];
    if kind == 'function':
        return args[0] if star else '\\' + args[0];
    if kind == 'symbol':
        return CONVERT_SYMBOLS[args[0]] if star else '\\' + args[0];
    if kind == 'row':
        return ' '.join(map(emit, args));
    if kind == 'frac':
        return group(args[0]) + ' over ' + group(args[1]) if star else '\\frac' + group(args[0]) + group(args[1]);
    if kind == 'root':
        body, index = args;
        if star:
            return ('nroot ' + group(index) if index is not None else 'sqrt') + ' ' + group(body);
        return '\\sqrt' + ('[' + emit(index) + ']' if index is not None else '') + group(body);
    if kind == 'accent':
        return (args[0] + ' ' if star else '\\' + args[0]) + group(args[1]);
    if kind == 'delim':
        l, r, body = args;
        return 'left ' + l + ' ' + emit(body) + ' right ' + r if star else l + emit(body) + r;
    if kind == 'scripts':
        base, sub, sup = args;
        value = group(base) if base[0] in ('row', 'scripts', 'frac', 'root', 'accent') else emit(base);
        if sub is not None:
            value += (' sub ' if star else '_') + group(sub);
        if sup is not None:
            value += (' sup ' if star else '^') + group(sup);
        return value;
    raise ValueError(f'Unsupported presentation node {kind}');


def detect_input(source):
    if re.match(r'\s*<(?:[\w.-]+:)?math(?:\s|>)', source) or source.lstrip().startswith('<?xml'):
        return 'mathml';
    if re.search(r'%[A-Za-z]+|\b(over|sub|sup|nroot|sqrt|from|left|right)\b', source) and '\\' not in source:
        return 'starmath';
    if re.search(r'[_^]\s*\(|(?<![\w\\%])(?:pi|Pi|PI)(?!\w)', source) or any(c in GREEK.values() for c in source):
        return 'natural';
    return 'latex';


def parse_formula(source, input_format='auto'):
    fmt = detect_input(source) if input_format == 'auto' else input_format;
    if fmt not in INPUT_FORMATS:
        raise ValueError(f'Unsupported input format {fmt}');
    if fmt == 'mathml':
        return read_mathml(source);
    return InterchangeParser(source, fmt).parse();


def convert(source, output_format, input_format='auto'):
    if output_format not in FORMATS:
        raise ValueError(f'Unsupported output format {output_format}');
    tree = parse_formula(source, input_format);
    if output_format == 'mathml':
        return write_mathml(tree);
    return emit_formula(tree, output_format);


# Presentation MathML subset; unknown elements and attributes are rejected
# rather than silently discarded. No DTDs or entity declarations accepted.
MATH_NS = 'http://www.w3.org/1998/Math/MathML';

def write_mathml(tree):
    import xml.etree.ElementTree as ET;
    def el(tag, *children, text=None, **attrs):
        e = ET.Element(tag, attrs);
        e.text = text;
        e.extend(children);
        return e;
    def build(n):
        k, *a = n;
        if k == 'atom':
            return el('mn' if a[0][0].isdigit() else 'mi', text=a[0]);
        if k == 'op':
            return el('mo', text=a[0]);
        if k == 'greek':
            return el('mi', text=GREEK[a[0]]);
        if k == 'symbol':
            return el('mo', text=SYMBOLS[a[0]]);
        if k == 'function':
            return el('mi', text=a[0], mathvariant='normal');
        if k == 'row':
            return el('mrow', *map(build, a));
        if k == 'frac':
            return el('mfrac', *map(build, a));
        if k == 'root':
            return el('mroot', build(a[0]), build(a[1])) if a[1] is not None else el('msqrt', build(a[0]));
        if k == 'delim':
            return el('mrow', el('mo', text=a[0], fence='true'), build(a[2]), el('mo', text=a[1], fence='true'));
        if k == 'accent':
            marks = {'vec':'→', 'hat':'^', 'bar':'¯', 'dot':'˙', 'ddot':'¨', 'overline':'‾'};
            return el('mover', build(a[1]), el('mo', text=marks[a[0]]), accent='true');
        if k == 'scripts':
            b, lo, hi = a;
            return el('msubsup', build(b), build(lo), build(hi)) if lo is not None and hi is not None else el('msub' if lo is not None else 'msup', build(b), build(lo if lo is not None else hi));
        raise ValueError(f'Unsupported MathML node {k}');
    return ET.tostring(el('math', build(tree), xmlns=MATH_NS), encoding='unicode');


def read_mathml(source):
    import xml.etree.ElementTree as ET;
    if re.search(r'<!\s*(DOCTYPE|ENTITY)', source, re.I):
        raise ValueError('DTD/entity declarations are not allowed');
    try:
        root = ET.fromstring(source);
    except ET.ParseError as exc:
        raise ValueError(f'Invalid MathML: {exc}') from exc;
    def tag(e):
        if e.tag.startswith('{' + MATH_NS + '}'):
            return e.tag.split('}', 1)[1];
        if '{' in e.tag:
            raise ValueError('Unsupported XML namespace');
        return e.tag;
    greek = {v:k for k,v in GREEK.items() if k in STAR_GREEK.values()};
    symbols = {SYMBOLS[k]:k for k in CONVERT_SYMBOLS};
    marks = {'→':'vec', '^':'hat', '¯':'bar', '˙':'dot', '¨':'ddot', '‾':'overline'};
    def read(e):
        t = tag(e);
        children = list(e);
        value = (e.text or '').strip();
        attrs = dict(e.attrib);
        if any((x.tail or '').strip() for x in children) or (children and value):
            raise ValueError('Unsupported mixed MathML content');
        if t in ('mi', 'mn', 'mo') and not children:
            if t == 'mi' and value in FUNCTIONS and attrs in ({}, {'mathvariant':'normal'}):
                return ('function', value);
            if attrs:
                raise ValueError(f'Unsupported MathML attributes: {attrs}');
            if t == 'mi' and value in greek:
                return ('greek', greek[value]);
            if t == 'mo' and value in symbols:
                return ('symbol', symbols[value]);
            if t == 'mo' and value in ('+', '-', '−', '=', '<', '>', ',', '.', '!'):
                return ('op', '-' if value == '−' else value);
            if (t == 'mi' and re.fullmatch('[A-Za-z]', value)) or (t == 'mn' and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value)):
                return ('atom', value);
            raise ValueError(f'Unsupported MathML token {value!r}');
        if t == 'mrow' and not attrs and len(children) == 3 and tag(children[0]) == tag(children[-1]) == 'mo' and children[0].attrib == children[-1].attrib == {'fence':'true'}:
            l, r = children[0].text, children[-1].text;
            if (l,r) in (('(', ')'), ('[', ']')):
                return ('delim', l, r, read(children[1]));
        if t == 'mover' and attrs == {'accent':'true'} and len(children) == 2 and tag(children[1]) == 'mo' and not children[1].attrib and children[1].text in marks:
            return ('accent', marks[children[1].text], read(children[0]));
        if attrs:
            raise ValueError(f'Unsupported MathML attributes: {attrs}');
        if t in ('math', 'mrow'):
            return row(map(read, children));
        if t == 'mfrac' and len(children) == 2:
            return ('frac', *map(read, children));
        if t == 'msqrt' and children:
            return ('root', row(map(read, children)), None);
        if t == 'mroot' and len(children) == 2:
            return ('root', *map(read, children));
        if t in ('msub', 'msup') and len(children) == 2:
            base, script = map(read, children);
            return ('scripts', base, script if t == 'msub' else None, script if t == 'msup' else None);
        if t == 'msubsup' and len(children) == 3:
            return ('scripts', *map(read, children));
        raise ValueError(f'Unsupported MathML element {t}');
    if tag(root) != 'math':
        raise ValueError('Expected MathML math root');
    return read(root);


def render(formula, mode='unicode', input_format='auto', **options):
    """Public dispatcher suitable for use by sumdoc.""";
    fmt = detect_input(formula) if input_format == 'auto' else input_format;
    if fmt not in INPUT_FORMATS:
        raise ValueError(f'Unsupported input format {fmt}');
    if mode in ('unicode', 'ascii'):
        if fmt not in ('latex', 'natural'):
            formula = convert(formula, 'latex', fmt);
        return render_text(formula, unicode=(mode == 'unicode'), natural=(fmt == 'natural'));
    if mode == 'braille':
        if fmt != 'latex':
            formula = convert(formula, 'latex', fmt);
        return render_braille(formula, **options);
    raise ValueError(f'Unsupported mode: {mode}');


DEMO = (r'E=mc^2', r'T=2\pi\sqrt{\frac{L}{g}}',
        r'\gamma=\frac{1}{\sqrt{1-v^2/c^2}}', r'\frac{\sin x}{x}');


def create_parser(parser=None):
    if parser is None:
        parser = argparse.ArgumentParser(description=__doc__);
    parser.add_argument('formula', nargs='?', help='Formula source, or - to read UTF-8 text from stdin');
    parser.add_argument('--render', '--mode', dest='mode', choices=('unicode', 'ascii', 'braille'), default='unicode', help='Output mode (default: unicode)');
    parser.add_argument('--input', dest='input_format', choices=('auto', *INPUT_FORMATS), default='auto', help='Input notation');
    parser.add_argument('--convert', choices=FORMATS, help='Convert source notation instead of rendering');
    parser.add_argument('--demo', action='store_true', help='Print sample equations');
    parser.add_argument('--columns', type=int, default=get_terminal_size((80, 24)).columns, help='Braille: maximum columns');
    parser.add_argument('--size', type=float, default=24, help='Braille: font size in points');
    parser.add_argument('--dpi', type=int, default=120, help='Braille: raster resolution');
    parser.add_argument('--threshold', type=int, default=100, help='Braille: ink threshold');
    parser.add_argument('--version', action='version', version=f'sumFormulae {__version__}');
    return parser;


def format_arguments(args, parser, stdin=None):
    """Produce text for both the standalone and multicall front ends.""";
    if args.demo and args.formula is not None:
        parser.error('Choose a formula or --demo');
    if not args.demo and args.formula is None:
        parser.error('Provide a formula or --demo');
    if args.formula == '-':
        source = (sys.stdin if stdin is None else stdin).read().strip();
        if not source:
            parser.error('Empty formula on stdin');
        formulas = (source,);
    else:
        formulas = DEMO if args.demo else (args.formula,);
    options = dict(columns=args.columns, size=args.size, dpi=args.dpi, threshold=args.threshold) if args.mode == 'braille' else {};
    try:
        if args.convert:
            return '\n\n'.join(convert(f, args.convert, args.input_format) for f in formulas);
        else:
            return '\n\n'.join(render(f, args.mode, input_format=args.input_format, **options) for f in formulas);
    except (ValueError, RecursionError) as exc:
        parser.error(str(exc) or 'Expression is too deeply nested');


def main(arguments=None):
    parser = create_parser();
    print(format_arguments(parser.parse_args(arguments), parser));
    return 0;


if __name__ == '__main__':
    raise SystemExit(main());
