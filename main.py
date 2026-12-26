"""Shadows way desktop interface. Windows features isolated in hotkeys.py and apply_autostart."""
import sys, os, threading, queue, copy, ctypes, argparse, time
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import (Qt, QTimer, QAbstractTableModel, QModelIndex, QStandardPaths,
    QSortFilterProxyModel, QUrl, QAbstractNativeEventFilter, QTranslator, QLibraryInfo)
from PySide6.QtGui import QIcon, QDesktopServices, QPalette, QColor, QShortcut, QKeySequence
from PySide6.QtWidgets import *
from scanner import scan
from file_tools import COPY_KEYS, validate_filters, matches, copy_values, ToolError
from tools_ui import ToolsMixin
from features12 import VERSION,OFFICIAL_REPOSITORY,COLUMN_KEYS,DEFAULT_COLUMNS,TAB_KEYS,clean_columns,extra_value,search_row,normalize_repo,check_release
from undo12 import load_undo,execute_undo
from updater import download_release
from tools_ui import results_table
from windows_integration import set_context_menu
from size_display import SIZE_UNITS, display_size
from exporter import export
from i18n import Translator, LANGUAGES, BASE, CAT_KEYS
import settings
from hotkeys import Registry, HotkeyError, WM_HOTKEY

class Model(QAbstractTableModel):
    def __init__(self, tr, size_unit='bytes'):
        super().__init__(); self.rows=[]; self.tr=tr; self.size_unit=size_unit; self.root=''
    def rowCount(self,p=QModelIndex()): return 0 if p.isValid() else len(self.rows)
    def columnCount(self,p=QModelIndex()): return len(COLUMN_KEYS)
    def data(self,i,role=Qt.DisplayRole):
        if i.isValid() and role in (Qt.DisplayRole,Qt.UserRole,Qt.ToolTipRole):
            row=self.rows[i.row()]; value=row[i.column()] if i.column()<5 else extra_value(row,i.column(),self.root)
            if role==Qt.ToolTipRole:
                return str(value) if i.column() in (0,1,6) else None
            if i.column()==3 and role==Qt.DisplayRole:
                return display_size(value,self.size_unit,self.tr.language)
            return value
    def headerData(self,i,o,role=Qt.DisplayRole):
        if role==Qt.DisplayRole and o==Qt.Horizontal and 0<=i<len(COLUMN_KEYS):
            return self.tr.size_header(self.size_unit) if i==3 else self.tr(COLUMN_KEYS[i])
    def set_presentation(self,tr,size_unit):
        self.tr=tr; self.size_unit=size_unit
        self.headerDataChanged.emit(Qt.Horizontal,0,len(COLUMN_KEYS)-1)
        if self.rows:
            self.dataChanged.emit(self.index(0,3),self.index(len(self.rows)-1,3),[Qt.DisplayRole])
    def add(self,rows):
        if rows:
            self.beginInsertRows(QModelIndex(),len(self.rows),len(self.rows)+len(rows)-1)
            self.rows.extend(rows); self.endInsertRows()
    def replace(self,rows):
        self.beginResetModel(); self.rows=list(rows); self.endResetModel()
    def clear(self):self.replace([])

class ResultProxy(QSortFilterProxyModel):
    def __init__(self,model):
        super().__init__(); self.query=''; self.setSourceModel(model); self.setSortRole(Qt.UserRole)
    def set_query(self,value):
        if value!=self.query:self.query=value;self.invalidateFilter()
    def filterAcceptsRow(self,row,parent):
        model=self.sourceModel()
        return search_row(model.rows[row],self.query,model.root)

class ScanSession:
    def __init__(self,tr,size_unit,options):
        self.options=copy.deepcopy(options)
        self.model=Model(tr,size_unit);self.proxy=ResultProxy(self.model);self.proxy.set_query(options['result_query'])
        self.q=queue.Queue(maxsize=5000);self.stop=threading.Event();self.pause=threading.Event();self.pause.set()
        self.worker=None;self.active=False;self.errors=0;self.state='ready';self.scan_root='';self.scan_record=None
        self.spec=None;self.auto_job=False;self.pending=[];self.closed=False;self.next_refresh=0;self.failed=False
        self.sort_column=0;self.sort_order=Qt.AscendingOrder;self.selection_paths=[]
    def emit(self,event):
        while not self.closed:
            try:self.q.put(event,timeout=.1);return
            except queue.Full:pass
    def close(self):
        self.closed=True;self.stop.set();self.pause.set()

def session_property(name):
    return property(lambda self:getattr(self.sessions[self.session_index],name),lambda self,v:setattr(self.sessions[self.session_index],name,v))

class NativeHotkeys(QAbstractNativeEventFilter):
    def __init__(self, window):
        super().__init__(); self.window=window
    def nativeEventFilter(self,event_type,message):
        if sys.platform=='win32' and (event_type in ('windows_dispatcher_MSG','windows_generic_MSG') if isinstance(event_type,str) else bytes(event_type) in (b'windows_dispatcher_MSG',b'windows_generic_MSG')):
            from ctypes.wintypes import MSG
            msg=MSG.from_address(int(message))
            if msg.message==WM_HOTKEY:
                action=self.window.registry.active.get(int(msg.wParam))
                if action:
                    QTimer.singleShot(0,self.window.actions[action])
                    return True,0
        return False,0

def button(layout,text,fn):
    b=QPushButton(text); b.clicked.connect(fn); layout.addWidget(b); return b

def combo(items,index=0):
    c=QComboBox(); c.addItems(items); c.setCurrentIndex(index); return c

def line(value='',hint=''):
    e=QLineEdit(value); e.setPlaceholderText(hint); return e

