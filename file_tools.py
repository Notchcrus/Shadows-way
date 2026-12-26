"""Independent file operations for Shadows way 1.1.

Search and comparison read only; rename is explicit, same-folder, no overwrite.
"""
import os, stat, hashlib, re
from collections import defaultdict
from datetime import date
from decimal import Decimal, DecimalException
from pathlib import Path
from scanner import scan

COPY_KEYS=('names','paths','names_no_ext','relative_paths','extensions_only','unique_names')
FILTER_DEFAULT={'min_mb':'','max_mb':'','date_from':'','date_to':'','date_field':'modified'}

class ToolError(ValueError):
    def __init__(self,key,detail=''):
        self.key,self.detail=key,str(detail)
        super().__init__(f'{key}: {detail}')

def validate_filters(values):
    try:
        limits=[]
        for k in ('min_mb','max_mb'):
            s=str(values.get(k,'')).strip().replace(',','.')
            n=Decimal(s)*1000000 if s else None
            if n is not None and (not n.is_finite() or n<0): raise ValueError
            limits.append(n)
        dates=[]
        for k in ('date_from','date_to'):
            s=str(values.get(k,'')).strip()
            if s and not re.fullmatch(r'\d{4}-\d{2}-\d{2}',s): raise ValueError
            dates.append(date.fromisoformat(s) if s else None)
        lo,hi=limits; first,last=dates
        if lo is not None and hi is not None and lo>hi: raise ValueError
        if first is not None and last is not None and first>last: raise ValueError
        idx=2 if values.get('date_field')=='created' else 4
        return lo,hi,first,last,idx
    except (ValueError,DecimalException,OverflowError):
        raise ToolError('invalid_filter')

def matches(row, bounds):
    lo,hi,first,last,idx=bounds; size=row[3]
    if lo is not None and size<lo or hi is not None and size>hi: return False
    if first is None and last is None: return True
    d=date.fromisoformat(row[idx][:10])
    return (first is None or d>=first) and (last is None or d<=last)

def copy_values(rows,mode,root):
    values=[]
    for r in rows:
        name,path=r[:2]
        if mode==1: value=path
        elif mode==2: value=Path(name).stem
        elif mode==3:
            try: value=os.path.relpath(path,root) if root else path
            except ValueError:value=path
        elif mode==4: value=Path(name).suffix.lstrip('.')
        else: value=name
        values.append(value)
    if mode==5: values=list(dict.fromkeys(values))
    return values

def canceled(stop):
    return stop is not None and stop.is_set()

def digest(path,stop=None):
    """SHA-256 with a size/mtime check before and after reading."""
    before=os.stat(path,follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode): raise OSError('Not a regular file')
    h=hashlib.sha256()
    with open(path,'rb') as f:
        while True:
            if canceled(stop): return None
            block=f.read(1024*1024)
            if not block:break
            h.update(block)
    after=os.stat(path,follow_symlinks=False)
    if (before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino): raise OSError('File changed during hashing')
    return h.hexdigest()

def compare_folders(a,b,by_name=False,hash_content=False,stop=None,error=lambda e:None):
    """Group by case-insensitive relative path or filename; duplicates are not silently discarded."""
    def index(root):
        result=defaultdict(list)
        for r in scan(root,stop=stop,error=error):
            key=(r[0] if by_name else os.path.relpath(r[1],root).replace(os.sep,'/')).casefold()
            result[key].append(r)
        return result
    aa=index(a); bb=index(b); results=[]
    for key in sorted(aa.keys()|bb.keys()):
        if canceled(stop):break
        x=aa.get(key,[]); y=bb.get(key,[])
        if not y: status='only_a'
        elif not x:status='only_b'
        elif len(x)!=1 or len(y)!=1: status='multiple_matches'
        elif x[0][3]!=y[0][3]:status='different'
        elif hash_content:
            try:
                d1=digest(x[0][1],stop); d2=digest(y[0][1],stop)
                if canceled(stop):break
                status='same_content' if d1==d2 else 'different'
            except OSError as exc:error(str(exc)); status='unreadable'
        else:status='same_size'
        results.append((key,status,'\n'.join(r[1] for r in x),'\n'.join(r[1] for r in y)))
    return results

