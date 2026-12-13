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
import sys;
from sumui.cli import SumArgumentParser;
from sumui import add_backend_arguments, backend_from_args;
from . import __version__;


def main(argv=None):
    parser = SumArgumentParser(prog='sumweld', description='SUM parallel document editor', auto_version=False);
    group = parser.add_mutually_exclusive_group();
    group.add_argument('--parallel', action='store_true');
    group.add_argument('--compare', '--diff', action='store_true');
    parser.add_argument('--ignore-whitespace', action='store_true');
    parser.add_argument('--theme');
    parser.add_argument('--debug', action='store_true');
    parser.add_argument('--version', action='version', version=__version__);
    add_backend_arguments(parser);
    parser.add_argument('files', nargs='+');
    args = parser.parse_args(argv);
    try:
        from .app import WeldApp;
        app = WeldApp(args.files, mode='compare' if args.compare else 'parallel', theme=args.theme, ignore_whitespace=args.ignore_whitespace);
        return app.run(backend=backend_from_args(args));
    except KeyboardInterrupt:
        return 130;
    except Exception as exc:
        if args.debug:
            raise;
        print('sumweld: {}'.format(exc), file=sys.stderr);
        return 1;


if __name__ == '__main__':
    raise SystemExit(main());
