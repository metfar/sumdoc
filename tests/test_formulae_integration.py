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

"""Integration tests for the SumDoc multicall formula adapter.""";

import io;
import sys;
import tomllib;
from pathlib import Path;
import pytest;
from sumdoc.cli import entry_point, select_tool;
from sumdoc.registry import resolve_tool, all_invocation_names;
from sumdoc.sumFormulae import render, convert;


def test_registry_and_launchers():
    for name in ("sumFormulae", "sumformulae"):
        assert resolve_tool(name).name == "sumformulae";
        assert select_tool(None, "/usr/local/bin/" + name, ["x"])[0] == resolve_tool(name);
        assert name in all_invocation_names();
    metadata = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text());
    for name in ("sumFormulae", "sumformulae"):
        assert metadata["project"]["scripts"][name] == "sumdoc.cli:entry_point";


@pytest.mark.parametrize("invoked, prefix", [("sumdoc", ["sumFormulae"]), ("sumFormulae", []), ("sumformulae", []), ("sumdoc", ["--tool", "sumFormulae"])])
def test_multicall(invoked, prefix, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [invoked]);
    assert entry_point(prefix + ["(sin x)/x"]) == 0;
    assert capsys.readouterr().out == "sin x\n─────\n  x\n";


def test_pipeline_and_conversion(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["sumdoc"]);
    monkeypatch.setattr(sys, "stdin", io.StringIO("{sin x} over x\n"));
    assert entry_point(["sumFormulae", "--input", "starmath", "--convert", "latex", "-"]) == 0;
    assert capsys.readouterr().out == "\\frac{\\sin x}{x}\n";


def test_output_file_and_force(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["sumFormulae"]);
    path = tmp_path / "formula.mml";
    args = ["--convert", "mathml", "e^(iπ)", "-o", str(path), "-q"];
    assert entry_point(args) == 0;
    assert path.read_text() == convert("e^(iπ)", "mathml") + "\n";
    assert capsys.readouterr().out == "";
    assert entry_point(args) == 2;
    assert entry_point(args + ["--force"]) == 0;


def test_output_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["sumdoc"]);
    assert entry_point(["sumFormulae", "x^2", "-d", str(tmp_path), "--name", "square"]) == 0;
    assert (tmp_path / "square.txt").read_text() == "x²\n";


def test_braille_optional():
    pytest.importorskip("matplotlib");
    pytest.importorskip("PIL");
    output = render(r"\frac{a}{b}", "braille", columns=30);
    assert any(0x2801 <= ord(c) <= 0x28ff for c in output);
    assert all(len(line) <= 30 for line in output.splitlines());
