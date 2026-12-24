"""Dialogs for the 1.1 file management tools."""
import os, json, csv, copy, threading, queue
from pathlib import Path
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QTimer
from PySide6.QtWidgets import *
import settings
from undo12 import rename_recorded
from file_tools import (FILTER_DEFAULT, ToolError, validate_filters, compare_folders,
                        find_duplicates, rename_plan, execute_rename)

def btn(layout,caption,action):
    b=QPushButton(caption); b.clicked.connect(action); layout.addWidget(b); return b

class ResultModel(QAbstractTableModel):
    def __init__(self,headers,rows=()):
        super().__init__(); self.headers=headers; self.rows=list(rows)
    def rowCount(self,p=QModelIndex()):return 0 if p.isValid() else len(self.rows)
    def columnCount(self,p=QModelIndex()):return len(self.headers)
    def data(self,i,role=Qt.DisplayRole):
        if i.isValid() and role==Qt.DisplayRole:return str(self.rows[i.row()][i.column()])
    def headerData(self,i,o,role=Qt.DisplayRole):
        if o==Qt.Horizontal and role==Qt.DisplayRole:return self.headers[i]
    def replace(self,rows):
        self.beginResetModel(); self.rows=list(rows); self.endResetModel()

def results_table(layout,headers,rows=()):
    model=ResultModel(headers,rows); table=QTableView(); table.setModel(model)
    table.setSelectionBehavior(QAbstractItemView.SelectRows); table.setSelectionMode(QAbstractItemView.ExtendedSelection)
    table.setAlternatingRowColors(True); table.horizontalHeader().setStretchLastSection(True)
    for i in range(len(headers)):table.setColumnWidth(i,220 if i else 160)
    layout.addWidget(table,1); return model,table