class Window(QMainWindow,ToolsMixin):
    model=session_property('model');proxy=session_property('proxy');scan_root=session_property('scan_root')
    scan_record=session_property('scan_record');active=session_property('active');state=session_property('state')
    errors=session_property('errors');stop=session_property('stop');pause=session_property('pause');worker=session_property('worker')
    @property
    def session(self):return self.sessions[self.session_index]
    def __init__(self):
        super().__init__()
        self.cfg=settings.load(); self.t=Translator(self.cfg['language']); self.sessions=[ScanSession(self.t,self.cfg['size_unit'],self.tab_options())]; self.session_index=0;self._building=False
        self.setWindowTitle('Shadows way '+VERSION); self.setWindowIcon(QIcon(str(BASE/'assets/logo.ico'))); QApplication.instance().setWindowIcon(self.windowIcon())
        self.resize(1120,680); self.full_size=self.size()
        self.local_shortcuts=[];self.update_queue=queue.Queue();self.update_busy=False
        self.update_check_parent=None; self.update_check_button=None; self.update_check_repo=None; self.update_manual_requested=False
        self.registry=Registry(); self.actions={'show_window':self.restore_window,'quick_action':self.quick_action,'pause_action':self.toggle}
        self.native=NativeHotkeys(self); QApplication.instance().installNativeEventFilter(self.native)
        self.qt_translator=QTranslator(self)
        self.tray=QSystemTrayIcon(self.windowIcon(),self); self.tray.setToolTip('Shadows way '+VERSION)
        self.tray.activated.connect(lambda r:self.restore_window() if r==QSystemTrayIcon.Trigger else None)
        self.tray_menu=None; self.load_qt_language(); self.build()
        if QSystemTrayIcon.isSystemTrayAvailable(): self.tray.show()
        self.timer=QTimer(self); self.timer.timeout.connect(self.drain); self.timer.start(60)
        self.auto_timer=QTimer(self); self.auto_timer.timeout.connect(self.auto_tick);self.auto_timer.start(1000)
        self.update_timer=QTimer(self);self.update_timer.timeout.connect(self.poll_update);self.update_timer.start(250)
        self.column_timer=QTimer(self);self.column_timer.setSingleShot(True);self.column_timer.timeout.connect(self.save)
        self.theme_timer=QTimer(self); self.theme_timer.timeout.connect(self.apply_theme); self.theme_timer.start(2000)
        self._theme_state=None; self.apply_appearance()
        try: self.configure_hotkeys(self.cfg['hotkeys'])
        except HotkeyError as e: QTimer.singleShot(0,lambda key=e.key,kind=e.kind:self.message('error',self.t(kind,key=key)))
        QApplication.instance().aboutToQuit.connect(self.cleanup)
        if self.cfg['update_auto'] and self.cfg['update_repo']:QTimer.singleShot(1500,lambda:self.check_updates(True))

    def load_qt_language(self):
        app=QApplication.instance(); app.removeTranslator(self.qt_translator)
        lang=self.cfg['language']
        if lang=='en': return
        try: folder=QLibraryInfo.path(QLibraryInfo.TranslationsPath)
        except AttributeError: folder=QLibraryInfo.location(QLibraryInfo.TranslationsPath)
        for p in (BASE/'qt_translations',Path(folder)):
            if self.qt_translator.load('qtbase_'+('zh_CN' if lang=='zh' else lang),str(p)):
                app.installTranslator(self.qt_translator); break

    def build(self):
        self._building=True
        t=self.t; cfg=self.cfg
        for shortcut in getattr(self,'copy_shortcuts',[]): shortcut.setEnabled(False); shortcut.deleteLater()
        w=QWidget(); self.setCentralWidget(w); outer=QVBoxLayout(w); outer.setContentsMargins(16,16,16,12); outer.setSpacing(10)
        tab_row=QHBoxLayout();outer.addLayout(tab_row)
        self.tabbar=QTabBar();self.tabbar.setExpanding(False);self.tabbar.setTabsClosable(len(self.sessions)>1);self.tabbar.setElideMode(Qt.ElideMiddle)
        for session in self.sessions:
            idx=self.tabbar.addTab(self.tab_label(session));self.tabbar.setTabToolTip(idx,session.options['folder'])
        self.tabbar.setCurrentIndex(self.session_index);tab_row.addWidget(self.tabbar,1)
        button(tab_row,t('new_tab'),self.new_tab)
        self.tabbar.currentChanged.connect(self.switch_tab);self.tabbar.tabCloseRequested.connect(self.close_tab)
        top=QHBoxLayout(); outer.addLayout(top)
        self.path=line(cfg['folder'],t('folder')); top.addWidget(self.path,1);self.path.textChanged.connect(self.rename_tab_label)
        button(top,t('browse'),self.browse); mini_btn=button(top,'↗',self.toggle_mini); mini_btn.setToolTip(t('expand' if cfg['mini'] else 'mini')); mini_btn.setAccessibleName(t('expand' if cfg['mini'] else 'mini'))
        self.tools_btn=QPushButton(t('tools')); top.addWidget(self.tools_btn); tools_menu=QMenu(self.tools_btn)
        for key,fn in [('compare',self.compare_dialog),('duplicates',self.duplicate_dialog),('rename',self.rename_dialog),('undo_rename',self.undo_dialog),('history',self.history_dialog),('columns',self.columns_dialog),('check_updates',self.check_updates),('backup_export',self.export_settings),('backup_import',self.import_settings)]:
            tools_menu.addAction(t(key),fn)
        self.tools_btn.setMenu(tools_menu)
        b=button(top,'⚙',self.preferences); b.setToolTip(t('settings')); b.setAccessibleName(t('settings'))
        b=button(top,'ⓘ',self.about); b.setToolTip(t('about')); b.setAccessibleName(t('about'))
        self.details=QWidget(); outer.addWidget(self.details); dv=QVBoxLayout(self.details); dv.setContentsMargins(0,0,0,0)
        f=QHBoxLayout(); dv.addLayout(f)
        self.favorite=QComboBox(); f.addWidget(self.favorite,1); self.refresh_favorites()
        self.favorite.activated.connect(self.choose_favorite)
        button(f,t('add_favorite'),self.add_favorite); button(f,t('remove_favorite'),self.remove_favorite)
        f=QHBoxLayout(); dv.addLayout(f)
        f.addWidget(QLabel(t('depth'))); self.depth=QSpinBox(); self.depth.setRange(-1,99999); self.depth.setSpecialValueText(t('all_sub')); self.depth.setValue(cfg['depth']); f.addWidget(self.depth)
        self.mode=combo([t(k) for k in ('all_files','selected_formats','custom_filter')],cfg['mode']); f.addWidget(self.mode)
        self.ext=line(cfg['custom'],'jpg; png; webp'); f.addWidget(self.ext,1)
        self.format_btn=button(f,t('formats'),self.formats)
        self.name=line(cfg['name_filter'],t('part_name')); f.addWidget(self.name,1)
        self.advanced_btn=button(f,t('advanced_filter'),self.advanced_dialog); self.update_advanced_label()
        self.mode.currentIndexChanged.connect(self.update_filter); self.update_filter()
        f=QHBoxLayout(); dv.addLayout(f); self.preset=QComboBox(); f.addWidget(self.preset,1); self.refresh_presets(); self.preset.activated.connect(self.apply_preset)
        button(f,t('save_preset'),self.save_preset); button(f,t('delete_preset'),self.delete_preset)
        self.search_bar=QWidget();outer.addWidget(self.search_bar); sb=QHBoxLayout(self.search_bar);sb.setContentsMargins(0,0,0,0)
        self.result_search=line(cfg['result_query'],t('result_search'));self.result_search.setObjectName('resultSearch');self.result_search.setClearButtonEnabled(True);sb.addWidget(self.result_search,1)
        self.auto_check=QCheckBox(t('auto_refresh'));self.auto_check.setChecked(cfg['auto_refresh']);self.auto_check.setToolTip(t('auto_hint'));sb.addWidget(self.auto_check)
        self.columns_btn=button(sb,t('columns'),self.columns_dialog)
        self.result_search.textChanged.connect(self.result_query_changed);self.auto_check.toggled.connect(self.auto_changed)
        self.proxy.set_query(cfg['result_query'])
        bar=QHBoxLayout(); outer.addLayout(bar)
        self.startbtn=button(bar,t('start'),self.start); self.pausebtn=button(bar,t('pause'),self.toggle); self.stopbtn=button(bar,t('stop'),self.request_stop)
        self.progress=QProgressBar(); self.progress.setTextVisible(False); bar.addWidget(self.progress,1)
        self.status=QLabel(); outer.addWidget(self.status)
        self.table=QTableView(); self.table.setModel(self.proxy); self.table.setSortingEnabled(True)
        # A wrapped path can collapse to its first segment in a single-height row.
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setAlternatingRowColors(True); self.apply_columns();self.table.sortByColumn(self.session.sort_column,self.session.sort_order);self.restore_selection(self.session.selection_paths)
        self.table.doubleClicked.connect(self.open_item); outer.addWidget(self.table,1)
        self.mini_hint=QLabel(t('mini_hint')); self.mini_hint.setWordWrap(True); outer.addWidget(self.mini_hint)
        bar=QHBoxLayout(); outer.addLayout(bar); self.count=QLabel(); bar.addWidget(self.count,1)
        self.copy_mode=combo([t(k) for k in COPY_KEYS],cfg['copy_mode']); bar.addWidget(self.copy_mode)
        button(bar,t('copy'),self.copy); self.exportbtn=button(bar,t('export'),self.save_export)
        self.copy_shortcuts=[]
        for key,parent,fn in [('Ctrl+C',self,self.copy_shortcut),('Ctrl+A',self.table,self.table.selectAll),('Ctrl+T',self,self.new_tab),('Ctrl+W',self,self.close_current_tab)]:
            shortcut=QShortcut(QKeySequence(key),parent); shortcut.activated.connect(fn); self.copy_shortcuts.append(shortcut)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu); self.table.customContextMenuRequested.connect(self.table_menu)
        if self.tray_menu: self.tray_menu.deleteLater()
        self.tray_menu=QMenu(self); self.tray_menu.addAction(t('open'),self.restore_window); self.tray_menu.addAction(t('mini'),self.show_mini); self.tray_menu.addAction(t('settings'),self.preferences); self.tray_menu.addAction(t('quit'),self.quit); self.tray.setContextMenu(self.tray_menu)
        self._building=False;self.update_status(); self.update_mini()

    def tab_options(self):return {k:copy.deepcopy(self.cfg[k]) for k in TAB_KEYS}
    def tab_label(self,session):
        folder=session.options.get('folder','').strip()
        label=(Path(folder).name or folder) if folder else self.t('new_tab')
        return label+(' •' if session.active else '')
    def rename_tab_label(self,text):
        if self._building:return
        self.session.options['folder']=text;self.tabbar.setTabText(self.session_index,self.tab_label(self.session));self.tabbar.setTabToolTip(self.session_index,text)
    def refresh_tab_labels(self):
        if self._building:return
        for i,session in enumerate(self.sessions):
            self.tabbar.setTabText(i,self.tab_label(session));self.tabbar.setTabToolTip(i,session.options['folder'])
    def switch_tab(self,index):
        if self._building or index<0 or index==self.session_index:return
        self.capture();self.session_index=index;self.cfg.update(copy.deepcopy(self.session.options));self.build();self.save()
    def new_tab(self):
        self.capture()
        options=self.tab_options();options.update(folder='',result_query='',auto_refresh=False)
        self.sessions.append(ScanSession(self.t,self.cfg['size_unit'],options));self.session_index=len(self.sessions)-1
        self.cfg.update(copy.deepcopy(options));self.build();self.save();self.path.setFocus()
    def close_current_tab(self):self.close_tab(self.session_index)
    def close_tab(self,index):
        if len(self.sessions)<=1 or not 0<=index<len(self.sessions):return
        target=self.sessions[index]
        if target.active and not self.message('close',self.t('close_active_tab'),True):return
        self.capture();target.close();del self.sessions[index]
        if index<self.session_index:self.session_index-=1
        elif index==self.session_index:self.session_index=min(index,len(self.sessions)-1)
        self.cfg.update(copy.deepcopy(self.session.options));self.build();self.save()
    def selected_paths(self):
        return [self.model.rows[self.proxy.mapToSource(i).row()][1] for i in self.table.selectionModel().selectedRows()]
    def restore_selection(self,paths):
        if not paths:return
        from PySide6.QtCore import QItemSelectionModel
        selection=self.table.selectionModel();wanted=set(paths)
        selection.clearSelection()
        for i in range(self.proxy.rowCount()):
            idx=self.proxy.index(i,0)
            if self.model.rows[self.proxy.mapToSource(idx).row()][1] in wanted:
                selection.select(idx,QItemSelectionModel.Select|QItemSelectionModel.Rows)
    def apply_columns(self):
        data=clean_columns(self.cfg['columns']);self.cfg['columns']=data
        header=self.table.horizontalHeader();header.setSectionsMovable(True)
        # Keep Qt's geometry signals live. Only suppress our settings callbacks.
        self._applying_columns=True
        try:
            for visual,logical in enumerate(data['order']):
                current=header.visualIndex(logical)
                if current!=visual:header.moveSection(current,visual)
            for i in range(len(COLUMN_KEYS)):
                self.table.setColumnHidden(i,False);self.table.setColumnWidth(i,data['widths'][i]);self.table.setColumnHidden(i,i in data['hidden'])
        finally:
            self._applying_columns=False
        self.table.doItemsLayout()
        self.table.viewport().update()
        # The header is newly created on every UI rebuild.
        if not getattr(header,'_sw_connected',False):
            header.sectionMoved.connect(self.columns_changed);header.sectionResized.connect(self.columns_changed);header._sw_connected=True
    def columns_changed(self,*_):
        if self._building or self._applying_columns:return
        header=self.table.horizontalHeader();old=self.cfg['columns']['widths']
        self.cfg['columns']=clean_columns({'order':[header.logicalIndex(i) for i in range(len(COLUMN_KEYS))],
            'hidden':[i for i in range(len(COLUMN_KEYS)) if self.table.isColumnHidden(i)],
            'widths':[old[i] if self.table.isColumnHidden(i) else min(3000,max(45,self.table.columnWidth(i))) for i in range(len(COLUMN_KEYS))]})
        if hasattr(self,'column_timer'):self.column_timer.start(350)
    def columns_dialog(self):
        t=self.t;d=QDialog(self);d.setWindowTitle(t('columns'));d.resize(420,450);v=QVBoxLayout(d)
        hint=QLabel(t('columns_hint'));hint.setWordWrap(True);v.addWidget(hint)
        box=QListWidget();v.addWidget(box,1);data=copy.deepcopy(self.cfg['columns'])
        def populate():
            box.clear()
            for i in data['order']:
                item=QListWidgetItem(self.model.headerData(i,Qt.Horizontal));item.setData(Qt.UserRole,i)
                item.setFlags(item.flags()|Qt.ItemIsUserCheckable);item.setCheckState(Qt.Unchecked if i in data['hidden'] else Qt.Checked);box.addItem(item)
        def move(delta):
            i=box.currentRow();j=i+delta
            if i>=0 and 0<=j<box.count():item=box.takeItem(i);box.insertItem(j,item);box.setCurrentRow(j)
        def reset():
            nonlocal data
            data=copy.deepcopy(DEFAULT_COLUMNS);populate()
        def commit():
            data['order']=[box.item(i).data(Qt.UserRole) for i in range(box.count())]
            data['hidden']=[box.item(i).data(Qt.UserRole) for i in range(box.count()) if box.item(i).checkState()==Qt.Unchecked]
            if len(data['hidden'])==len(COLUMN_KEYS):self.message('error',t('column_required'),parent=d);return
            self.cfg['columns']=clean_columns(data);self.apply_columns();self.save();d.accept()
        populate();bar=QHBoxLayout();v.addLayout(bar);button(bar,t('move_up'),lambda:move(-1));button(bar,t('move_down'),lambda:move(1));button(bar,t('reset'),reset)
        bar=QHBoxLayout();v.addLayout(bar);button(bar,t('save'),commit);button(bar,t('cancel'),d.reject);d.exec()
    def apply_moves(self,moved):
        for session in self.sessions:
            if any(r[1] in moved for r in session.model.rows):
                session.model.replace([(Path(moved[r[1]]).name,moved[r[1]],*r[2:]) if r[1] in moved else r for r in session.model.rows])
                session.selection_paths=[moved.get(x,x) for x in session.selection_paths]
        self.update_status()
    def any_scan(self):return any(s.active for s in self.sessions)
    def invalidate_results(self):
        for s in self.sessions:s.model.clear();s.spec=None;s.state='ready'
        self.update_status()
    def undo_dialog(self):
        t=self.t
        if self.any_scan():self.message('error',t('finish_scan'));return
        try:plan=load_undo(settings.PATH)
        except (OSError,ToolError) as e:self._tool_error(e);return
        d=QDialog(self);d.setWindowTitle(t('undo_rename'));d.resize(850,500);v=QVBoxLayout(d)
        hint=QLabel(t('undo_hint'));hint.setWordWrap(True);v.addWidget(hint)
        results_table(v,[t('old_path'),t('new_path')],[(a,b) for a,b,_ in plan])
        def commit():
            if not self.message('undo_rename',t('undo_confirm',count=len(plan)),True,d):return
            try:
                moved,warning=execute_undo(plan,settings.PATH);self.apply_moves(moved)
                self.message('undo_rename',t('undo_done',count=len(moved))+(('\n'+t('undo_warning',detail=warning)) if warning else ''),parent=d);d.accept()
            except (OSError,ToolError) as e:
                self._tool_error(e,d)
                if isinstance(e,ToolError) and e.key=='rename_rollback':self.invalidate_results();d.reject()
        bar=QHBoxLayout();v.addLayout(bar);button(bar,t('undo_rename'),commit);button(bar,t('cancel'),d.reject);d.exec()
    def check_updates(self,automatic=False,parent=None,repo=None,check_button=None):
        repo=self.cfg['update_repo'] if repo is None else repo
        if not repo:
            if not automatic:self.message('updates',self.t('repo_missing'),parent=parent)
            return
        if self.update_busy:
            if parent is not None and check_button is not None and repo==self.update_check_repo:
                # A startup check can be shown in Settings when the user requests it.
                self.update_check_parent=parent;self.update_check_button=check_button;self.update_manual_requested=True
                check_button.setEnabled(False);check_button.setText(self.t('checking_updates'))
                return
            if not automatic:self.message('updates',self.t('checking_updates'),parent=parent)
            return
        self.update_busy=True
        self.update_check_parent=parent; self.update_check_button=check_button;self.update_check_repo=repo;self.update_manual_requested=not automatic
        if check_button is not None:
            check_button.setEnabled(False); check_button.setText(self.t('checking_updates'))
        if not automatic:self.status.setText(self.t('checking_updates'))
        def work():
            try:self.update_queue.put((repo,automatic,check_release(repo),None))
            except Exception as e:self.update_queue.put((repo,automatic,None,str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll_update(self):
        parent=self.update_check_parent
        modal=QApplication.activeModalWidget()
        if modal is not None and modal is not parent:return
        try:repo,automatic,result,error=self.update_queue.get_nowait()
        except queue.Empty:return
        self.update_busy=False
        check_button=self.update_check_button
        automatic=automatic and not self.update_manual_requested
        self.update_check_parent=None;self.update_check_button=None;self.update_check_repo=None;self.update_manual_requested=False
        if check_button is not None:
            check_button.setEnabled(True);check_button.setText(self.t('check_updates'))
        if parent is not None and not parent.isVisible():parent=None
        if parent is None and repo!=self.cfg['update_repo']:return
        if error:
            if not automatic:self.message('updates',self.t('update_error',detail=error),parent=parent)
        elif result['newer']:
            box=QMessageBox(parent or self); box.setWindowTitle(self.t('updates')); box.setIcon(QMessageBox.Information)
            box.setTextFormat(Qt.PlainText)
            box.setText(self.t('update_available',version=result['tag']))
            box.setInformativeText(result['notes'] or self.t('update_download_hint'))
            update=box.addButton(self.t('download_update'),QMessageBox.AcceptRole)
            box.setDefaultButton(box.addButton(self.t('cancel'),QMessageBox.RejectRole))
            box.exec()
            if box.clickedButton() is update:self.start_update_download(result,parent)
        elif not automatic:self.message('updates',self.t('up_to_date',version=VERSION),parent=parent)
        self.update_status()

    def start_update_download(self,result,parent=None):
        if self.update_busy:return
        self.update_busy=True
        installed=getattr(sys,'frozen',False) and Path(sys.executable).name.casefold()=='shadows way.exe'
        destination=QStandardPaths.writableLocation(QStandardPaths.DownloadLocation) or str(Path.home()/'Downloads')
        cancel=threading.Event(); events=queue.Queue()
        dialog=QProgressDialog(self.t('downloading_update'),self.t('cancel'),0,100,parent or self)
        dialog.setWindowTitle(self.t('updates')); dialog.setWindowModality(Qt.WindowModal)
        dialog.setAutoClose(False); dialog.setAutoReset(False); dialog.setMinimumDuration(0)
        dialog.canceled.connect(cancel.set)
        timer=QTimer(self); timer.setInterval(100)

        def progress(received,total):
            events.put(('progress',received*100//total))

        def worker():
            try:events.put(('done',download_release(result,not installed,destination,progress,cancel)))
            except Exception as exc:events.put(('error',str(exc)))

        def poll():
            while True:
                try:kind,value=events.get_nowait()
                except queue.Empty:return
                if kind=='progress':
                    if not cancel.is_set():dialog.setValue(value)
                    continue
                timer.stop(); timer.deleteLater(); dialog.hide(); dialog.deleteLater()
                self.update_busy=False
                if cancel.is_set():return
                target=parent if parent is not None and parent.isVisible() else None
                if kind=='error':self.message('updates',self.t('update_error',detail=value),parent=target);return
                self.update_download_ready(value,target)
                return

        timer.timeout.connect(poll); dialog.setValue(0); dialog.show(); timer.start()
        threading.Thread(target=worker,daemon=True).start()

    def update_download_ready(self,path,parent=None):
        box=QMessageBox(parent or self); box.setWindowTitle(self.t('updates')); box.setIcon(QMessageBox.Information)
        box.setTextFormat(Qt.PlainText); box.setText(self.t('update_downloaded',path=str(path)))
        folder=box.addButton(self.t('open_download_folder'),QMessageBox.ActionRole)
        install=box.addButton(self.t('install_update'),QMessageBox.AcceptRole) if path.suffix.lower()=='.exe' else None
        box.setDefaultButton(box.addButton(self.t('close'),QMessageBox.RejectRole)); box.exec()
        if box.clickedButton() is folder:QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))
        elif install is not None and box.clickedButton() is install:
            if self.message('updates',self.t('install_update_confirm'),True,parent):
                try:os.startfile(str(path))
                except OSError as exc:self.message('updates',self.t('update_error',detail=str(exc)),parent=parent)
                else:self.quit()

    def message(self,key,text,confirm=False,parent=None):
        box=QMessageBox(parent or self); box.setWindowTitle(self.t(key)); box.setText(str(text)); box.setTextFormat(Qt.PlainText)
        box.setIcon(QMessageBox.Question if confirm else QMessageBox.Information)
        if key=='about':box.setIconPixmap(self.windowIcon().pixmap(96,96))
        yes=box.addButton(self.t('yes' if confirm else 'ok'),QMessageBox.AcceptRole)
        if confirm: box.setDefaultButton(box.addButton(self.t('no'),QMessageBox.RejectRole))
        box.exec(); return box.clickedButton()==yes

    def save(self):
        try: settings.save(self.cfg); return True
        except OSError as e: self.message('error',self.t('save_failed',detail=e)); return False
    def capture(self):
        self.cfg.update(folder=self.path.text(),depth=self.depth.value(),mode=self.mode.currentIndex(),custom=self.ext.text(),name_filter=self.name.text(),copy_mode=self.copy_mode.currentIndex(),result_query=self.result_search.text(),auto_refresh=self.auto_check.isChecked())
        self.session.options=self.tab_options();self.session.sort_column=self.table.horizontalHeader().sortIndicatorSection();self.session.sort_order=self.table.horizontalHeader().sortIndicatorOrder();self.session.selection_paths=self.selected_paths()
    def browse(self):
        p=QFileDialog.getExistingDirectory(self,self.t('choose_folder'),self.path.text(),QFileDialog.ShowDirsOnly|QFileDialog.DontUseNativeDialog)
        if p: self.path.setText(p); self.capture(); self.save()
    def update_filter(self,*_):
        mode=self.mode.currentIndex(); self.ext.setEnabled(mode==2); self.format_btn.setEnabled(True)
        self.mode.setToolTip(self.t('all_hint') if mode==0 else self.mode.currentText())
    def refresh_favorites(self):
        self.favorite.clear(); self.favorite.addItem(self.t('choose_favorite'),None)
        for p in self.cfg['favorites']: self.favorite.addItem(p,p)
    def choose_favorite(self,i):
        p=self.favorite.itemData(i)
        if p: self.path.setText(p)
    def add_favorite(self):
        path=self.path.text().strip()
        if not os.path.isdir(path): self.message('error',self.t('invalid_folder')); return
        path=os.path.abspath(path)
        if path not in self.cfg['favorites']: self.cfg['favorites'].append(path); self.save(); self.refresh_favorites()
        self.favorite.setCurrentIndex(self.favorite.findData(path))
    def remove_favorite(self):
        p=self.favorite.currentData()
        if p: self.cfg['favorites'].remove(p); self.save(); self.refresh_favorites()
    def refresh_presets(self):
        self.preset.clear(); self.preset.addItem(self.t('choose_preset'),None)
        for p in sorted(self.cfg['presets'],key=str.casefold): self.preset.addItem(p,p)
    def preset_data(self):
        return {'depth':self.depth.value(),'mode':self.mode.currentIndex(),'custom':self.ext.text(),'name_filter':self.name.text(),'selected':list(self.cfg['selected']),'advanced':copy.deepcopy(self.cfg['advanced'])}
    def save_preset(self):
        d=QDialog(self); d.setWindowTitle(self.t('save_preset')); v=QVBoxLayout(d); e=line('',self.t('preset_name')); v.addWidget(e)
        b=QHBoxLayout(); v.addLayout(b); button(b,self.t('save'),d.accept); button(b,self.t('cancel'),d.reject)
        if not d.exec() or not e.text().strip(): return
        p=e.text().strip()
        if p in self.cfg['presets'] and not self.message('presets',self.t('overwrite'),True): return
        self.cfg['presets'][p]=self.preset_data(); self.save(); self.refresh_presets(); self.preset.setCurrentIndex(self.preset.findData(p))
    def apply_preset(self,i):
        p=self.preset.itemData(i)
        if not p: return
        self.load_preset_values(settings.clean_preset(self.cfg['presets'][p])); self.capture(); self.save()
    def load_preset_values(self,data):
        self.depth.setValue(data['depth']); self.mode.setCurrentIndex(data['mode']); self.ext.setText(data['custom']); self.name.setText(data['name_filter']); self.cfg['selected']=list(data['selected']); self.cfg['advanced']=settings.clean_advanced(data.get('advanced')); self.update_advanced_label()
    def delete_preset(self):
        p=self.preset.currentData()
        if p and self.message('presets',self.t('delete_confirm'),True):
            del self.cfg['presets'][p]; self.save(); self.refresh_presets()

    def formats(self):
        t=self.t; d=QDialog(self); d.setWindowTitle(t('library')); d.resize(630,600); v=QVBoxLayout(d)
        search=line('',t('search_ext')); v.addWidget(search); tree=QTreeWidget(); tree.setHeaderLabel(t('selected_formats')); v.addWidget(tree)
        library=copy.deepcopy(self.cfg['library']); selected=set(self.cfg['selected'])
        def read_selected():
            return {tree.topLevelItem(i).child(j).text(0) for i in range(tree.topLevelItemCount()) for j in range(tree.topLevelItem(i).childCount()) if tree.topLevelItem(i).child(j).checkState(0)==Qt.Checked}
        def populate():
            tree.clear(); represented=set()
            for key,values in library.items():
                parent=QTreeWidgetItem(tree,[t.category(key)]); parent.setFlags(parent.flags()|Qt.ItemIsAutoTristate|Qt.ItemIsUserCheckable); parent.setCheckState(0,Qt.Unchecked)
                for ext in settings.extensions(values):
                    represented.add(ext); item=QTreeWidgetItem(parent,[ext]); item.setCheckState(0,Qt.Checked if ext in selected else Qt.Unchecked)
            # A preset may refer to a custom extension removed from the library.
            extra=selected-represented
            if extra:
                parent=QTreeWidgetItem(tree,[t('other')]); parent.setFlags(parent.flags()|Qt.ItemIsAutoTristate|Qt.ItemIsUserCheckable)
                for ext in sorted(extra): QTreeWidgetItem(parent,[ext]).setCheckState(0,Qt.Checked)
            filter_tree(search.text())
        def filter_tree(q):
            q=q.casefold()
            for i in range(tree.topLevelItemCount()):
                parent=tree.topLevelItem(i); visible=False
                for j in range(parent.childCount()):
                    child=parent.child(j); show=q in child.text(0).casefold() or q in parent.text(0).casefold(); child.setHidden(not show); visible|=show
                parent.setHidden(not visible)
                if q and visible: parent.setExpanded(True)
        def edit():
            nonlocal library,selected
            ed=QDialog(d); ed.setWindowTitle(t('edit_library')); ed.resize(650,500); ev=QVBoxLayout(ed); hint=QLabel(t('library_hint')); hint.setWordWrap(True); ev.addWidget(hint)
            field=QPlainTextEdit('\n'.join(t.category(k)+': '+val for k,val in library.items())); ev.addWidget(field)
            known={t.category(k):k for k in CAT_KEYS}; b=QHBoxLayout(); ev.addLayout(b); button(b,t('save'),ed.accept); button(b,t('cancel'),ed.reject)
            if not ed.exec(): return
            new={}
            for row in field.toPlainText().splitlines():
                if not row.strip(): continue
                k,sep,values=row.partition(':')
                if not sep or not k.strip(): self.message('error',t('bad_library',line=row),parent=d); return
                new[known.get(k.strip(),k.strip())]=' '.join(settings.extensions(values))
            selected=read_selected(); library=new; populate()
        def restore():
            nonlocal library,selected
            selected=read_selected(); library=copy.deepcopy(settings.LIB); populate()
        def check_all(state):
            for i in range(tree.topLevelItemCount()): tree.topLevelItem(i).setCheckState(0,state)
        search.textChanged.connect(filter_tree); populate()
        b=QHBoxLayout(); v.addLayout(b); button(b,t('select_all'),lambda:check_all(Qt.Checked)); button(b,t('select_none'),lambda:check_all(Qt.Unchecked))
        b=QHBoxLayout(); v.addLayout(b); button(b,t('edit_library'),edit); button(b,t('restore_library'),restore)
        b=QHBoxLayout(); v.addLayout(b); button(b,t('save'),d.accept); button(b,t('cancel'),d.reject)
        if d.exec():
            self.cfg['library']=library; self.cfg['selected']=sorted(read_selected()); self.mode.setCurrentIndex(1); self.capture(); self.save()

    def start(self):
        if self.active:return
        root=self.path.text().strip()
        if not os.path.isdir(root):self.restore_window();self.message('error',self.t('invalid_folder'));return
        mode=self.mode.currentIndex();ex=None if mode==0 else list(self.cfg['selected']) if mode==1 else settings.extensions(self.ext.text())
        if ex is not None and not ex:self.message('error',self.t('empty_filter'));return
        try:bounds=validate_filters(self.cfg['advanced'])
        except ToolError as exc:self.message('error',self.t(exc.key));return
        self.path.setText(os.path.abspath(root));self.capture();self.save()
        session=self.session;session.scan_root=self.path.text();session.model.root=session.scan_root
        session.spec=(session.scan_root,self.depth.value(),ex,self.name.text(),bounds)
        session.scan_record={'folder':session.scan_root,'time':datetime.now().isoformat(' ',timespec='seconds'),'preset':self.preset_data()}
        session.model.clear();session.selection_paths=[];self.launch_scan(session,False)
    def launch_scan(self,session,automatic):
        if session.active or session.closed or session.spec is None:return
        root,depth,ex,name,bounds=session.spec
        session.errors=0;session.failed=False;session.stop.clear();session.pause.set();session.active=True;session.auto_job=automatic;session.pending=[]
        session.state='refreshing' if automatic else 'scanning'
        if session is self.session:self.update_status()
        self.refresh_tab_labels()
        def work():
            try:
                for r in scan(root,depth,ex,name,session.pause,session.stop,lambda e:session.emit(('error',e))):
                    if session.closed:return
                    if matches(r,bounds):session.emit(('row',r))
            except Exception as e:session.emit(('fatal',str(e)))
            finally:session.emit(('done',session.stop.is_set()))
        session.worker=threading.Thread(target=work,daemon=True);session.worker.start()
    def drain(self):
        history_changed=False
        for session in list(self.sessions):
            rows=[];dirty=False;fatal=None;completed=False;stopped=False
            for _ in range(2000):
                try:k,x=session.q.get_nowait()
                except queue.Empty:break
                dirty=True
                if k=='row':rows.append(x)
                elif k=='error':session.errors+=1
                elif k=='fatal':session.errors+=1;session.failed=True;fatal=x
                elif k=='done':session.active=False;stopped=x;session.pause.set();completed=True
            if session.auto_job:session.pending.extend(rows)
            else:session.model.add(rows)
            if completed:
                if session.auto_job:
                    if not stopped and not session.errors:
                        # Avoid resetting identical lists, preserve selection when the snapshot changes.
                        old={r[1]:r for r in session.model.rows};new={r[1]:r for r in session.pending}
                        if old!=new:
                            selected=self.selected_paths() if session is self.session else session.selection_paths
                            session.model.replace(session.pending)
                            if session is self.session:self.restore_selection(selected)
                        session.state='done'
                    else:session.state='refresh_failed' if session.errors else 'stopped'
                else:
                    session.state='stopped' if stopped or session.failed else 'done'
                    if stopped or session.failed:session.spec=None
                    if session.scan_record:
                        session.scan_record.update(count=len(session.model.rows),status=session.state,errors=session.errors)
                        self.cfg['history']=(self.cfg['history']+[session.scan_record])[-100:];session.scan_record=None;history_changed=True
                session.pending=[];session.auto_job=False;session.next_refresh=time.monotonic()+15
            if dirty and session is self.session:self.update_status()
            if completed:self.refresh_tab_labels()
            if fatal and session is self.session:self.status.setText(self.t('error')+': '+fatal)
        if history_changed:self.save()
    def auto_tick(self):
        if QApplication.activeModalWidget():return
        now=time.monotonic()
        # At most one automatic rescan at a time; manual scans in different tabs are independent.
        if any(s.active and s.auto_job for s in self.sessions):return
        for session in self.sessions:
            if session.options['auto_refresh'] and session.spec and not session.active and now>=session.next_refresh:
                self.launch_scan(session,True);break
    def auto_changed(self,value):
        self.cfg['auto_refresh']=bool(value);self.session.options['auto_refresh']=bool(value);self.session.next_refresh=time.monotonic()+15
        if not value and self.session.auto_job:self.request_stop()
        self.save()
    def result_query_changed(self,value):
        self.cfg['result_query']=value;self.session.options['result_query']=value;self.proxy.set_query(value);self.update_status()
    def request_stop(self):
        if self.active: self.stop.set(); self.pause.set(); self.state='stopping'; self.update_status()
    def toggle(self):
        if not self.active or self.stop.is_set(): return
        if self.pause.is_set(): self.pause.clear(); self.state='paused'
        else: self.pause.set(); self.state='refreshing' if self.session.auto_job else 'scanning'
        self.update_status()
    def update_status(self):
        self.startbtn.setEnabled(not self.active); self.pausebtn.setEnabled(self.active and self.state!='stopping'); self.stopbtn.setEnabled(self.active)
        self.pausebtn.setText(self.t('resume' if self.state=='paused' else 'pause'))
        self.progress.setRange(0,0 if self.active and self.state in ('scanning','refreshing') else 1); self.progress.setValue(int(self.state=='done'))
        self.status.setText(self.t(self.state)); self.count.setText(self.t('count',count=len(self.model.rows),errors=self.errors)+(' · '+self.t('visible_count',count=self.proxy.rowCount()) if self.session.proxy.query else ''))
    def rows_in_order(self,selected=False):
        indices=self.table.selectionModel().selectedRows() if selected and not self.cfg['mini'] else []
        if indices: indices=sorted(indices,key=lambda i:i.row())
        else: indices=[self.proxy.index(i,0) for i in range(self.proxy.rowCount())]
        return [self.model.rows[self.proxy.mapToSource(i).row()] for i in indices]
    def copy_shortcut(self):
        focus=QApplication.focusWidget()
        if isinstance(focus,(QLineEdit,QPlainTextEdit,QTextEdit,QSpinBox)): return
        self.copy()
    def copy(self):
        rows=self.rows_in_order(True); col=self.copy_mode.currentIndex()
        if rows:
            values=copy_values(rows,col,self.scan_root); QApplication.clipboard().setText('\n'.join(values))
            self.status.setText(self.t('copied',count=len(values)))
    def table_menu(self,pos):
        menu=QMenu(self); menu.addAction(self.t('copy'),self.copy); menu.addAction(self.t('rename'),self.rename_dialog); menu.addAction(self.t('undo_rename'),self.undo_dialog);menu.addAction(self.t('columns'),self.columns_dialog); menu.addAction(self.t('select_all'),self.table.selectAll); menu.addAction(self.t('select_none'),self.table.clearSelection); menu.exec(self.table.viewport().mapToGlobal(pos))
    def open_item(self,i):
        if i.column() not in (0,1): return
        r=self.model.rows[self.proxy.mapToSource(i).row()]; p=r[1] if i.column()==0 else os.path.dirname(r[1])
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(p)): self.message('error',self.t('open_failed'))
    def save_export(self):
        p,f=QFileDialog.getSaveFileName(self,self.t('export'),'files','TXT (*.txt);;CSV (*.csv);;Excel (*.xlsx);;HTML (*.html);;JSON (*.json);;XML (*.xml)',options=QFileDialog.DontUseNativeDialog)
        if not p:return
        if not Path(p).suffix: p+=f.split('*')[1].split(')')[0]
        try: export(p,self.rows_in_order(),self.t.headers); self.message('export',self.t('export_saved'))
        except Exception as e: self.message('error',str(e))

    def configure_hotkeys(self,mapping):
        self.registry.configure(mapping)
        for s in self.local_shortcuts: s.setEnabled(False); s.deleteLater()
        self.local_shortcuts=[]
        if sys.platform!='win32':
            for action,key in mapping.items():
                if key.strip():
                    shortcut=QShortcut(QKeySequence(key.replace('Win','Meta')),self); shortcut.activated.connect(self.actions[action]); self.local_shortcuts.append(shortcut)
    def preferences(self):
        t=self.t; self.capture(); pending=copy.deepcopy(self.cfg)
        d=QDialog(self); d.setWindowTitle(t('settings')); d.resize(550,420); v=QVBoxLayout(d); tabs=QTabWidget(); v.addWidget(tabs)
        a=QWidget(); av=QFormLayout(a); tabs.addTab(a,t('appearance'))
        theme=combo([t(k) for k in ('system','light','dark')],['system','light','dark'].index(pending['theme'])); theme.setObjectName('themeCombo'); av.addRow(t('theme'),theme)
        lang=combo(list(LANGUAGES.values()),list(LANGUAGES).index(pending['language'])); av.addRow(t('language'),lang)
        size_unit=combo([t('unit_'+k) for k in SIZE_UNITS],SIZE_UNITS.index(pending['size_unit'])); size_unit.setObjectName('sizeUnitCombo'); av.addRow(t('size_unit'),size_unit)
        size_hint=QLabel(t('size_unit_hint')); size_hint.setWordWrap(True); av.addRow(size_hint)
        b=QWidget(); bv=QVBoxLayout(b); tabs.addTab(b,t('behavior')); checks={}
        for k in ('tray','top','mini','autostart','context_menu'):
            c=QCheckBox(t(k)); c.setChecked(pending[k]); bv.addWidget(c); checks[k]=c
            if k in ('autostart','context_menu') and sys.platform!='win32': c.setEnabled(False)
        bv.addStretch()
        h=QWidget(); hv=QFormLayout(h); tabs.addTab(h,t('hotkeys')); keys={}
        hint=QLabel(t('hotkey_hint')); hint.setWordWrap(True); hv.addRow(hint)
        for action,value in pending['hotkeys'].items():
            e=line(value); hv.addRow(t(action),e); keys[action]=e
        if sys.platform!='win32': hv.addRow(QLabel(t('hotkey_local')))
        u=QWidget();uv=QFormLayout(u);tabs.addTab(u,t('updates'))
        repo=line(pending['update_repo'],'https://github.com/'+OFFICIAL_REPOSITORY);repo.setObjectName('updateRepo');uv.addRow(t('repo_address'),repo)
        update_auto=QCheckBox(t('check_at_start'));update_auto.setChecked(pending['update_auto']);uv.addRow(update_auto)
        update_hint=QLabel(t('update_hint'));update_hint.setWordWrap(True);uv.addRow(update_hint)
        check_now=QPushButton(t('check_updates'));check_now.setObjectName('checkUpdatesButton');uv.addRow(check_now)
        def check_from_settings():
            try:requested_repo=normalize_repo(repo.text()) or OFFICIAL_REPOSITORY
            except (ValueError,AttributeError):self.message('error',t('repo_invalid'),parent=d);return
            self.check_updates(parent=d,repo=requested_repo,check_button=check_now)
        check_now.clicked.connect(check_from_settings)
        reset_triggered=False
        def reset():
            nonlocal pending,reset_triggered
            if not self.message('reset',t('reset_confirm'),True,d):return
            reset_triggered=True
            pending=settings.fresh(); theme.setCurrentIndex(0); lang.setCurrentIndex(0); size_unit.setCurrentIndex(0);repo.setText(pending['update_repo']);update_auto.setChecked(pending['update_auto'])
            for k,c in checks.items(): c.setChecked(pending[k])
            for k,e in keys.items(): e.setText(pending['hotkeys'][k])
        def commit():
            pending['theme']=['system','light','dark'][theme.currentIndex()]; pending['language']=list(LANGUAGES)[lang.currentIndex()]; pending['size_unit']=SIZE_UNITS[size_unit.currentIndex()]
            try:pending['update_repo']=normalize_repo(repo.text()) or OFFICIAL_REPOSITORY
            except (ValueError,AttributeError):self.message('error',t('repo_invalid'),parent=d);return
            pending['update_auto']=update_auto.isChecked()
            pending.update({k:c.isChecked() for k,c in checks.items()}); mapping={k:e.text().strip() for k,e in keys.items()}
            try:self.configure_hotkeys(mapping)
            except HotkeyError as exc: self.message('error',t(exc.kind,key=exc.key),parent=d); return
            pending['hotkeys']=mapping
            if not reset_triggered:pending['history']=copy.deepcopy(self.cfg['history'])
            try:
                self.apply_autostart(pending['autostart']); self.apply_context(pending); settings.save(pending)
            except OSError as exc:
                try:self.configure_hotkeys(self.cfg['hotkeys']); self.apply_autostart(self.cfg['autostart']); self.apply_context(self.cfg)
                except (OSError,HotkeyError):pass
                self.message('error',t('save_failed',detail=exc),parent=d); return
            self.cfg=pending; d.accept()
        buttons=QHBoxLayout(); v.addLayout(buttons); button(buttons,t('reset'),reset); buttons.addStretch(); button(buttons,t('save'),commit); button(buttons,t('cancel'),d.reject)
        if d.exec():
            self.reload_presentation()
    def reload_presentation(self):
        self.t=Translator(self.cfg['language'])
        self.session.options=self.tab_options()
        for session in self.sessions:session.model.set_presentation(self.t,self.cfg['size_unit'])
        self.load_qt_language(); self.build(); self.apply_appearance()
    def apply_context(self,cfg):
        set_context_menu(cfg['context_menu'],Translator(cfg['language'])('open_with'),BASE/'assets/logo.ico',Path(__file__).resolve())
    def apply_autostart(self,enabled):
        if sys.platform!='win32': return
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run',0,winreg.KEY_SET_VALUE) as k:
            if enabled: winreg.SetValueEx(k,'Shadows way',0,winreg.REG_SZ,'"'+sys.executable+'"'+(' "'+str(Path(__file__).resolve())+'"' if not getattr(sys,'frozen',False) else ''))
            else:
                try: winreg.DeleteValue(k,'Shadows way')
                except FileNotFoundError:pass
    def system_dark(self):
        if sys.platform=='win32':
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as k: return not bool(winreg.QueryValueEx(k,'AppsUseLightTheme')[0])
            except OSError:pass
        return QApplication.instance().style().standardPalette().color(QPalette.Window).lightness()<128
    def apply_theme(self):
        mode=self.cfg['theme']; dark=mode=='dark' or (mode=='system' and self.system_dark())
        app=QApplication.instance()
        # A system palette change can reset colors even when the preference is fixed.
        if (mode,dark,app.palette().cacheKey())==self._theme_state:return
        p=app.style().standardPalette()
        colors = {
            QPalette.Window: ('#f5f6f8','#202124'),
            QPalette.WindowText: ('#202124','#eeeeee'),
            QPalette.Base: ('#ffffff','#292b30'),
            QPalette.AlternateBase: ('#edf1f6','#34363c'),
            QPalette.Text: ('#202124','#eeeeee'),
            QPalette.Button: ('#f0f2f5','#34363c'),
            QPalette.ButtonText: ('#202124','#eeeeee'),
            QPalette.Highlight: ('#2463a9','#4169a1'),
            QPalette.HighlightedText: ('#ffffff','#ffffff'),
            QPalette.ToolTipBase: ('#fffbea','#353535'),
            QPalette.ToolTipText: ('#202124','#ffffff'),
            QPalette.PlaceholderText: ('#646b74','#adb2ba'),
            QPalette.Link: ('#155ba4','#91c4ff'),
            QPalette.Light: ('#ffffff','#555962'),
            QPalette.Midlight: ('#e4e7ec','#454851'),
            QPalette.Mid: ('#b8bec7','#41444c'),
            QPalette.Dark: ('#898e96','#191b20'),
            QPalette.Shadow: ('#51565e','#101114'),
        }
        for role,pair in colors.items():
            p.setColor(role,QColor(pair[int(dark)]))
        for role in (QPalette.Text,QPalette.WindowText,QPalette.ButtonText):
            p.setColor(QPalette.Disabled,role,QColor('#939393' if dark else '#777c84'))
        app.setPalette(p)
        self._theme_state=(mode,dark,app.palette().cacheKey())
    def apply_appearance(self):
        self._theme_state=None; self.apply_theme(); self.setWindowFlag(Qt.WindowStaysOnTopHint,self.cfg['top']); self.update_mini(); self.show()
    def update_mini(self):
        mini=self.cfg['mini']; self.details.setVisible(not mini); self.search_bar.setVisible(True);self.columns_btn.setVisible(not mini);self.tools_btn.setVisible(not mini); self.table.setVisible(not mini); self.mini_hint.setVisible(mini); self.exportbtn.setVisible(not mini)
        if mini: self.table.clearSelection(); self.resize(760,210)
        else:self.resize(self.full_size)
    def toggle_mini(self):
        self.capture()
        if not self.cfg['mini']: self.full_size=self.size()
        self.cfg['mini']=not self.cfg['mini']; self.save(); self.build()
    def show_mini(self):
        if not self.cfg['mini']: self.toggle_mini()
        self.restore_window()
    def restore_window(self): self.showNormal(); self.raise_(); self.activateWindow()
    def quick_action(self): self.restore_window(); self.start()
    def about(self): self.message('about','Shadows way '+VERSION+'\n\n'+self.t('about_text')+'\n\n© Shadows Captains\n\n'+self.t('third_party_notice'))
    def closeEvent(self,e):
        self.capture(); self.save()
        if self.cfg['tray'] and QSystemTrayIcon.isSystemTrayAvailable(): e.ignore(); self.hide()
        else: e.accept(); self.quit()
    def quit(self):
        self.capture(); self.save(); self.cleanup(); QApplication.quit()
    def cleanup(self):
        for session in self.sessions:session.close()
        self.registry.clear(); self.tray.hide()

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--folder'); args,qt_args=parser.parse_known_args()
    app=QApplication([sys.argv[0]]+qt_args); app.setStyle('Fusion'); app.setQuitOnLastWindowClosed(False)
    w=Window(); w.show()
    if args.folder and os.path.isdir(args.folder):
        w.path.setText(os.path.abspath(args.folder)); QTimer.singleShot(0,w.start)
    sys.exit(app.exec())
