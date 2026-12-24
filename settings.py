"""Persistent per-user settings, with migration from the initial archive."""
import os, json, copy, re
from pathlib import Path
from size_display import SIZE_UNITS
from features12 import DEFAULT_COLUMNS, clean_columns, normalize_repo, OFFICIAL_REPOSITORY
from file_tools import COPY_KEYS, FILTER_DEFAULT, validate_filters, ToolError
PATH = Path(os.getenv('APPDATA', str(Path.home()/'.config')))/'Shadows Captains'/'Shadows way'/'settings.json'
LIB = {
 'images':'jpg jpeg jpe jfif png gif bmp webp svg svgz ico tiff tif heic heif raw avif psd xcf dng cr2 cr3 nef arw raf orf rw2 exr hdr tga apng pcx pnm ppm pgm pbm',
 'videos':'mp4 mkv avi mov wmv webm flv mpeg mpg m4v ts mts m2ts 3gp 3g2 vob mxf ogv rm rmvb asf divx',
 'audio':'mp3 wav flac ogg aac m4a wma opus aiff aif mid midi alac ac3 dts amr ape mka au caf',
 'documents':'txt pdf doc docx docm xls xlsx xlsm xlsb ppt pptx pptm odt ods odp rtf csv tsv md epub mobi azw azw3 djvu tex pages numbers key',
 'archives':'zip rar 7z tar gz bz2 xz iso zst cab tgz tbz2 tar.gz tar.bz2 tar.xz lz lzma ar deb rpm',
 'programs':'exe msi msix appx bat cmd com app apk dll sys scr jar msp appxbundle ps1 sh',
 'development':'py pyw js jsx ts tsx html htm css scss cpp c cc h hpp cs java json xml php sql yaml yml sh rs go lua ini toml rb swift kt kts dart pl r vb fs asm cmake xaml sln csproj ipynb log env',
 'games':'pak wad bsp unity3d asset uasset umap sav vpk mod esp esm esl bsa ba2 nsp xci rom nes sfc gba nds',
 'fonts':'ttf otf woff woff2 eot pfb fon',
 'disk':'torrent img bin cue nrg vhd vhdx vmdk vdi dmg qcow2 iso',
 'models':'blend fbx obj stl gltf glb dae 3ds step stp iges igs ply abc usd usda usdc usdz max ma mb skp dwg dxf',
 'data':'db sqlite sqlite3 mdb accdb parquet arrow feather h5 hdf5 nc pkl npy npz jsonl ndjson dat bak',
 'design':'ai eps ps indd idml afdesign afphoto kra ase aseprite cdr fig sketch xd',
 'other':'ics vcf srt ass ssa vtt lrc xmp reg cfg conf lnk url desktop eml msg pst ost'
}
OLD = dict(zip(('Изображения','Видео','Аудио','Документы','Архивы','Программы','Разработка','Игры','Шрифты','Образы','3D'), list(LIB)[:11]))
DEFAULT_HOTKEYS={'show_window':'Ctrl+Shift+S','quick_action':'Ctrl+Shift+F','pause_action':'Ctrl+Shift+P'}
DEFAULT = {'columns':DEFAULT_COLUMNS,'result_query':'','auto_refresh':False,'update_repo':OFFICIAL_REPOSITORY,'update_auto':False,'theme':'system','language':'ru','size_unit':'bytes','context_menu':False,'history':[],'advanced':FILTER_DEFAULT,'tray':False,'top':False,'mini':False,'autostart':False,'library':LIB,'selected':[], 'presets':{},'favorites':[], 'hotkeys':DEFAULT_HOTKEYS,'folder':'','depth':-1,'mode':0,'custom':'','name_filter':'','copy_mode':0}
def fresh(): return copy.deepcopy(DEFAULT)
def extensions(text):
    return sorted({x.casefold().removeprefix('*.').lstrip('.') for x in re.split(r'[\s,;]+',text) if x.strip('.*') and not any(c in x for c in '/\\:|?"<>') and '*' not in x.removeprefix('*.')})