class ToolsMixin:
    def advanced_dialog(self):
        t=self.t; d=QDialog(self); d.setWindowTitle(t('advanced_filter')); v=QVBoxLayout(d); form=QFormLayout(); v.addLayout(form)
        fields={}; current=copy.deepcopy(self.cfg['advanced'])
        for key in ('min_mb','max_mb','date_from','date_to'):
            e=QLineEdit(current[key]); e.setObjectName(key); e.setPlaceholderText('YYYY-MM-DD' if key.startswith('date') else '0.00'); form.addRow(t(key),e); fields[key]=e
        date_type=QComboBox(); date_type.addItems([t('modified'),t('created')]); date_type.setCurrentIndex(int(current['date_field']=='created')); form.addRow(t('date_field'),date_type)
        hint=QLabel(t('advanced_hint')); hint.setWordWrap(True); v.addWidget(hint)
        def clear():
            for e in fields.values():e.clear()
            date_type.setCurrentIndex(0)
        def save():
            data={k:e.text().strip() for k,e in fields.items()}; data['date_field']='created' if date_type.currentIndex() else 'modified'
            try:validate_filters(data)
            except ToolError as exc:self.message('error',t(exc.key),parent=d); return
            self.cfg['advanced']=data; self.capture(); self.save(); d.accept()
        b=QHBoxLayout(); v.addLayout(b); btn(b,t('clear_filter'),clear); btn(b,t('save'),save); btn(b,t('cancel'),d.reject)
        if d.exec():self.update_advanced_label()

    def update_advanced_label(self):
        active=any(self.cfg['advanced'][k] for k in ('min_mb','max_mb','date_from','date_to'))
        self.advanced_btn.setText(self.t('advanced_filter')+(' •' if active else ''))

    def _folder_field(self,form,caption,value):
        widget=QWidget(); bar=QHBoxLayout(widget); bar.setContentsMargins(0,0,0,0); e=QLineEdit(value); bar.addWidget(e,1)
        def choose():
            p=QFileDialog.getExistingDirectory(self,self.t('choose_folder'),e.text(),QFileDialog.ShowDirsOnly|QFileDialog.DontUseNativeDialog)
            if p:e.setText(p)
        btn(bar,self.t('browse'),choose); form.addRow(caption,widget); return e

    def _result_actions(self,layout,model,table,parent):
        b=QHBoxLayout(); layout.addLayout(b)
        def copy_result():
            rows=sorted({i.row() for i in table.selectionModel().selectedRows()})
            records=[model.rows[i] for i in rows] if rows else model.rows
            QApplication.clipboard().setText('\n'.join('\t'.join(map(str,r)) for r in records))
        def csv_result():
            p,_=QFileDialog.getSaveFileName(parent,self.t('export'),'results.csv','CSV (*.csv)',options=QFileDialog.DontUseNativeDialog)
            if not p:return
            if not p.lower().endswith('.csv'):p+='.csv'
            try:
                with open(p,'w',encoding='utf-8-sig',newline='') as f:
                    w=csv.writer(f); w.writerow(model.headers)
                    for row in model.rows:w.writerow([("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for v in row])
                self.message('export',self.t('export_saved'),parent=parent)
            except OSError as e:self.message('error',str(e),parent=parent)
        btn(b,self.t('copy'),copy_result); btn(b,self.t('export'),csv_result); b.addStretch(); btn(b,self.t('close'),parent.reject)

    def _async_result(self,dialog,layout,run_button,status,model,job,translate=lambda x:x):
        """Dialog-local cancellable worker. All Qt updates occur on GUI thread."""
        t=self.t; halt=threading.Event(); out=queue.Queue(); timer=QTimer(dialog); timer.setInterval(75)
        def worker():
            errors=[]
            try:out.put(('done',job(halt,lambda e:errors.append(e)),len(errors)))
            except Exception as exc:out.put(('error',str(exc),len(errors)))
        def poll():
            try:kind,data,errors=out.get_nowait()
            except queue.Empty:return
            timer.stop(); run_button.setEnabled(True); stop_btn.setEnabled(False)
            if kind=='error':status.setText(t('error')+': '+data)
            else:
                model.replace(translate(data)); status.setText(t('tool_results',count=len(model.rows),errors=errors)+((' · '+t('stopped')) if halt.is_set() else ''))
        def start():
            halt.clear(); model.replace([]); run_button.setEnabled(False); stop_btn.setEnabled(True); status.setText(t('scanning'))
            threading.Thread(target=worker,daemon=True).start(); timer.start()
        run_button._tool_start=start
        stop_btn=btn(layout,t('stop'),halt.set); stop_btn.setEnabled(False)
        timer.timeout.connect(poll); dialog.finished.connect(lambda _: (halt.set(),timer.stop()))

    def compare_dialog(self):
        t=self.t; d=QDialog(self); d.setWindowTitle(t('compare')); d.resize(980,600); v=QVBoxLayout(d); form=QFormLayout(); v.addLayout(form)
        a=self._folder_field(form,t('folder_a'),self.path.text()); b=self._folder_field(form,t('folder_b'),''); a.setObjectName('compare_a'); b.setObjectName('compare_b')
        mode=QComboBox(); mode.addItems([t('relative_paths'),t('names')]); form.addRow(t('match_by'),mode)
        hash_check=QCheckBox(t('compare_hash')); form.addRow(hash_check)
        hint=QLabel(t('compare_hint')); hint.setWordWrap(True); v.addWidget(hint)
        bar=QHBoxLayout(); v.addLayout(bar); go=QPushButton(t('compare')); bar.addWidget(go)
        status=QLabel(t('ready')); bar.addWidget(status,1)
        model,table=results_table(v,[t('name'),t('status'),t('folder_a'),t('folder_b')])
        params={}
        def validate():
            aa,bb=a.text().strip(),b.text().strip()
            if not os.path.isdir(aa) or not os.path.isdir(bb):
                self.message('error',t('invalid_folder'),parent=d); return False
            params.update(a=aa,b=bb,by_name=bool(mode.currentIndex()),hash_content=hash_check.isChecked());return True
        # Snapshot widgets on the GUI thread; no Qt calls from the worker.
        def job(stop,error):return compare_folders(**dict(params),stop=stop,error=error)
        self._async_result(d,bar,go,status,model,job,lambda rows:[(r[0],t(r[1]),r[2],r[3]) for r in rows])
        self._attach_tool_guard(go,validate)
        self._result_actions(v,model,table,d)
        d.exec()

    def _attach_tool_guard(self,button,guard):
        # _async_result stores its starter on the button, allowing validation before the worker starts.
        button.clicked.connect(lambda:button._tool_start() if guard() else None)

    def duplicate_dialog(self):
        t=self.t
        if not self.rows_in_order():self.message('error',t('no_results'));return
        d=QDialog(self); d.setWindowTitle(t('duplicates')); d.resize(900,580); v=QVBoxLayout(d)
        hint=QLabel(t('duplicates_hint')); hint.setWordWrap(True); v.addWidget(hint)
        bar=QHBoxLayout(); v.addLayout(bar); mode=QComboBox(); mode.addItems([t('same_content'),t('names'),t('size')]); bar.addWidget(mode); go=QPushButton(t('duplicates')); bar.addWidget(go)
        status=QLabel(t('ready'));bar.addWidget(status,1)
        model,table=results_table(v,[t('group'),t('name'),t('path'),t('size')])
        params={}
        def validate():
            params.update(rows=self.rows_in_order(),mode=('content','name','size')[mode.currentIndex()]);return True
        def job(stop,error):return find_duplicates(**dict(params),stop=stop,error=error)
        self._async_result(d,bar,go,status,model,job,lambda groups:[(i,r[0],r[1],r[3]) for i,g in enumerate(groups,1) for r in g])
        self._attach_tool_guard(go,validate); self._result_actions(v,model,table,d); d.exec()

    def rename_dialog(self):
        t=self.t
        if self.any_scan():self.message('error',t('finish_scan'));return
        indices=sorted(self.table.selectionModel().selectedRows(),key=lambda i:i.row())
        if not indices or self.cfg['mini']:self.message('error',t('select_rename'));return
        paths=[self.model.rows[self.proxy.mapToSource(i).row()][1] for i in indices]
        d=QDialog(self); d.setWindowTitle(t('rename')); d.resize(850,580); v=QVBoxLayout(d); form=QFormLayout(); v.addLayout(form)
        edits={}
        for key in ('find_text','replace_text','prefix','suffix'):
            e=QLineEdit(); e.setObjectName(key); form.addRow(t(key),e); edits[key]=e
        number=QCheckBox(t('numbering')); start=QSpinBox();start.setRange(0,999999999);start.setValue(1); form.addRow(number,start)
        ext=QCheckBox(t('rename_ext')); form.addRow(ext)
        hint=QLabel(t('rename_hint')); hint.setWordWrap(True); v.addWidget(hint)
        model,table=results_table(v,[t('old_path'),t('new_path')])
        bar=QHBoxLayout();v.addLayout(bar);plan=[]
        def invalidate(*_):
            plan.clear(); model.replace([]); apply.setEnabled(False)
        def preview():
            invalidate()
            try:
                plan.extend(rename_plan(paths,edits['find_text'].text(),edits['replace_text'].text(),edits['prefix'].text(),edits['suffix'].text(),number.isChecked(),start.value(),ext.isChecked()))
                model.replace([(a,b) for a,b,_ in plan]);apply.setEnabled(True)
            except (OSError,ToolError) as e:self._tool_error(e,d)
        def commit():
            if not plan or not self.message('rename',t('rename_confirm',count=len(plan)),True,d):return
            try:
                moved,warning=rename_recorded(plan,settings.PATH)
                self.apply_moves(moved)
                self.message('rename',t('rename_done',count=len(moved))+(('\n'+t('undo_warning',detail=warning)) if warning else ''),parent=d);d.accept()
            except (OSError,ToolError) as e:
                self._tool_error(e,d);invalidate()
                # A failed rollback may have left a partial rename. Avoid displaying stale paths.
                if isinstance(e,ToolError) and e.key=='rename_rollback':self.invalidate_results();d.reject()
        btn(bar,t('preview'),preview);apply=btn(bar,t('apply_rename'),commit);apply.setEnabled(False);btn(bar,t('cancel'),d.reject)
        for e in edits.values():e.textChanged.connect(invalidate)
        number.toggled.connect(invalidate);start.valueChanged.connect(invalidate);ext.toggled.connect(invalidate)
        d.exec()

    def _tool_error(self,e,parent=None):
        text=self.t(e.key,detail=e.detail) if isinstance(e,ToolError) else str(e)
        self.message('error',text,parent=parent)

    def history_dialog(self):
        t=self.t;d=QDialog(self);d.setWindowTitle(t('history'));d.resize(900,550);v=QVBoxLayout(d)
        entries=list(reversed(self.cfg['history']))
        def entries_rows():return [(x.get('time',''),x['folder'],x.get('count',0),t(x.get('status','done') if x.get('status') in ('done','stopped') else 'done')) for x in entries]
        model,table=results_table(v,[t('scan_time'),t('folder'),t('result_count'),t('status')],entries_rows())
        def load_entry():
            i=table.currentIndex()
            if not i.isValid():return
            entry=entries[i.row()]; self.path.setText(entry['folder']);self.load_preset_values(settings.clean_preset(entry['preset'])); self.capture();self.save();d.accept()
        def clear():
            if self.message('history',t('clear_history_confirm'),True,d):
                self.cfg['history']=[];self.save();entries.clear();model.replace([])
        bar=QHBoxLayout();v.addLayout(bar);btn(bar,t('load_history'),load_entry);btn(bar,t('clear_history'),clear);bar.addStretch();btn(bar,t('close'),d.reject)
        table.doubleClicked.connect(lambda _:load_entry());d.exec()

    def export_settings(self):
        self.capture();p,_=QFileDialog.getSaveFileName(self,self.t('backup_export'),'shadows-way-settings.json','JSON (*.json)',options=QFileDialog.DontUseNativeDialog)
        if not p:return
        if not p.lower().endswith('.json'):p+='.json'
        try:
            Path(p).write_text(json.dumps(settings.backup_data(self.cfg),ensure_ascii=False,indent=2),encoding='utf-8');self.message('export',self.t('export_saved'))
        except OSError as e:self.message('error',str(e))

    def import_settings(self):
        p,_=QFileDialog.getOpenFileName(self,self.t('backup_import'),'','JSON (*.json)',options=QFileDialog.DontUseNativeDialog)
        if not p:return
        try:
            if Path(p).stat().st_size>10*1024*1024:raise ValueError('Settings file too large')
            self.capture(); pending=settings.merge_backup(self.cfg,json.loads(Path(p).read_text(encoding='utf-8')))
        except (OSError,ValueError,TypeError) as e:self.message('error',str(e));return
        if not self.message('backup_import',self.t('import_confirm'),True):return
        try:settings.save(pending)
        except OSError as e:self.message('error',str(e));return
        self.cfg=pending;self.reload_presentation()