def find_duplicates(rows,mode='content',stop=None,error=lambda e:None,progress=None):
    """Group names, sizes, or SHA-256 content. Content mode hashes only equal-size candidates."""
    groups=defaultdict(list)
    total=len(rows) if hasattr(rows,'__len__') else None
    prepared=0
    if progress:progress('prepare',prepared,total,())
    for row in rows:
        if canceled(stop):return []
        groups[row[0].casefold() if mode=='name' else row[3]].append(row)
        prepared+=1
        if progress:progress('prepare',prepared,total,())
    total=prepared
    result=[]
    checked=0
    if progress:progress('check',checked,total,())
    for candidates in groups.values():
        if canceled(stop):break
        if len(candidates)<2:
            checked+=len(candidates)
            if progress:progress('check',checked,total,())
            continue
        if mode!='content':
            result.append(candidates)
            checked+=len(candidates)
            if progress:progress('check',checked,total,[(len(result),row) for row in candidates])
            continue
        hashes=defaultdict(list)
        group_numbers={}
        for row in candidates:
            if canceled(stop):break
            new_rows=[]
            try:
                h=digest(row[1],stop)
                if h is None:break
                group=hashes[h]
                group.append(row)
                if len(group)==2:
                    result.append(group)
                    group_numbers[h]=len(result)
                    new_rows=[(group_numbers[h],item) for item in group]
                elif len(group)>2:
                    new_rows=[(group_numbers[h],row)]
            except OSError as exc:error(str(exc))
            checked+=1
            if progress:progress('check',checked,total,new_rows)
    return result

def valid_filename(name):
    return bool(name and name not in ('.','..') and not name.endswith((' ','.')) and not re.search(r'[<>:"/\\|?*\x00-\x1f]',name) and not re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])',name.split('.')[0].rstrip(' ')) and len(name.encode('utf-16-le'))<=510)

def _identity(path):
    st=os.lstat(path)
    if not stat.S_ISREG(st.st_mode):raise ToolError('rename_invalid',path)
    return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns

def rename_plan(paths,find='',replace='',prefix='',suffix='',number=False,start=1,include_extension=False):
    """Return (source, target, identity) entries. Refuse existing targets and ambiguous collisions."""
    if find=='' and not prefix and not suffix and not number:raise ToolError('rename_no_change')
    plan=[]; targets=set(); sources=set()
    for i,src in enumerate(paths):
        src=os.path.abspath(src); old=Path(src)
        norm=os.path.normcase(src).casefold()
        if norm in sources:raise ToolError('rename_conflict',src)
        sources.add(norm)
        stem,ext=(old.name,'') if include_extension else (old.stem,old.suffix)
        if find:stem=stem.replace(find,replace)
        new=prefix+stem+suffix+(str(start+i) if number else '')+ext
        if not valid_filename(new):raise ToolError('rename_invalid',new)
        target=str(old.with_name(new))
        if src==target:continue
        # Reject case-only changes and swaps to keep the no-overwrite guarantee simple.
        key=os.path.normcase(target).casefold()
        if key in targets or key==norm or os.path.lexists(target):raise ToolError('rename_conflict',target)
        targets.add(key); plan.append((src,target,_identity(src)))
    if not plan:raise ToolError('rename_no_change')
    return plan

def _move_no_overwrite(src,dst):
    if os.name=='nt':
        # Windows os.rename fails if the destination exists.
        os.rename(src,dst)
    else:
        # Same folder, non-replacing hard link then unlink; used in Linux tests.
        os.link(src,dst,follow_symlinks=False)
        try:os.unlink(src)
        except OSError:
            try:os.unlink(dst)
            except OSError:pass
            raise

def execute_rename(plan):
    """Revalidate every source/target, rename, and roll back completed moves on failure."""
    for src,dst,identity in plan:
        if _identity(src)!=identity:raise ToolError('rename_changed',src)
        if os.path.lexists(dst):raise ToolError('rename_conflict',dst)
    done=[]
    try:
        for src,dst,identity in plan:
            if _identity(src)!=identity:raise ToolError('rename_changed',src)
            _move_no_overwrite(src,dst); done.append((src,dst,identity))
    except (OSError,ToolError) as exc:
        failed=[]
        for src,dst,identity in reversed(done):
            try:
                if _identity(dst)!=identity:raise ToolError('rename_changed',dst)
                _move_no_overwrite(dst,src)
            except (OSError,ToolError) as roll:failed.append(f'{dst} -> {src}: {roll}')
        if failed:raise ToolError('rename_rollback',f'{exc}\n'+'\n'.join(failed)) from exc
        raise ToolError('rename_failed',exc) from exc
    return {src:dst for src,dst,_ in done}
