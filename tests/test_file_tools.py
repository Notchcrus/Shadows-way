import copy, tempfile, unittest, threading, os
from pathlib import Path
from unittest.mock import patch
from file_tools import (validate_filters,matches,copy_values,compare_folders,find_duplicates,
                        rename_plan,execute_rename,ToolError,valid_filename)
from scanner import scan
import settings, windows_integration as wi
class FileToolsTests(unittest.TestCase):
    def test_advanced_filters(self):
        row=('x','/x','2024-02-01 00:00:00',2000000,'2024-03-15 12:00:00')
        self.assertTrue(matches(row,validate_filters({'min_mb':'1,5','max_mb':'2','date_from':'2024-03-15','date_to':'2024-03-15'})))
        self.assertFalse(matches(row,validate_filters({'max_mb':'1.99'})))
        self.assertTrue(matches(row,validate_filters({'date_to':'2024-02-01','date_field':'created'})))
        for bad in ({'min_mb':'3','max_mb':'1'},{'date_from':'2024-02-30'},{'min_mb':'NaN'},{'min_mb':'-1'},{'date_from':'2025-01-01','date_to':'2024-01-01'}):
            with self.assertRaises(ToolError):validate_filters(bad)
    def test_copy_modes(self):
        rows=[('a.tar.gz','/root/sub/a.tar.gz'),('a.tar.gz','/root/a.tar.gz'),('README','/root/README')]
        self.assertEqual(copy_values(rows,0,'/root'),['a.tar.gz','a.tar.gz','README'])
        self.assertEqual(copy_values(rows,1,'/root'),[r[1] for r in rows])
        self.assertEqual(copy_values(rows,2,'/root'),['a.tar','a.tar','README'])
        self.assertEqual([x.replace(os.sep,'/') for x in copy_values(rows,3,'/root')],['sub/a.tar.gz','a.tar.gz','README'])
        self.assertEqual(copy_values(rows,4,'/root'),['gz','gz',''])
        self.assertEqual(copy_values(rows,5,'/root'),['a.tar.gz','README'])
    def test_compare_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp,'a');b=Path(tmp,'b');a.mkdir();b.mkdir()
            for p,data in [(a/'same',b'12'),(b/'same',b'12'),(a/'diff',b'12'),(b/'diff',b'34'),(a/'only_a',b'1'),(b/'only_b',b'2')]:p.write_bytes(data)
            result={r[0]:r[1] for r in compare_folders(a,b,hash_content=True)}
            self.assertEqual(result,{'same':'same_content','diff':'different','only_a':'only_a','only_b':'only_b'})
            self.assertEqual({r[0]:r[1] for r in compare_folders(a,b)}['diff'],'same_size')
            (a/'nested').mkdir();(a/'nested'/'same').write_bytes(b'12')
            self.assertEqual({r[0]:r[1] for r in compare_folders(a,b,by_name=True)}['same'],'multiple_matches')
            rows=list(scan(a));groups=find_duplicates(rows); self.assertEqual(sorted(map(len,groups)),[3])
            self.assertEqual(sorted(map(len,find_duplicates(rows,'name'))),[2])
            stop=threading.Event();stop.set();self.assertEqual(find_duplicates(rows,stop=stop),[])
    def test_duplicate_progress_and_partial_results(self):
        rows=[(name,name,'',10 if name!='unique' else 99,'') for name in ('a','b','c','d','unique')]
        hashes={'a':'same','b':'same','c':'other','d':'same'}
        events=[]
        def progress(phase,checked,total,found):events.append((phase,checked,total,list(found)))
        with patch('file_tools.digest',side_effect=lambda name,stop:hashes[name]) as digest:
            groups=find_duplicates(rows,progress=progress)
            self.assertEqual(digest.call_count,4)
        self.assertEqual(groups,[[rows[0],rows[1],rows[3]]])
        checking=[event for event in events if event[0]=='check']
        self.assertEqual(checking[0][1:3],(0,5))
        self.assertEqual(checking[-1][1:3],(5,5))
        self.assertEqual(checking[2][3],[(1,rows[0]),(1,rows[1])])
        self.assertEqual(checking[4][3],[(1,rows[3])])
        stop=threading.Event();events.clear()
        def cancel_after_match(phase,checked,total,found):
            progress(phase,checked,total,found)
            if found:stop.set()
        with patch('file_tools.digest',side_effect=lambda name,stop:hashes[name]):
            groups=find_duplicates(rows,stop=stop,progress=cancel_after_match)
        self.assertEqual(groups,[[rows[0],rows[1]]])
        self.assertEqual(events[-1][1:3],(2,5))
        for mode in ('name','size'):
            events.clear(); identical=[('same',str(i),'',10,'') for i in range(3)]
            self.assertEqual(find_duplicates(identical,mode,progress=progress),[identical])
            self.assertEqual(events[-1][1:3],(3,3))
            self.assertEqual(events[-1][3],[(1,row) for row in identical])
    def test_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp,'old.jpg'); b=Path(tmp,'old.png');a.write_text('a');b.write_text('b')
            plan=rename_plan([a,b],'old','new',prefix='p_',number=True,start=3)
            self.assertEqual([Path(x[1]).name for x in plan],['p_new3.jpg','p_new4.png'])
            moved=execute_rename(plan);self.assertEqual(Path(moved[str(a)]).read_text(),'a');self.assertFalse(a.exists())
            c=Path(tmp,'x.txt');c.write_text('x');(Path(tmp,'taken_x.txt')).write_text('keep')
            with self.assertRaises(ToolError):rename_plan([c],prefix='taken_')
            plan=rename_plan([c],prefix='z_');c.write_text('changed')
            with self.assertRaises(ToolError):execute_rename(plan)
            self.assertEqual(c.read_text(),'changed')
            for bad in ('CON.txt','../test','bad:xx','bad.',''):
                self.assertFalse(valid_filename(bad))
    def test_rename_rollback(self):
        import file_tools
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp,'a.txt');b=Path(tmp,'b.txt');a.write_text('first');b.write_text('second')
            plan=rename_plan([a,b],prefix='new_')
            move=file_tools._move_no_overwrite; calls=[0]
            def fail_second(src,dst):
                calls[0]+=1
                if calls[0]==2:raise OSError('simulated failure')
                move(src,dst)
            with patch('file_tools._move_no_overwrite',side_effect=fail_second):
                with self.assertRaises(ToolError) as e:execute_rename(plan)
            self.assertEqual(e.exception.key,'rename_failed');self.assertEqual(a.read_text(),'first');self.assertEqual(b.read_text(),'second');self.assertFalse(Path(tmp,'new_a.txt').exists())
    def test_backup_and_migration(self):
        cfg=settings.fresh();cfg['history']=[{'folder':'private'}];cfg['autostart']=True;cfg['context_menu']=True;cfg['language']='ja';cfg['presets']={'photos':settings.clean_preset({'mode':2,'custom':'jpg','advanced':{'min_mb':'1'}})}
        backup=settings.backup_data(cfg);self.assertNotIn('history',backup['settings'])
        original=settings.fresh();merged=settings.merge_backup(original,backup)
        self.assertEqual(merged['language'],'ja');self.assertEqual(merged['presets']['photos']['advanced']['min_mb'],'1');self.assertFalse(merged['autostart']);self.assertFalse(merged['context_menu'])
        with self.assertRaises(ValueError):settings.merge_backup(original,{'version':999})
    def test_context_menu_registry_mock(self):
        class Key:
            def __init__(self,path):self.path=path
            def __enter__(self):return self
            def __exit__(self,*args):pass
        class Registry:
            HKEY_CURRENT_USER=1;KEY_SET_VALUE=2;REG_SZ=3
            def __init__(self):self.data={}
            def CreateKeyEx(self,h,path,*args): self.data.setdefault(path,{});return Key(path)
            def SetValueEx(self,k,name,_,typ,val):self.data[k.path][name]=val
            def DeleteKey(self,h,path):
                if path not in self.data:raise FileNotFoundError(path)
                del self.data[path]
        reg=Registry();wi.set_context_menu(True,'Scan','icon.ico','main.py',reg)
        self.assertEqual(len(reg.data),4)
        self.assertIn('--folder "%1/."',reg.data[wi.ROOTS[0]+r'\command'][''])
        self.assertIn('--folder "%V/."',reg.data[wi.ROOTS[1]+r'\command'][''])
        wi.set_context_menu(False,'Scan','','',reg);self.assertEqual(reg.data,{})
if __name__=='__main__':unittest.main()
