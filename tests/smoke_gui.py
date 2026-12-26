import os,sys,tempfile,time,types
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6 import QtCore, QtWidgets, QtTest, QtGui
sys.path.insert(0,str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import settings
from main import Window, Translator
app=QtWidgets.QApplication([]); app.setStyle('Fusion'); app.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory() as temp:
    from pathlib import Path
    settings.PATH=Path(temp)/'cfg.json'; root=Path(temp)/'data'; root.mkdir(); (root/'A.JPG').touch(); (root/'without_extension').touch()
    # The offscreen test must not compete with shortcuts registered by other apps.
    cfg=settings.fresh(); cfg['hotkeys']={key:'' for key in cfg['hotkeys']}; settings.save(cfg)
    with (root/'A.JPG').open('wb') as f: f.truncate(2000000)
    with (root/'without_extension').open('wb') as f: f.truncate(10000000)
    w=Window(); w.show(); app.processEvents()
    # Keep preference tests isolated from the real Windows registry.
    w.apply_autostart=lambda enabled:None
    w.apply_context=lambda cfg:None
    assert w.cfg['update_repo']=='Notchcrus/Shadows-way'
    assert not w.windowIcon().isNull() and not app.windowIcon().isNull()
    assert not w.tray.icon().isNull()
    def inspect_about():
        box=app.activeModalWidget()
        assert isinstance(box,QtWidgets.QMessageBox) and not box.iconPixmap().isNull()
        assert 'LGPLv3' in box.text()
        box.buttons()[0].click()
    QtCore.QTimer.singleShot(100,inspect_about); w.about()
    w.path.setText(str(root)); w.start()
    end=time.monotonic()+5
    while w.active and time.monotonic()<end: app.processEvents(); time.sleep(.015)
    assert len(w.model.rows)==2
    # 1.2.1: changing visible columns must not require a new scan.
    from copy import deepcopy
    saved_columns=deepcopy(w.cfg['columns'])
    w.cfg['columns']={'order':list(range(7)), 'hidden':[5,6], 'widths':[70]*5+[1700,1700]}
    w.apply_columns(); app.processEvents()
    assert w.table.horizontalScrollBar().maximum()==0
    w.cfg['columns']['hidden']=[]
    w.apply_columns(); app.processEvents()
    bar=w.table.horizontalScrollBar()
    assert bar.isVisible() and bar.maximum()>0
    bar.setValue(bar.maximum()); app.processEvents()
    assert w.table.columnViewportPosition(6)<w.table.viewport().width()
    w.cfg['columns']=saved_columns; w.apply_columns(); app.processEvents()
    assert not w.table.wordWrap() and w.table.textElideMode()==QtCore.Qt.ElideMiddle
    w.table.setColumnWidth(1,160); app.processEvents()
    assert w.proxy.index(0,1).data(QtCore.Qt.ToolTipRole)==w.rows_in_order()[0][1]
    assert w.table.columnWidth(1)==160
    w.cfg['columns']=deepcopy(settings.fresh()['columns']); w.apply_columns()
    # Exercise actual preference saving against an opposite system preference.
    def choose_theme(index):
        dialog=app.activeModalWidget()
        dialog.findChild(QtWidgets.QComboBox,'themeCombo').setCurrentIndex(index)
        next(b for b in dialog.findChildren(QtWidgets.QPushButton) if b.text()==w.t('save')).click()
    def verify_theme(dark):
        # Qt can deliver ApplicationPaletteChange after setPalette() returns.
        # Pump events while waiting, and fail with actual colors on timeout.
        deadline=time.monotonic()+1.5
        while True:
            app.processEvents()
            colors={name:obj.palette().color(QtGui.QPalette.Base)
                    for name,obj in [('app',app),('table',w.table),('viewport',w.table.viewport())]}
            if all((c.lightness()<128 if dark else c.lightness()>128) for c in colors.values()):
                return
            if time.monotonic()>=deadline:
                actual={name:c.name() for name,c in colors.items()}
                raise AssertionError(f"theme={w.cfg['theme']}, expected dark={dark}, Base={actual}")
            QtTest.QTest.qWait(15)

    for choice,system,expected in [(1,True,False),(2,False,True),(0,True,True)]:
        w.system_dark=lambda:system
        QtCore.QTimer.singleShot(50,lambda:choose_theme(choice))
        w.preferences(); app.processEvents()
        assert settings.load()['theme']==['system','light','dark'][choice]
        verify_theme(expected)
        assert len(w.model.rows)==2
    w.system_dark=lambda:False
    w.apply_theme()
    verify_theme(False)
    w.system_dark=lambda:True
    w.apply_theme()
    verify_theme(True)
    del w.system_dark
    w.apply_theme()
    # Change the real settings dialog and verify existing results, numeric sorting, and persistence.
    old_rows=list(w.model.rows)
    def change_unit(index,save=True):
        dialog=app.activeModalWidget()
        assert dialog is not None
        field=dialog.findChild(QtWidgets.QComboBox,'sizeUnitCombo')
        assert field is not None
        field.setCurrentIndex(index)
        for b in dialog.findChildren(QtWidgets.QPushButton):
            if b.text()==w.t('save' if save else 'cancel'):
                b.click(); return
        raise AssertionError('settings button not found')
    QtCore.QTimer.singleShot(100,lambda:change_unit(2)); w.preferences()
    assert w.cfg['size_unit']=='mb' and settings.load()['size_unit']=='mb'
    assert w.model.rows==old_rows and not w.active
    assert w.model.headerData(3,QtCore.Qt.Horizontal)==w.t('size_mb')
    w.proxy.sort(3,QtCore.Qt.AscendingOrder)
    assert [w.proxy.index(i,3).data(QtCore.Qt.DisplayRole) for i in range(2)]==['2,00','10,00']
    assert [w.proxy.index(i,3).data(QtCore.Qt.UserRole) for i in range(2)]==[2000000,10000000]
    assert [row[3] for row in w.rows_in_order()]==[2000000,10000000]
    QtCore.QTimer.singleShot(100,lambda:change_unit(3,False)); w.preferences()
    assert w.cfg['size_unit']=='mb' and settings.load()['size_unit']=='mb'
    w.copy(); assert set(app.clipboard().text().splitlines())=={'A.JPG','without_extension'}
    w.table.selectRow(0); w.table.setFocus(); app.processEvents(); app.clipboard().setText('sentinel'); QtTest.QTest.keyClick(w.table,QtCore.Qt.Key_C,QtCore.Qt.ControlModifier); app.processEvents(); assert len(app.clipboard().text().splitlines())==1 and app.clipboard().text()!='sentinel',app.clipboard().text()
    w.copy_mode.setCurrentIndex(1); w.copy(); assert str(root) in app.clipboard().text()
    for lang in ('uk','en','fr','de','zh','hi','es','ja','ru'):
        w.capture(); w.cfg['language']=lang; w.t=Translator(lang); w.model.tr=w.t; w.build(); app.processEvents()
        assert w.startbtn.text()==w.t('start')
        assert w.model.headerData(0,QtCore.Qt.Horizontal)==w.t('name')
        assert len(w.model.rows)==2
    w.toggle_mini(); app.processEvents(); assert not w.table.isVisible() and w.mini_hint.isVisible(); w.copy(); assert len(app.clipboard().text().splitlines())==2
    w.toggle_mini(); app.processEvents(); assert w.table.isVisible()
    w.cfg['presets']['Test']={'depth':0,'mode':2,'custom':'jpg','name_filter':'A','selected':[]}; w.refresh_presets(); w.apply_preset(1); assert w.ext.text()=='jpg' and w.depth.value()==0
    w.start()
    end=time.monotonic()+5
    while w.active and time.monotonic()<end: app.processEvents(); time.sleep(.015)
    assert len(w.model.rows)==1
    def dismiss():
        modal=app.activeModalWidget()
        if modal: modal.reject()
    QtCore.QTimer.singleShot(100,dismiss); w.preferences()
    QtCore.QTimer.singleShot(100,dismiss); w.formats()
    # Exercise the new dialogs and check actual changes only in a temporary folder.
    def clicked(dialog,key):
        for b in dialog.findChildren(QtWidgets.QPushButton):
            if b.text()==w.t(key): b.click(); return
        raise AssertionError(key)
    def advanced_save():
        d=app.activeModalWidget();d.findChild(QtWidgets.QLineEdit,'min_mb').setText('1');clicked(d,'save')
    QtCore.QTimer.singleShot(100,advanced_save);w.advanced_dialog();assert w.cfg['advanced']['min_mb']=='1'
    w.cfg['advanced']=dict(settings.FILTER_DEFAULT);w.update_advanced_label()
    # Two equal-content files in the current results.
    (root/'A_copy.jpg').write_bytes((root/'A.JPG').read_bytes())
    w.start()
    end=time.monotonic()+5
    while w.active and time.monotonic()<end: app.processEvents();time.sleep(.015)
    assert len(w.model.rows)==2
    # Duplicate result display uses the same units as the main table, while exports use exact bytes.
    from tools_ui import ResultModel
    for unit,expected in [('bytes',2000000),('kb','2000,00'),('mb','2,00'),('gb','<0,01')]:
        model=ResultModel([w.t('size')],[(2000000,)],size_column=0,size_unit=unit,translator=w.t)
        assert model.headerData(0,QtCore.Qt.Horizontal)==w.t.size_header(unit)
        assert model.index(0,0).data()==expected
        assert model.index(0,0).data(QtCore.Qt.UserRole)==2000000
        assert model.headers==[w.t('size')] and model.rows==[(2000000,)]
    def run_results(key,expected,prepare=lambda d:None):
        verified=[]
        def start():
            d=app.activeModalWidget();prepare(d);clicked(d,key)
            deadline=time.monotonic()+5
            def check():
                table=d.findChild(QtWidgets.QTableView)
                if table.model().rowCount()==expected:
                    if key=='duplicates':
                        assert not table.wordWrap()
                        assert table.textElideMode()==QtCore.Qt.ElideMiddle
                        assert table.model().headerData(3,QtCore.Qt.Horizontal)==w.t('size_mb')
                        assert table.model().index(0,3).data()=='2,00'
                        assert table.model().index(0,3).data(QtCore.Qt.UserRole)==2000000
                        assert table.model().headers[3]==w.t('size')
                        path=table.model().index(0,2)
                        original=path.data(QtCore.Qt.DisplayRole)
                        for width in (90,320,580):
                            table.setColumnWidth(2,width); app.processEvents()
                            assert table.columnWidth(2)==width
                            assert path.data(QtCore.Qt.DisplayRole)==original
                            assert path.data(QtCore.Qt.ToolTipRole)==original
                    verified.append(True);d.reject()
                elif time.monotonic()>deadline:d.reject()
                else:QtCore.QTimer.singleShot(30,check)
            QtCore.QTimer.singleShot(30,check)
        QtCore.QTimer.singleShot(100,start)
        return verified
    verified=run_results('duplicates',2);w.duplicate_dialog();assert verified
    # Duplicate progress and confirmed rows are visible while later files are still hashing.
    from unittest.mock import patch
    live_rows=[(name,name,'',10,'') for name in ('a','b','c','d')]
    live_seen=[];live_completed=[]
    def slow_digest(path,stop):
        if path=='c':time.sleep(.4)
        return 'first' if path in ('a','b') else 'second'
    def start_live():
        d=app.activeModalWidget();clicked(d,'duplicates');deadline=time.monotonic()+5
        def check_live():
            table=d.findChild(QtWidgets.QTableView);bar=d.findChild(QtWidgets.QProgressBar,'duplicateProgress')
            status=d.findChild(QtWidgets.QLabel,'duplicateStatus');go=next(b for b in d.findChildren(QtWidgets.QPushButton) if b.text()==w.t('duplicates'))
            if table.model().rowCount()==2 and not go.isEnabled() and bar.value()==2:
                assert bar.maximum()==4 and bar.value()==2
                assert status.text()==w.t('duplicates_progress',checked=2,total=4,found=2,errors=0)
                assert table.model().headerData(3,QtCore.Qt.Horizontal)==w.t('size_mb')
                assert table.model().index(0,3).data()=='<0,01'
                live_seen.append(True)
            if go.isEnabled():
                assert table.model().rowCount()==4 and bar.value()==4
                live_completed.append(True);d.reject()
            elif time.monotonic()>deadline:d.reject()
            else:QtCore.QTimer.singleShot(30,check_live)
        QtCore.QTimer.singleShot(30,check_live)
    with patch.object(w,'rows_in_order',return_value=live_rows),patch('file_tools.digest',side_effect=slow_digest):
        QtCore.QTimer.singleShot(50,start_live);w.duplicate_dialog()
    assert live_seen and live_completed
    verified=run_results('compare',3,lambda d:d.findChild(QtWidgets.QLineEdit,'compare_b').setText(str(root)));w.compare_dialog();assert verified
    w.table.selectRow(0)
    original=w.rows_in_order(True)[0][1]
    def rename_preview():
        d=app.activeModalWidget();d.findChild(QtWidgets.QLineEdit,'prefix').setText('renamed_');clicked(d,'preview')
        assert d.findChild(QtWidgets.QTableView).model().rowCount()==1
        def yes():
            message=app.activeModalWidget()
            for b in message.findChildren(QtWidgets.QPushButton):
                if b.text()==w.t('yes'):b.click();return
        def okay():
            message=app.activeModalWidget()
            if isinstance(message,QtWidgets.QMessageBox):
                for b in message.findChildren(QtWidgets.QPushButton):
                    if b.text()==w.t('ok'):b.click();return
        QtCore.QTimer.singleShot(100,yes);QtCore.QTimer.singleShot(250,okay);clicked(d,'apply_rename')
    QtCore.QTimer.singleShot(100,rename_preview);w.rename_dialog()
    assert not Path(original).exists() and Path(original).with_name('renamed_'+Path(original).name).exists()
    assert len(w.cfg['history'])>=3
    QtCore.QTimer.singleShot(100,dismiss);w.history_dialog()
    # Undo is persistent, with a second confirmation and real changes in temporary files.
    def undo_click():
        d=app.activeModalWidget(); assert d.findChild(QtWidgets.QTableView).model().rowCount()==1
        def answer(key):
            modal=app.activeModalWidget()
            if isinstance(modal,QtWidgets.QMessageBox):clicked(modal,key)
        QtCore.QTimer.singleShot(100,lambda:answer('yes'));QtCore.QTimer.singleShot(250,lambda:answer('ok'))
        clicked(d,'undo_rename')
    QtCore.QTimer.singleShot(100,undo_click);w.undo_dialog()
    assert Path(original).exists() and not Path(original).with_name('renamed_'+Path(original).name).exists()
    # Search the already scanned list; no disk scan or model reset.
    before=list(w.model.rows);w.result_search.setText('A_copy');assert w.proxy.rowCount()==1 and w.model.rows==before
    assert w.rows_in_order()[0][0]=='A_copy.jpg'
    w.table.clearSelection();w.copy_mode.setCurrentIndex(0);w.copy();assert app.clipboard().text()=='A_copy.jpg'
    w.result_search.clear();assert w.proxy.rowCount()==2
    # Change and persist actual column visibility/order; test selection when first column is hidden.
    w.cfg['columns']={'order':[6,5,1,0,2,3,4],'hidden':[0],'widths':[120]*7};w.apply_columns();w.save()
    assert w.table.isColumnHidden(0) and not w.table.isColumnHidden(5)
    assert w.table.horizontalHeader().logicalIndex(0)==6
    assert settings.load()['columns']['order'][0]==6
    w.table.selectRow(0);assert len(w.selected_paths())==1
    w.cfg['columns']=settings.fresh()['columns'];w.apply_columns()
    # Independent tab: start a scan in first, switch immediately, start a second.
    w.start();first=w.session;root2=Path(temp)/'second';root2.mkdir();(root2/'B.txt').touch()
    w.new_tab();assert len(w.sessions)==2 and w.session is not first
    w.path.setText(str(root2));w.mode.setCurrentIndex(0);w.name.clear();w.depth.setValue(-1);w.start();second=w.session
    end=time.monotonic()+5
    while w.any_scan() and time.monotonic()<end:app.processEvents();time.sleep(.015)
    assert [r[0] for r in second.model.rows]==['B.txt']
    assert set(r[0] for r in first.model.rows)=={'A.JPG','A_copy.jpg'}
    w.switch_tab(0);assert w.path.text()==str(root) and w.model is first.model
    w.result_search.setText('A_copy');w.switch_tab(1);assert w.result_search.text()=='' and w.model is second.model
    # Background automatic rescan detects creation and deletion, without adding to history.
    history_count=len(w.cfg['history']);w.auto_check.setChecked(True);(root2/'C.txt').touch();(root2/'B.txt').unlink()
    second.next_refresh=0;w.auto_tick()
    end=time.monotonic()+5
    while second.active and time.monotonic()<end:app.processEvents();time.sleep(.015)
    assert [r[0] for r in second.model.rows]==['C.txt'];assert len(w.cfg['history'])==history_count
    w.auto_check.setChecked(False);w.switch_tab(0);assert w.result_search.text()=='A_copy' and w.proxy.rowCount()==1
    w.close_tab(1);assert len(w.sessions)==1 and w.model is first.model
    # Repository settings are saved but no live network request is made.
    def set_repo():
        d=app.activeModalWidget();d.findChild(QtWidgets.QLineEdit,'updateRepo').setText('https://github.com/Test/Repo');clicked(d,'save')
    QtCore.QTimer.singleShot(100,set_repo);w.preferences();assert w.cfg['update_repo']=='Test/Repo'
    # The Updates tab checks the entered repository while Settings remains open.
    checked_repos=[]; settings_check_completed=[]
    def no_new_release(repo):
        checked_repos.append(repo);return {'newer':False}
    def check_from_settings():
        d=app.activeModalWidget();d.findChild(QtWidgets.QLineEdit,'updateRepo').setText('https://github.com/Example/Repo')
        tabs=d.findChild(QtWidgets.QTabWidget);tabs.setCurrentIndex(next(i for i in range(tabs.count()) if tabs.tabText(i)==w.t('updates')))
        check=d.findChild(QtWidgets.QPushButton,'checkUpdatesButton');check.click()
        assert not check.isEnabled()
        deadline=time.monotonic()+5
        def await_result():
            modal=app.activeModalWidget()
            if isinstance(modal,QtWidgets.QMessageBox):
                assert modal.parentWidget() is d and check.isEnabled()
                assert modal.text()==w.t('up_to_date',version=__import__('features12').VERSION)
                settings_check_completed.append(True);clicked(modal,'ok');clicked(d,'cancel')
            elif time.monotonic()>deadline:d.reject()
            else:QtCore.QTimer.singleShot(30,await_result)
        QtCore.QTimer.singleShot(30,await_result)
    with patch('main.check_release',side_effect=no_new_release):
        QtCore.QTimer.singleShot(50,check_from_settings);w.preferences()
    assert checked_repos==['Example/Repo'] and settings_check_completed and w.cfg['update_repo']=='Test/Repo'
    # Update notification downloads the selected package within the program.
    from unittest.mock import patch
    downloaded=Path(temp)/'Shadows_way_1.3_Portable.zip'; downloaded.write_bytes(b'test package')
    calls=[]; completed=[]
    def mock_download(result,portable,destination,progress,cancel):
        calls.append((result['tag'],portable)); progress(1,2); progress(2,2); return downloaded
    def click_update():
        clicked(app.activeModalWidget(),'download_update')
    def close_download():
        modal=app.activeModalWidget()
        if isinstance(modal,QtWidgets.QMessageBox) and str(downloaded) in modal.text():
            completed.append(True); clicked(modal,'close')
        elif time.monotonic()<end: QtCore.QTimer.singleShot(30,close_download)
    with patch('main.download_release',mock_download):
        w.update_queue.put((w.cfg['update_repo'],False,{'newer':True,'tag':'v1.3','notes':'Test release'},None))
        QtCore.QTimer.singleShot(50,click_update); w.poll_update()
        end=time.monotonic()+5; QtCore.QTimer.singleShot(30,close_download)
        while not completed and time.monotonic()<end:app.processEvents();time.sleep(.015)
        assert calls==[('v1.3',True)] and completed and not w.update_busy
    w.cleanup(); w.hide(); app.processEvents()
print('PySide6 GUI smoke test passed')
