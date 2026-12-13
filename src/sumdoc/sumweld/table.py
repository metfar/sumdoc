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
from rich.text import Text;
from sumtui.widgets.base import Widget;
from sumtui.events import Key, MouseEvent;
from sumtui import Dialog, VBox, HBox, Button, Label;
from sumtui.widgets.forms import TextInput;


def aligned_rows(session, reference):
    """Return tuples of zero-based physical line indexes, None for virtual gaps."""
    docs = session.documents;
    n = len(docs);
    length = len(docs[reference].lines);
    if session.mode == 'parallel':
        return [tuple(i if i < len(doc.lines) else None for doc in docs) for i in range(max(len(doc.lines) for doc in docs))];
    anchors = [[None]*n for _ in range(length)];
    gaps = [[[] for _ in docs] for _ in range(length+1)];
    for i in range(length):
        anchors[i][reference] = i;
    for c in range(n):
        if c == reference:
            continue;
        for tag, a, b, x, y in session.diff(reference,c).opcodes:
            paired = min(b-a,y-x);
            for k in range(paired):
                anchors[a+k][c] = x+k;
            if y-x > paired:
                gaps[a+paired][c].extend(range(x+paired,y));
    result = [];
    for i in range(length+1):
        for k in range(max(map(len,gaps[i]))):
            result.append(tuple(g[k] if k<len(g) else None for g in gaps[i]));
        if i<length:
            result.append(tuple(anchors[i]));
    return result;


