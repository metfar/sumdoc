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
from pathlib import Path;
from .table import ParallelTable;
from hashlib import sha256;
from sumdiff.app import SumDiffApp, DocumentPane;
from sumdiff.core import ComparisonSession, DocumentState;
from sumtui import Application, Workspace, WorkspaceWindow, StatusBar, Menu, MenuItem, Separator, MenuDesktop, VBox, HBox, Button, Dialog, Label, FileDialog;
from sumtui.document import TextDocument;
from sumtui.theme import available_theme_names;
from sumui.theme_preferences import preferred_theme;


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest();


def merge_lines(source, target, hunk):
    lines = target.split('\n');
    lines[hunk.b_start:hunk.b_end] = source.split('\n')[hunk.a_start:hunk.a_end];
    return '\n'.join(lines);


class WeldPane(DocumentPane):
    def __init__(self, app, document, state, index, readonly=False, label=None):
        super().__init__(app, document, state, index);
        self.editor.readonly = readonly;
        self.label = label;
        self.disk_digest = digest(document.path) if document.path else None;
        self.saved_text = document.text;

    def save(self):
        if self.editor.readonly:
            raise ValueError('Read-only document');
        if digest(self.document.path) != self.disk_digest:
            raise ValueError('File changed on disk; compare before saving');
        target = super().save();
        self.disk_digest = digest(target);
        self.saved_text = self.editor.text;
        return target;


