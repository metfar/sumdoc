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
import io;
import tempfile;
import unittest;
from pathlib import Path;
from importlib.util import find_spec;

# The editor is an optional feature of SumDoc.
for dependency in ("sumdiff", "sumtui", "sumui", "rich"):
    if find_spec(dependency) is None:
        raise unittest.SkipTest("sumweld optional dependency missing: " + dependency);

from rich.console import Console;
from sumtui.events import KeyEvent, MouseEvent;
from sumdoc.sumweld.app import WeldApp;

class WeldTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory();
        self.addCleanup(self.tmp.cleanup);
        self.root = Path(self.tmp.name);
        self.paths = [];
        for i,text in enumerate(['one\ntwo\nthree\n','one\nextra\ntwo\nthree\n','one\nthree\n']):
            p = self.root / ('doc{}.txt'.format(i));
            p.write_text(text,encoding='utf-8');
            self.paths.append(p);
        self.weld = WeldApp(self.paths,mode='compare',theme='ZX');
        self.table = self.weld.table;
        self.weld.app.focus.set(self.table);

    def render(self,width=90,height=12):
        stream = io.StringIO();
        Console(file=stream,width=width,height=height).print(self.table,height=height);
        return stream.getvalue();

    def test_alignment(self):
        self.assertEqual(self.table.rows,[(0,0,0),(None,1,None),(1,2,None),(2,3,1),(3,4,2)]);
        for i,pane in enumerate(self.weld.panes):
            self.assertEqual([r[i] for r in self.table.rows if r[i] is not None],list(range(len(pane.editor.lines))));
        self.assertIn('+   2 extra',self.render());

    def test_parallel_wrap_and_mouse(self):
        self.weld.set_mode('parallel');
        self.weld.panes[0].editor.replace_offsets(0,3,'long words ' * 8);
        self.render(width=60,height=15);
        self.assertGreater(self.table.hit_rows.count(0),1);
        y = self.table.hit_rows.index(1);
        x = self.table.hit_cols[1][0]+1;
        self.assertTrue(self.table.handle_event(MouseEvent(x,y,'left','press')));
        self.assertEqual((self.table.row,self.table.column),(1,1));
        self.assertTrue(self.table.handle_event(MouseEvent(x,y,'right','press')));
        self.assertEqual(self.weld.app.modal_depth,1);
        self.weld.app.dispatch(KeyEvent('escape'));
        self.assertEqual(self.weld.app.modal_depth,0);

    def test_cell_edit_undo_and_save(self):
        self.table.select(1,1);
        self.table.edit();
        self.weld.app.focus.current.set('edited');
        self.weld.app.dispatch(KeyEvent('enter'));
        self.assertIn('edited',self.weld.panes[1].editor.text);
        self.assertIn('extra',self.paths[1].read_text());
        self.assertTrue(self.weld.panes[1].editor.undo());
        self.assertIn('extra',self.weld.panes[1].editor.text);
        self.assertTrue(self.weld.panes[1].editor.redo());
        self.assertTrue(self.weld.save_current());
        self.assertIn('edited',self.paths[1].read_text());

    def test_disk_snapshot_and_external_change(self):
        self.weld.panes[0].editor.replace_offsets(0,3,'unsaved');
        self.assertTrue(self.weld.compare_disk());
        self.assertTrue(self.weld.panes[-1].editor.readonly);
        self.assertEqual(self.weld.panes[-1].editor.text,self.paths[0].read_text());
        self.paths[0].write_text('external');
        self.assertFalse(self.weld.save_current());
        self.assertEqual(self.paths[0].read_text(),'external');

    def test_more_columns_and_narrow_screen(self):
        for i in range(3,6):
            p = self.root / ('doc{}.txt'.format(i));
            p.write_text('one');
            self.weld.add_file(p);
        self.assertEqual(len(self.weld.panes),6);
        self.table.select(0,5);
        self.render(width=40,height=8);
        self.assertIn(5,[c for _,_,c in self.table.hit_cols]);
        self.assertTrue(self.weld.close_active());
        self.assertEqual(len(self.weld.panes),5);

    def test_switch_views_and_theme(self):
        self.table.select(2,1);
        self.assertTrue(self.weld.toggle_table());
        self.assertFalse(self.weld.table_mode);
        self.assertTrue(self.weld.toggle_table());
        self.assertEqual(self.weld.app.focus.current,self.table);
        self.weld.app.set_theme('DOS');
        self.assertEqual(self.table.theme.name,'DOS');

    def test_merge(self):
        self.table.select(1,1);
        self.assertTrue(self.weld._apply_hunk(1,0));
        self.assertIn('extra',self.weld.panes[0].editor.text);
        self.assertNotIn('extra',self.paths[0].read_text());

if __name__=='__main__':
    unittest.main();
