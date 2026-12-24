import unittest,tempfile,json,os
from pathlib import Path
from features12 import clean_columns,search_row,extra_value,normalize_repo,version_tuple,parse_release,check_release,VERSION,OFFICIAL_REPOSITORY
from undo12 import rename_recorded,load_undo,execute_undo,paths_for
from file_tools import rename_plan,ToolError
import settings

class Features12Tests(unittest.TestCase):
    def test_columns_validation(self):
        result=clean_columns({'order':[6,5,4,3,2,1,0],'hidden':[0,1,2,3,4,5,6],'widths':[100]*7})
        self.assertEqual(result['order'][0],6);self.assertNotIn(0,result['hidden'])
        self.assertEqual(clean_columns({'order':[1,1],'hidden':['bad'],'widths':[0]})['order'],list(range(7)))
    def test_result_search(self):
        row=('FOO.jpg','/root/sub/FOO.jpg','2024-01-01',100,'2024-02-02')
        self.assertTrue(search_row(row,'foo SUB','/root'));self.assertTrue(search_row(row,'2024-02-02 100','/root'))
        self.assertFalse(search_row(row,'missing','/root'));self.assertEqual(extra_value(row,5,'/root'),'jpg')
        self.assertEqual(extra_value(row,6,'/root').replace(os.sep,'/'),'sub/FOO.jpg')
    def test_update_validation(self):
        self.assertEqual(normalize_repo('https://github.com/Owner/shadows-way.git/'),'Owner/shadows-way')
        self.assertEqual(normalize_repo('Owner/Repo'),'Owner/Repo')
        for bad in ('http://github.com/A/B','https://github.com.evil.test/A/B','https://user@github.com/A/B','https://github.com/A/B/releases','https://github.com/A/B?x=1','a/..','https://github.com/A/B#x'):
            with self.assertRaises(ValueError):normalize_repo(bad)
        self.assertGreater(version_tuple('v1.10'),version_tuple('1.2.0'))
        for bad in ('v1.3-beta','version1.2','1.3.0-rc1','1.2.3.4'):
            with self.assertRaises(ValueError):version_tuple(bad)
    def test_release_parse(self):
        data={'tag_name':'v1.10.0','draft':False,'prerelease':False,'body':'Text','html_url':'https://evil.test'}
        result=parse_release(data,'Owner/Repo')
        self.assertTrue(result['newer']);self.assertEqual(result['url'],'https://github.com/Owner/Repo/releases/tag/v1.10.0')
        self.assertFalse(parse_release(dict(data,tag_name='v1.2.0'),'Owner/Repo')['newer'])
        with self.assertRaises(ValueError):parse_release(dict(data,prerelease=True),'Owner/Repo')
        with self.assertRaises(ValueError):parse_release(dict(data,tag_name='v1.3-beta'),'Owner/Repo')
    def test_release_api_mock(self):
        class Response:
            def __init__(self,url):self.url=url
            def __enter__(self):return self
            def __exit__(self,*a):pass
            def geturl(self):return self.url
            def read(self,n):return json.dumps({'tag_name':'1.3','draft':False,'prerelease':False}).encode()
        def opener(request,timeout):
            self.assertEqual(request.full_url,'https://api.github.com/repos/Test/Repo/releases/latest')
            self.assertEqual(timeout,8);self.assertIsNone(request.get_header('Authorization'))
            return Response(request.full_url)
        self.assertTrue(check_release('Test/Repo',opener)['newer'])
        with self.assertRaises(ValueError):check_release('Test/Repo',lambda *a,**k:Response('https://evil.test/foo'))
    def test_undo_persistent(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d,'data','a.txt');path.parent.mkdir();path.write_text('payload');cfg=Path(d,'cfg','settings.json')
            plan=rename_plan([path],prefix='new_');moved,warning=rename_recorded(plan,cfg);self.assertIsNone(warning)
            new=Path(moved[str(path)]);self.assertFalse(path.exists());self.assertEqual(new.read_text(),'payload')
            undo=load_undo(cfg);self.assertEqual(undo[0][0],str(new));self.assertEqual(undo[0][1],str(path))
            result,warning=execute_undo(undo,cfg);self.assertIsNone(warning);self.assertEqual(result[str(new)],str(path))
            self.assertEqual(path.read_text(),'payload');self.assertFalse(new.exists())
            with self.assertRaises(ToolError) as exc:load_undo(cfg)
            self.assertEqual(exc.exception.key,'undo_empty')
    def test_undo_conflict_and_changed_source(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,'a.txt');p.write_text('before');cfg=Path(d,'settings.json')
            moved,_=rename_recorded(rename_plan([p],prefix='new_'),cfg);new=Path(moved[str(p)]);undo=load_undo(cfg)
            p.write_text('do not overwrite')
            with self.assertRaises(ToolError):execute_undo(undo,cfg)
            self.assertEqual(p.read_text(),'do not overwrite');self.assertEqual(new.read_text(),'before')
            p.unlink();new.write_text('changed content')
            with self.assertRaises(ToolError):execute_undo(undo,cfg)
            self.assertFalse(p.exists());self.assertEqual(new.read_text(),'changed content')
    def test_pending_blocks_rename(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,'a');p.write_text('data');cfg=Path(d,'settings.json');record,pending=paths_for(cfg);pending.write_text('{}')
            with self.assertRaises(ToolError) as exc:rename_recorded(rename_plan([p],prefix='new_'),cfg)
            self.assertEqual(exc.exception.key,'undo_pending');self.assertTrue(p.exists())
    def test_new_settings_and_backup(self):
        cfg=settings.fresh();cfg['columns']={'order':list(reversed(range(7))),'hidden':[1],'widths':[100]*7};cfg['update_repo']='Owner/Repo';cfg['auto_refresh']=True
        merged=settings.merge_backup(settings.fresh(),settings.backup_data(cfg))
        self.assertEqual(merged['columns'],cfg['columns']);self.assertTrue(merged['auto_refresh']);self.assertEqual(merged['update_repo'],OFFICIAL_REPOSITORY)
        old=settings.fresh();del old['columns'];del old['auto_refresh'];settings.clean_12(old)
        self.assertEqual(old['columns']['hidden'],[5,6]);self.assertFalse(old['auto_refresh'])

if __name__=='__main__':unittest.main()