class WeldApp(SumDiffApp):
    """One SUM application, two presentation backends."""
    def __init__(self, paths, mode='parallel', theme=None, ignore_whitespace=False):
        self.paths = [Path(path).expanduser().resolve() for path in paths];
        if len(self.paths) < 2 or len(set(self.paths)) != len(self.paths):
            raise ValueError('Open at least two distinct files');
        self.app = Application(title='sumweld', theme=theme or preferred_theme('sumweld'), capture_control_keys=True, mouse=True);
        self.documents = [TextDocument.load(path) for path in self.paths];
        self.saved_paths = set();
        states = [DocumentState(doc.path, doc.text) for doc in self.documents];
        self.session = ComparisonSession(states, mode=mode, ignore_whitespace=ignore_whitespace);
        self.sync_scrolling = True;
        self.panes = [];
        self.status = StatusBar('Ready');
        self.workspace = Workspace(viewport_width=self.app.width, viewport_height=max(5, self.app.height - 2));
        self.reference = 0;
        self._serial = 0;
        self._last_source_scroll = None;
        self._last_size = None;
        for doc, state in zip(self.documents, states):
            self._append_pane(doc, state);
        self.workspace.on_activate = lambda _window: self.update_status();
        self.workspace.activate(self.panes[0].window);
        self.arrange_side_by_side();
        self.menu = self._build_menu();
        self.table = ParallelTable(self);
        self.table_mode = True;
        self.root = MenuDesktop(self.menu, VBox(self.table, self.status, sizes=[None, 1]));
        self.app.set_root(self.root);
        self._bind_keys();
        self.app.bind('ctrl+o', self.open_dialog);
        self.app.bind('f4', self.toggle_table);
        self.app.bind('alt+f3', self.close_active);
        self.app.add_idle(self._idle_sync);
        self.refresh_diff_marks();
        self.update_status('Table | arrows / mouse | Enter edits cell | F4 editors');

    def toggle_table(self):
        self.table_mode = not self.table_mode;
        self.table.refresh();
        self.root = MenuDesktop(self.menu,VBox(self.table if self.table_mode else self.workspace,self.status,sizes=[None,1]));
        self.app.set_root(self.root);
        if self.table_mode:
            col = self.active_index();
            line = self.active_pane().editor.cursor_line-1;
            row = next((i for i,r in enumerate(self.table.rows) if r[col]==line),self.table.row);
            self.table.select(row,col);
        self.app.focus.set(self.table if self.table_mode else self.active_pane().editor);
        self.app.invalidate();
        return self.update_status('Table: Enter/right-click edits cell; F4 editors' if self.table_mode else 'Editors: F4 table');

    def run(self, backend='tui'):
        self.app.focus.set(self.table if self.table_mode else self.active_pane().editor);
        return self.app.run(backend=backend);

    def switch_window(self):
        if getattr(self,'table_mode',False):
            return self.table.select(self.table.row,(self.table.column+1)%len(self.panes));
        return super().switch_window();

    def next_difference(self,direction=1):
        if not getattr(self,'table_mode',False):
            return super().next_difference(direction);
        if self.session.mode!='compare':
            return self.update_status('Select Compare mode first');
        rows = [i for i,row in enumerate(self.table.rows) if any(line is not None and line in pane.marker.marks for line,pane in zip(row,self.panes))];
        if not rows:
            return self.update_status('No differences');
        if direction>0:
            row = next((i for i in rows if i>self.table.row),rows[0]);
        else:
            row = next((i for i in reversed(rows) if i<self.table.row),rows[-1]);
        return self.table.select(row,self.table.column);

    def _append_pane(self, doc, state, readonly=False, label=None):
        pane = WeldPane(self, doc, state, len(self.panes), readonly, label);
        self._serial += 1;
        pane.window = WorkspaceWindow(pane.widget, title=self._window_title(pane), name='weld-{}'.format(self._serial), left=0, top=0, width=40, height=20, persistent=True, closable=False, content_style='viewer');
        self.panes.append(pane);
        self.workspace.add_window(pane.window, activate=False);
        return pane;

    def _window_title(self, pane):
        return ('[RO] ' if pane.editor.readonly else '') + (pane.label or pane.state.name) + (' *' if pane.editor.modified else '');

    def update_status(self, message=None):
        if not self.panes:
            return False;
        for pane in self.panes:
            pane.window.title = self._window_title(pane);
        if message is None:
            pane = self.active_pane();
            message = '{} | {} | Ln {}:{} | {} panes | sync {} | ref {}'.format(self.session.mode.upper(), pane.label or pane.state.name, pane.editor.cursor_line, pane.editor.cursor_column, len(self.panes), 'ON' if self.sync_scrolling else 'OFF', self.reference + 1);
        self.status.set(message);
        return True;

    def _reindex(self):
        self.documents = [pane.document for pane in self.panes];
        self.session.documents = [pane.state for pane in self.panes];
        for index, pane in enumerate(self.panes):
            pane.index = index;
        self.session._diff_cache.clear();
        self.reference = min(self.reference, len(self.panes)-1);
        self._last_source_scroll = None;
        self.refresh_diff_marks();
        self.arrange_side_by_side();
        self._refresh_menu();

    def add_file(self, path):
        path = Path(path).expanduser().resolve();
        if any(p.document.path == path and not p.label for p in self.panes):
            return self.update_status('File already open');
        try:
            doc = TextDocument.load(path);
            pane = self._append_pane(doc, DocumentState(path, doc.text));
        except (OSError, ValueError) as exc:
            return self.update_status('Open error: {}'.format(exc));
        self._reindex();
        self.workspace.activate(pane.window);
        if self.table_mode:
            self.table.select(self.table.row,pane.index);
            self.app.focus.set(self.table);
        return self.update_status();

    def open_dialog(self):
        def cancel(*_args):
            self.app.pop_modal();
            return True;
        def accept(path):
            cancel();
            return self.add_file(path);
        self.app.push_modal(FileDialog(path=self.active_pane().document.path.parent, title='Add document', on_accept=accept, on_cancel=cancel));
        return True;

    def close_active(self):
        if len(self.panes) <= 2:
            return self.update_status('Keep at least two panes');
        pane = self.active_pane();
        if pane.editor.modified:
            return self.update_status('Save or undo changes before closing this pane');
        index = self.active_index();
        self.panes.remove(pane);
        if index < self.reference:
            self.reference -= 1;
        elif index == self.reference:
            self.reference = 0;
        self.workspace.remove_window(pane.window);
        self._reindex();
        if self.table_mode:
            self.table.select(self.table.row,self.active_index());
            self.app.focus.set(self.table);
        return self.update_status();

    def compare_disk(self):
        source = self.active_pane();
        try:
            doc = TextDocument.load(source.document.path);
            pane = self._append_pane(doc, DocumentState(doc.path, doc.text), True, doc.path.name + ' [disk snapshot]');
        except (OSError, ValueError) as exc:
            return self.update_status('Disk comparison: {}'.format(exc));
        self._reindex();
        self.reference = pane.index;
        self.set_mode('compare');
        return self.update_status('Read-only snapshot of disk added');

    def set_reference(self):
        self.reference = self.active_index();
        self.refresh_diff_marks();
        return self.update_status();

    def refresh_diff_marks(self):
        for pane in self.panes:
            pane.marker.set_marks({});
        if self.session.mode == 'compare':
            marks = {};
            for index, pane in enumerate(self.panes):
                if index == self.reference:
                    continue;
                diff = self.session.diff(self.reference, index);
                for line, mark in diff.a_marks.items():
                    marks[line] = mark if line not in marks or marks[line] == mark else '~';
                pane.marker.set_marks(diff.b_marks);
            self.panes[self.reference].marker.set_marks(marks);
        self._last_source_scroll = None;
        if hasattr(self, "table"):
            self.table.refresh();
        return True;

    def _peer_index(self):
        active = self.active_index();
        return self.reference if active != self.reference else (active + 1) % len(self.panes);

    def _idle_sync(self):
        size = (self.app.width, self.app.height);
        if size != self._last_size:
            self._last_size = size;
            self.workspace._last_width, self.workspace._last_height = size[0], max(5, size[1]-2);
            self.arrange_side_by_side();
        if self.table_mode or not self.sync_scrolling or self.app.modal_depth:
            return False;
        index = self.active_index();
        editor = self.panes[index].editor;
        key = (index, editor.y_offset);
        if key == self._last_source_scroll:
            return False;
        self._last_source_scroll = key;
        changed = False;
        for other, pane in enumerate(self.panes):
            if index == other:
                continue;
            offset = editor.y_offset;
            if self.session.mode == 'compare':
                offset = self.session.map_line(index, other, offset + 1) - 1;
            old = pane.editor.y_offset;
            pane.editor.y_offset = offset;
            pane.editor._clamp_viewport();
            changed |= old != pane.editor.y_offset;
        return changed;

    def arrange_side_by_side(self, clear_saved=True):
        count = len(self.panes);
        width = self.workspace._last_width;
        height = self.workspace._last_height;
        if width < count * 16:
            # Keep all documents accessible by F6; do not overlap tiny panes.
            for pane in self.panes:
                pane.window.maximized = False;
                pane.window.set_position(left=0, top=0);
                pane.window.set_size(width=width, height=height);
            return self.update_status('Narrow screen: F6 switches full-size panes');
        for i, pane in enumerate(self.panes):
            left = i * width // count;
            right = (i+1) * width // count;
            pane.window.maximized = False;
            pane.window.set_position(left=left, top=0);
            pane.window.set_size(width=right-left, height=height);
        return self.update_status();

    def _apply_hunk(self, source_index, target_index, hunk_index=None):
        if self.session.mode != 'compare' or source_index == target_index:
            return self.update_status('Select two different panes in Compare mode');
        source, target = self.panes[source_index], self.panes[target_index];
        if target.editor.readonly:
            return self.update_status('Target is read-only');
        diff = self.session.diff(source_index, target_index);
        if hunk_index is None:
            hunk_index = diff.hunk_for_line(source.editor.cursor_line, side='a');
        if hunk_index is None:
            return self.update_status('Cursor is not on a difference');
        new = merge_lines(source.editor.text, target.editor.text, diff.hunks[hunk_index]);
        old = target.editor.text;
        # Trim common prefix/suffix so undo affects only the changed region.
        start = 0;
        while start < min(len(old), len(new)) and old[start] == new[start]:
            start += 1;
        end = 0;
        while end < min(len(old), len(new))-start and old[len(old)-end-1] == new[len(new)-end-1]:
            end += 1;
        target.editor.replace_offsets(start, len(old)-end, new[start:len(new)-end], kind='weld');
        return self.update_status('Applied difference {} -> {}'.format(source.state.name, target.state.name));

    def apply_active_to_other(self):
        return self._apply_hunk(self.active_index(), self._peer_index());

    def apply_other_to_active(self):
        target, source = self.active_index(), self._peer_index();
        diff = self.session.diff(source, target);
        hunk = diff.hunk_for_line(self.panes[target].editor.cursor_line, side='b');
        if hunk is None:
            return self.update_status('Cursor is not on a difference');
        return self._apply_hunk(source, target, hunk);

    def toggle_guide(self):
        self.table.guide = not self.table.guide;
        self.app.invalidate();
        return True;

    def _transfer_menu(self):
        # Menu labels are static; the active pane is resolved at invocation.
        return Menu('Transfer to', [MenuItem('{}: {}'.format(i+1, p.label or p.state.name), lambda j=i: self._apply_hunk(self.active_index(), j)) for i,p in enumerate(self.panes)]);

    def _build_menu(self):
        menu = super()._build_menu();
        menu.menus[0].items.insert(0, MenuItem('Add document...', self.open_dialog, 'Ctrl+O'));
        menu.menus[0].items.insert(1, MenuItem('Close pane', self.close_active, 'Alt+F3'));
        menu.menus[3].items.extend([Separator(), MenuItem('Set active as reference', self.set_reference), MenuItem('Compare with disk snapshot', self.compare_disk), MenuItem('Transfer difference to...', submenu=self._transfer_menu())]);
        menu.menus[4].items.insert(0, MenuItem('Table / Editors', self.toggle_table, 'F4'));
        menu.menus[4].items.insert(1, MenuItem('Row guide', self.toggle_guide, checked=lambda: getattr(getattr(self,'table',None),'guide',True)));
        menu.menus[1].items.insert(0, MenuItem('Edit cell...', lambda: self.table.edit() if self.table_mode else self.update_status('Use the editor directly'), 'Enter')); 
        menu.menus[4].items.append(MenuItem('Theme', submenu=Menu('Theme', [MenuItem(name, lambda n=name: self.app.set_theme(n), radio=lambda n=name: self.app.theme.name == n) for name in available_theme_names()])));
        return menu;

    def about(self):
        def close(*_args):
            self.app.pop_modal();
            return True;
        self.app.push_modal(Dialog(VBox(Label('sumweld 0.1.0a1 | SUM multi-document editor'), Button('Close', on_press=close)), title='About sumweld', width=62, height=7, on_cancel=close));
        return True;
