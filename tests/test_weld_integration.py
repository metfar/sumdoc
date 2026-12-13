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
"""Multicall routing tests, independent of the actual editor backend.""";
import sys;
from types import ModuleType;
import pytest;
from sumdoc.cli import entry_point, select_tool;
from sumdoc.registry import resolve_tool, all_invocation_names;


def test_registry():
    spec = resolve_tool("sumweld");
    assert spec.module == "sumdoc.tools.weld";
    assert "sumweld" in all_invocation_names();
    assert select_tool(None, "/usr/bin/sumweld", ["a", "b"])[0] == spec;
    assert resolve_tool("sumFormulae") is not None;


@pytest.mark.parametrize("invocation,prefix", [("sumweld", []), ("sumdoc", ["sumweld"]), ("sumdoc", ["--tool", "sumweld"])])
def test_dispatch(invocation, prefix, monkeypatch):
    captured = [];
    fake = ModuleType("sumdoc.sumweld.__main__");
    def run(args):
        captured.append(args);
        return 17;
    fake.main = run;
    monkeypatch.setitem(sys.modules, fake.__name__, fake);
    monkeypatch.setattr(sys, "argv", [invocation]);
    args = ["--compare", "--theme", "DOS", "a.txt", "b.txt"];
    assert entry_point(prefix + args) == 17;
    assert captured == [args];


@pytest.mark.parametrize("flag", [["-o", "out.txt"], ["-d", "out"], ["--force"]])
def test_reject_unsafe_output(flag, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["sumweld"]);
    assert entry_point(["a.txt", "b.txt"] + flag) == 2;
    assert "saves documents interactively" in capsys.readouterr().err;
