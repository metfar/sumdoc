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
"""SumDoc multicall adapter for the interactive parallel document editor.""";

from sumdoc.common import GlobalOptions;


def main(arguments: list[str] | None, options: GlobalOptions) -> int:
    # Documents are saved explicitly by the editor, not by the converter.
    if options.output is not None or options.output_dir is not None or options.force:
        raise ValueError("sumweld saves documents interactively; --output, --output-dir and --force are not supported.");
    from sumdoc.sumweld.__main__ import main as weld_main;
    return weld_main(arguments);
