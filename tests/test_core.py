import copy, json, tempfile, threading, unittest, csv, xml.etree.ElementTree as ET
from pathlib import Path
from string import Formatter
from scanner import scan
from size_display import display_size, SIZE_UNITS
from exporter import export
from i18n import Translator, LANGUAGES
import settings
from hotkeys import parse, validate, Registry, HotkeyError

class CoreTests(unittest.TestCase):
    def test_localization(self):
        base=Translator('ru').messages
        self.assertIn('Ctrl+F',Translator('en')('hotkey_conflict',key='Ctrl+F'))
        for lang in LANGUAGES:
            other=Translator(lang).messages
            self.assertEqual(set(base),set(other))
            for key in base:
                fields=lambda s: {f for _,f,_,_ in Formatter().parse(s) if f}
                self.assertEqual(fields(base[key]),fields(other[key]),(lang,key))
                self.assertTrue(other[key])
    def test_size_display(self):
        self.assertEqual(display_size(1234567,'bytes'),1234567)
        self.assertEqual(display_size(1234567,'mb','ru'),'1,23')
        self.assertEqual(display_size(1234567,'mb','en'),'1.23')
        self.assertEqual(display_size(1000000000,'gb','en'),'1.00')
        self.assertEqual(display_size(1234,'kb','en'),'1.23')
        self.assertEqual(display_size(0,'mb','en'),'0.00')
        self.assertEqual(display_size(1,'mb','en'),'<0.01')
        for lang in LANGUAGES:
            tr=Translator(lang)
            for unit in SIZE_UNITS:
                self.assertTrue(tr('unit_'+unit))
                self.assertTrue(tr.size_header(unit))
            self.assertEqual(tr.headers[3],tr.size_header('bytes'))
    def test_scan(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp); (p/'nested').mkdir(); (p/'nested'/'test.JPG').write_bytes(b'123'); (p/'file.unknown').touch(); (p/'noextension').touch(); (p/'pack.tar.gz').touch()
            self.assertEqual(len(list(scan(p,0))),3)
            self.assertEqual(len(list(scan(p,-1))),4)
            self.assertEqual([r[0] for r in scan(p,-1,['jpg'],'TEST')],['test.JPG'])
            self.assertEqual([r[0] for r in scan(p,-1,['tar.gz'])],['pack.tar.gz'])
            self.assertTrue(all(Path(r[1]).is_absolute() for r in scan(p)))
            stop=threading.Event(); pause=threading.Event(); stop.set()
            self.assertEqual(list(scan(p,pause=pause,stop=stop)),[])
    def test_pause_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            Path(temp,'a').touch(); pause=threading.Event(); stop=threading.Event(); out=[]
            import time
            worker=threading.Thread(target=lambda:out.extend(scan(temp,pause=pause,stop=stop))); worker.start(); time.sleep(.15); self.assertEqual(out,[]); pause.set(); worker.join(2); self.assertEqual(len(out),1)
    def test_exports(self):
        from openpyxl import load_workbook
        rows=[('=1+1.txt','C:/Тест/&файл','2024-01-01',42,'2025-01-01')]
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp); h=Translator('fr').headers
            for ext in ('txt','csv','xlsx','html','json','xml'):
                f=p/('out.'+ext); export(str(f),rows,h); self.assertTrue(f.stat().st_size)
            with (p/'out.csv').open(encoding='utf-8-sig') as f: self.assertEqual(list(csv.reader(f))[1][3],'42')
            self.assertEqual(json.loads((p/'out.json').read_text(encoding='utf-8'))[0][h[0]],rows[0][0])
            self.assertEqual(ET.parse(p/'out.xml').findtext('file/name'),rows[0][0])
            self.assertIn('&amp;', (p/'out.html').read_text(encoding='utf-8'))
            wb=load_workbook(p/'out.xlsx'); self.assertEqual(wb.active['A2'].data_type,'s'); self.assertEqual(wb.active['D2'].value,42); wb.close()
    def test_settings(self):
        old=settings.PATH
        try:
            with tempfile.TemporaryDirectory() as temp:
                settings.PATH=Path(temp)/'nested'/'settings.json'
                cfg=settings.fresh(); cfg['language']='de'; cfg['size_unit']='mb'; cfg['presets']={'test':{'mode':2,'custom':'jpg','depth':0,'name_filter':'','selected':[],'advanced':dict(settings.FILTER_DEFAULT)}}; cfg['favorites']=['test']; cfg['hotkeys']['show_window']='Alt+J'; settings.save(cfg)
                self.assertEqual(settings.load(),cfg); self.assertEqual(settings.fresh()['language'],'ru'); self.assertEqual(settings.fresh()['size_unit'],'bytes')
                cfg.pop('size_unit'); settings.save(cfg); self.assertEqual(settings.load()['size_unit'],'bytes')
                cfg['size_unit']='invalid'; settings.save(cfg); self.assertEqual(settings.load()['size_unit'],'bytes')
                self.assertEqual(settings.extensions('*.JPG; .png, tar.gz, jpg'),['jpg','png','tar.gz'])
        finally:settings.PATH=old
    def test_hotkeys(self):
        self.assertEqual(parse('Ctrl+Shift+S'),(6,83)); self.assertEqual(parse('Win+F24'),(8,135)); self.assertIsNone(parse(''))
        for key in ('S','Ctrl+F12','Ctrl+Alt+Q+W','Ctrl+Ctrl+S'):
            with self.assertRaises(HotkeyError): parse(key)
        with self.assertRaises(HotkeyError):validate({'a':'Ctrl+Shift+S','b':'Shift+Ctrl+S'})
        class Api:
            def __init__(self): self.registered={}
            def RegisterHotKey(self,hwnd,id,mod,vk):
                if vk==ord('X'):return 0
                self.registered[id]=(mod,vk); return 1
            def UnregisterHotKey(self,hwnd,id):self.registered.pop(id,None)
        api=Api(); reg=Registry(api); reg.configure({'a':'Ctrl+Shift+S'})
        with self.assertRaises(HotkeyError):reg.configure({'a':'Ctrl+Shift+X'})
        self.assertEqual(reg.mapping,{'a':'Ctrl+Shift+S'}); self.assertEqual(reg.active,{1:'a'}); reg.clear(); self.assertEqual(api.registered,{})

if __name__=='__main__': unittest.main()