def load():
    d=fresh()
    try:
        raw=json.loads(PATH.read_text(encoding='utf-8'))
        if isinstance(raw,dict): d.update(raw)
    except (OSError,ValueError): pass
    if d['language']=='ua': d['language']='uk'
    if d['language'] not in ('ru','uk','en','fr','de','zh','hi','es','ja'): d['language']='ru'
    if d['theme'] not in ('system','light','dark'): d['theme']='system'
    if d['size_unit'] not in SIZE_UNITS: d['size_unit']='bytes'
    if not isinstance(d['library'],dict): d['library']=copy.deepcopy(LIB)
    d['library']={OLD.get(k,k):v for k,v in d['library'].items() if isinstance(k,str) and isinstance(v,str)}
    for key in ('presets','hotkeys'):
        if not isinstance(d[key],dict): d[key]=copy.deepcopy(DEFAULT[key])
    d['hotkeys']={k:str(d['hotkeys'].get(k,v)) for k,v in DEFAULT_HOTKEYS.items()}
    for key in ('selected','favorites'):
        if not isinstance(d[key],list): d[key]=[]
        d[key]=[x for x in d[key] if isinstance(x,str)]
    for key in ('folder','custom','name_filter'):
        if not isinstance(d[key],str): d[key]=''
    for key,allowed in [('mode',range(3)),('copy_mode',range(len(COPY_KEYS))),('depth',range(-1,100000))]:
        if not isinstance(d[key],int) or d[key] not in allowed: d[key]=DEFAULT[key]
    d['advanced']=clean_advanced(d.get('advanced'))
    if not isinstance(d['history'],list): d['history']=[]
    d['history']=[x for x in d['history'] if isinstance(x,dict) and isinstance(x.get('folder'),str) and isinstance(x.get('preset'),dict)][-100:]
    d['presets']={k:clean_preset(v) for k,v in d['presets'].items() if isinstance(k,str) and isinstance(v,dict)}
    for key in ('tray','top','mini','autostart','context_menu'):
        d[key]=d[key] is True
    clean_12(d)
    return d
def clean_12(d):
    d['columns']=clean_columns(d.get('columns'))
    d['result_query']=d.get('result_query','') if isinstance(d.get('result_query',''),str) else ''
    d['auto_refresh']=d.get('auto_refresh') is True
    d['update_auto']=d.get('update_auto') is True
    try:d['update_repo']=normalize_repo(d.get('update_repo','')) or OFFICIAL_REPOSITORY
    except (ValueError,AttributeError,TypeError):d['update_repo']=OFFICIAL_REPOSITORY
    return d
def clean_advanced(value):
    result=copy.deepcopy(FILTER_DEFAULT)
    if isinstance(value,dict):
        result.update({k:v for k,v in value.items() if k in result and isinstance(v,str)})
    if result['date_field'] not in ('created','modified'):result['date_field']='modified'
    try:validate_filters(result)
    except ToolError:return copy.deepcopy(FILTER_DEFAULT)
    return result
def clean_preset(value):
    result={'depth':-1,'mode':0,'custom':'','name_filter':'','selected':[],'advanced':copy.deepcopy(FILTER_DEFAULT)}
    for k in ('depth','mode'):
        if isinstance(value.get(k),int) and value[k] in (range(-1,100000) if k=='depth' else range(3)):result[k]=value[k]
    for k in ('custom','name_filter'):
        if isinstance(value.get(k),str):result[k]=value[k]
    if isinstance(value.get('selected'),list):result['selected']=[x for x in value['selected'] if isinstance(x,str)]
    result['advanced']=clean_advanced(value.get('advanced'))
    return result
def backup_data(cfg):
    # Export user preferences/presets, but not scan history. Import never changes OS integrations/hotkeys.
    return {'format':'shadows-way-settings','version':1,'settings':{k:copy.deepcopy(v) for k,v in cfg.items() if k!='history'}}
def merge_backup(cfg,data):
    if not isinstance(data,dict) or data.get('format')!='shadows-way-settings' or data.get('version')!=1 or not isinstance(data.get('settings'),dict):raise ValueError('Invalid Shadows way settings backup')
    old=copy.deepcopy(cfg); incoming=data['settings']
    for key in ('theme','language','size_unit','tray','top','mini','folder','depth','mode','custom','name_filter','copy_mode','library','favorites','selected','presets','advanced','columns','result_query','auto_refresh'):
        if key in incoming and type(incoming[key]) is type(DEFAULT[key]):old[key]=copy.deepcopy(incoming[key])
    if old['theme'] not in ('system','light','dark'):old['theme']='system'
    if old['language'] not in ('ru','uk','en','fr','de','zh','hi','es','ja'):old['language']='ru'
    if old['size_unit'] not in SIZE_UNITS:old['size_unit']='bytes'
    for k,allowed in [('mode',range(3)),('copy_mode',range(len(COPY_KEYS))),('depth',range(-1,100000))]:
        if old[k] not in allowed:old[k]=DEFAULT[k]
    old['library']={k:v for k,v in old['library'].items() if isinstance(k,str) and isinstance(v,str)}
    for k in ('favorites','selected'):old[k]=[v for v in old[k] if isinstance(v,str)]
    old['presets']={k:clean_preset(v) for k,v in old['presets'].items() if isinstance(k,str) and isinstance(v,dict)}
    old['advanced']=clean_advanced(old['advanced'])
    return clean_12(old)
def save(d):
    PATH.parent.mkdir(parents=True,exist_ok=True)
    tmp=PATH.with_suffix('.tmp')
    tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(tmp,PATH)
