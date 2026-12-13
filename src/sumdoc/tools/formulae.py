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

"""Multicall adapter for the reusable sumFormulae engine.""";

from sumui.cli import SumArgumentParser;
from sumdoc.common import GlobalOptions, Reporter, resolve_single_output, write_text_output;
from sumdoc.sumFormulae import create_parser, format_arguments;


def main(arguments: list[str] | None, options: GlobalOptions) -> int:
    parser = create_parser(SumArgumentParser(prog="sumFormulae", description="Render or convert mathematical formulae.", auto_version=False));
    parser.add_argument("--name", help="Base filename for --output-dir (default: formula).");
    args = parser.parse_args(arguments);
    text = format_arguments(args, parser);
    extension = {"latex": ".tex", "starmath": ".txt", "mathml": ".mml"}.get(args.convert, ".txt");
    output = resolve_single_output(None, options, extension, args.name or "formula");
    write_text_output(text + "\n", output, options);
    if output is not None:
        Reporter(options).success(f"Formula written to: {output}");
    return 0;
