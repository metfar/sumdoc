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

"""Regression tests for sumFormulae v0.5.""";
import unittest;
from sumdoc.sumFormulae import render, convert, parse_formula, FORMATS;


class FormulaTests(unittest.TestCase):
    def test_fraction_aliases(self):
        forms = (r'\frac{\sin x}{x}', r'{\sin x}/{x}', '(sin x)/x');
        for mode, expected in (('unicode', 'sin x\n─────\n  x'), ('ascii', 'sin x\n-----\n  x')):
            for form in forms:
                with self.subTest(form=form, mode=mode):
                    self.assertEqual(render(form, mode), expected);

    def test_function_scope(self):
        for mode in ('unicode', 'ascii'):
            self.assertEqual(render('sin x/x', mode), render('sin(x/x)', mode));
            self.assertEqual(render(r'\sin x/x', mode), render('sin(x/x)', mode));
            self.assertNotEqual(render('sin x/x', mode), render('(sin x)/x', mode));
            self.assertNotEqual(render('sin(x)/x', mode), render('sin(x/x)', mode));

    def test_precedence(self):
        for mode in ('unicode', 'ascii'):
            self.assertEqual(render('a+b/c', mode), render(r'a+\frac{b}{c}', mode));
            self.assertEqual(render('(a+b)/c', mode), render(r'\frac{a+b}{c}', mode));
            self.assertEqual(render('a/b/c', mode), render(r'\frac{\frac{a}{b}}{c}', mode));
            self.assertEqual(render('a/(b/c)', mode), render(r'\frac{a}{\frac{b}{c}}', mode));
            self.assertNotEqual(render('a/b/c', mode), render('a/(b/c)', mode));
            self.assertEqual(render('a/bc', mode), render(r'\frac{a}{bc}', mode));

    def test_invalid_division(self):
        for form in ('a//b', 'a/', '/b'):
            with self.subTest(form=form), self.assertRaises(ValueError):
                render(form);

    def test_source_order(self):
        self.assertEqual(render('E=mc^2'), 'E = mc²');


class ConversionTests(unittest.TestCase):
    samples = (
        r'\frac{\sin x}{x}', r'E=mc^2',
        r'T=2\pi\sqrt{\frac{L}{g}}',
        r'\gamma=\frac{1}{\sqrt{1-\frac{v^2}{c^2}}}',
        r'\vec{F}_{12}=-\vec{F}_{21}',
        r'\frac{\frac{a}{b}}{c}', r'\frac{a}{\frac{b}{c}}',
        r'\sqrt[3]{x}', r'\alpha+\Gamma',
        r'x_i^2', r'\frac{a+b}{c+d}', r'\sin(x)',
        r'\frac{a}{b}^2', r'\sqrt{x}^2', r'a\times b\leq c',
        r'\frac{\partial x}{\partial t}', r'x^{24}',
    );

    def test_all_pairs_and_roundtrip(self):
        for formula in self.samples:
            reference = parse_formula(formula, 'latex');
            for source in FORMATS:
                encoded = convert(formula, source, 'latex');
                for target in FORMATS:
                    with self.subTest(formula=formula, source=source, target=target):
                        result = convert(encoded, target, source);
                        self.assertEqual(parse_formula(result, target), reference);
                        self.assertEqual(parse_formula(convert(result, source, target), source), reference);

    def test_starmath_fraction(self):
        self.assertEqual(convert('{sin x} over x', 'latex', 'starmath'), r'\frac{\sin x}{x}');
        self.assertEqual(render('{sin x} over x'), render(r'\frac{\sin x}{x}'));
        self.assertEqual(render('{sin x} over x', 'ascii'), render(r'\frac{\sin x}{x}', 'ascii'));

    def test_mathml_render(self):
        for formula in self.samples:
            with self.subTest(formula=formula):
                xml = convert(formula, 'mathml', 'latex');
                self.assertEqual(render(xml), render(convert(formula, 'latex', 'latex')));

    def test_explicit_errors(self):
        for formula, fmt in ((r'\begin{matrix}', 'latex'), ('matrix {a # b}', 'starmath'), ('sum from i to n', 'starmath'), ('a over', 'starmath'), ('a times b over c', 'starmath'), ('<math><mtext>hi</mtext></math>', 'mathml'), ('<!DOCTYPE math><math><mi>x</mi></math>', 'mathml')):
            with self.subTest(formula=formula), self.assertRaises(ValueError):
                convert(formula, 'latex', fmt);

    def test_latex_single_token_script(self):
        self.assertEqual(convert('x^24', 'latex', 'latex'), 'x^{2} 4');
        self.assertEqual(convert('x^{24}', 'latex', 'latex'), 'x^{24}');
        self.assertEqual(convert('x sup 24', 'latex', 'starmath'), 'x^{24}');


class NaturalScriptTests(unittest.TestCase):
    def test_euler_aliases(self):
        forms = ('e^(iπ)', 'e^(i PI)', 'e^(i Pi)', 'e^(i pi)', r'e^{i\pi}');
        for mode in ('unicode', 'ascii'):
            expected = render(forms[-1], mode);
            for formula in forms:
                with self.subTest(mode=mode, formula=formula):
                    self.assertEqual(render(formula, mode), expected);
        self.assertEqual(render(forms[0]), ' iπ\ne');
        self.assertEqual(render(forms[0]+'+1=0'), ' iπ\ne   + 1 = 0');

    def test_nested_scripts(self):
        for formula, latex in (('x_(a+b)', 'x_{a+b}'), ('x^(a/b)', 'x^{a/b}'), ('e^((a+b)c)', 'e^{(a+b)c}'), ('x^(24)', 'x^{24}'), ('x^24', 'x^{24}')):
            for mode in ('unicode', 'ascii'):
                with self.subTest(mode=mode, formula=formula):
                    self.assertEqual(render(formula, mode, 'natural'), render(latex, mode, 'latex'));

    def test_natural_roundtrip(self):
        reference = parse_formula(r'e^{i\pi}', 'latex');
        for formula in ('e^(iπ)', 'e^(i PI)', 'e^(i Pi)', 'e^(i pi)'):
            for target in FORMATS:
                with self.subTest(formula=formula, target=target):
                    self.assertEqual(parse_formula(convert(formula, target), target), reference);

    def test_natural_errors(self):
        for formula in ('e^(iπ', 'e^()', 'e^)', 'e^'):
            with self.subTest(formula=formula), self.assertRaises(ValueError):
                render(formula, input_format='natural');

    def test_pi_alias_not_in_latex(self):
        self.assertEqual(render('Pi', input_format='latex'), 'Pi');
        self.assertEqual(render('Pi', input_format='natural'), 'π');
        self.assertEqual(render('pilot', input_format='natural'), 'pilot');
        self.assertEqual(render(r'\Pi', input_format='latex'), 'Π');


if __name__ == '__main__':
    unittest.main();