class ParallelTable(Widget):
    focusable = True;
    def __init__(self, owner):
        super().__init__();
        self.owner = owner;
        self.row = self.column = self.offset = self.first_column = 0;
        self.page = 1;
        self.guide = True;
        self.rows = [];
        self.hit_rows = [];
        self.hit_cols = [];
        self.refresh();

    def refresh(self):
        self.rows = aligned_rows(self.owner.session,self.owner.reference);
        self.row = min(self.row,max(0,len(self.rows)-1));
        self.column = min(self.column,len(self.owner.panes)-1);
        self.offset = min(self.offset,self.row);

    def select(self,row,col):
        self.row = max(0,min(len(self.rows)-1,row));
        self.column = max(0,min(len(self.owner.panes)-1,col));
        if self.row < self.offset:
            self.offset = self.row;
        if self.row >= self.offset+self.page:
            self.offset = max(0,self.row-self.page+1);
        self.owner.workspace.activate(self.owner.panes[self.column].window);
        line = self.rows[self.row][self.column];
        if line is not None:
            self.owner.panes[self.column].editor.goto_line(line+1);
        self.owner.update_status('Table | row {} / {} | column {} | Enter edit | F4 editors'.format(self.row+1,len(self.rows),self.column+1));
        return True;

    def edit(self):
        pane = self.owner.panes[self.column];
        line = self.rows[self.row][self.column];
        if pane.editor.readonly or line is None:
            return self.owner.update_status('Read-only or virtual gap; use editor view to insert lines');
        editor = pane.editor;
        field = TextInput(editor.lines[line]);
        def cancel(*_args):
            self.owner.app.pop_modal();
            self.owner.app.focus.set(self);
            return True;
        def accept(*_args):
            start = sum(len(s)+1 for s in editor.lines[:line]);
            editor.replace_offsets(start,start+len(editor.lines[line]),field.value,kind='weld-cell');
            return cancel();
        field.on_submit = accept;
        body = VBox(Label('{} : {}'.format(pane.state.name,line+1)),field,HBox(Button('Apply',on_press=accept),Button('Cancel',on_press=cancel)),sizes=[1,1,1]);
        self.owner.app.push_modal(Dialog(body,title='Edit cell',width=max(20,min(100,self.owner.app.width-4)),height=8,on_cancel=cancel));
        self.owner.app.focus.set(field);
        return True;

    def handle_event(self,event):
        if isinstance(event,MouseEvent):
            if event.action in ('scroll_up','scroll_down'):
                return self.select(self.row+(-3 if event.action=='scroll_up' else 3),self.column);
            if event.action=='press' and event.button in ('left','right'):
                if self._focus_manager:
                    self._focus_manager.set(self);
                col = next((c for left,right,c in self.hit_cols if left<=event.x<right),self.column);
                row = self.hit_rows[event.y] if 0<=event.y<len(self.hit_rows) else None;
                if row is not None:
                    self.select(row,col);
                    if event.button=='right':
                        return self.edit();
                else:
                    self.select(self.row,col);
                return True;
            return False;
        key = getattr(event,'key','');
        if getattr(event,'ctrl',False) or getattr(event,'alt',False):
            return False;
        moves = {Key.UP:(-1,0),Key.DOWN:(1,0),Key.LEFT:(0,-1),Key.RIGHT:(0,1),Key.PAGE_UP:(-self.page,0),Key.PAGE_DOWN:(self.page,0)};
        if key in moves:
            dr,dc = moves[key];
            return self.select(self.row+dr,self.column+dc);
        if key==Key.HOME:
            return self.select(0,self.column);
        if key==Key.END:
            return self.select(len(self.rows)-1,self.column);
        if key==Key.ENTER:
            return self.edit();
        if key=='g' or getattr(event,'text','').lower()=='g':
            return self.owner.toggle_guide();
        return False;

    def __rich_console__(self,console,options):
        width = max(1,options.max_width);
        height = max(1,int(options.height or options.max_height or console.height));
        count = min(len(self.owner.panes),max(1,width//16));
        self.first_column = max(0,min(self.first_column,len(self.owner.panes)-count));
        if self.column<self.first_column:
            self.first_column = self.column;
        if self.column>=self.first_column+count:
            self.first_column = self.column-count+1;
        cols = list(range(self.first_column,self.first_column+count));
        widths = [(width-(count-1))*(i+1)//count-(width-(count-1))*i//count for i in range(count)];
        self.hit_cols = [];
        x = 0;
        for c,w in zip(cols,widths):
            self.hit_cols.append((x,x+w,c));
            x += w+1;
        out = Text(no_wrap=True,overflow='crop');
        def emit(cells):
            for j,(cell,w) in enumerate(zip(cells,widths)):
                cell.truncate(w,pad=True);
                out.append_text(cell);
                if j+1<count:
                    out.append('│',self.theme.style('border'));
            out.append('\n');
        emit([Text(self.owner._window_title(self.owner.panes[c]),style=self.theme.style('table_header')) for c in cols]);
        self.hit_rows = [None];
        def physical(r):
            result = [];
            for c,w in zip(cols,widths):
                idx = self.rows[r][c];
                pane = self.owner.panes[c];
                mark = pane.marker.marks.get(idx,' ');
                prefix = ('{}{:>4} '.format(mark,idx+1) if idx is not None else '      ');
                content = pane.editor.lines[idx].expandtabs(pane.editor.tab_size) if idx is not None else '';
                style = self.theme.style('selection' if r==self.row and c==self.column else ('selection_unfocused' if r==self.row and self.guide else 'panel'));
                text = Text(content,style=style);
                parts = list(text.wrap(console,max(1,w-6),overflow='fold',no_wrap=False)) or [Text('',style=style)];
                cells = [];
                for k,part in enumerate(parts):
                    line = Text(prefix if k==0 else '      ',style=style);
                    if mark!=' ' and k==0:
                        line.stylize('bold '+self.theme.color({'-':'error','+':'button','~':'title'}.get(mark,'text')),0,1);
                    line.append_text(part);
                    line.append(' '*max(0,w-line.cell_len),style=style);
                    cells.append(line);
                result.append(cells);
            return result;
        def row_height(r):
            return max(map(len,physical(r)));
        budget = max(1,height-1);
        # Keep the selected logical row visible, accounting for wrapped lines.
        self.offset = min(self.offset,self.row);
        used = row_height(self.row);
        start = self.row;
        while start>self.offset and used+row_height(start-1)<=budget:
            start -= 1;
            used += row_height(start);
        self.offset = start;
        visible = 0;
        for r in range(self.offset,len(self.rows)):
            cells = physical(r);
            for k in range(max(map(len,cells))):
                if len(self.hit_rows)>=height:
                    break;
                emit([parts[k] if k<len(parts) else Text('',style=self.theme.style('panel')) for parts in cells]);
                self.hit_rows.append(r);
            visible += 1;
            if len(self.hit_rows)>=height:
                break;
        self.page = max(1,visible);
        while len(self.hit_rows)<height:
            emit([Text('',style=self.theme.style('panel')) for _ in cols]);
            self.hit_rows.append(None);
        yield out[:-1];
