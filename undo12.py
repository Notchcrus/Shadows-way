"""Persistent last-batch rename undo. No overwrite; verify the original file identity."""
from pathlib import Path
import os, json
from file_tools import execute_rename, valid_filename, ToolError

def paths_for(settings_path):
    root=Path(settings_path).parent
    return root/'rename_undo.json',root/'rename_undo.pending.json'

def rename_recorded(plan,settings_path):
    record,pending=paths_for(settings_path)
    if pending.exists():raise ToolError('undo_pending',str(pending))
    record.parent.mkdir(parents=True,exist_ok=True)
    data={'version':1,'entries':[[dst,src,list(identity)] for src,dst,identity in plan]}
    # Journal is fully written before touching files; refuse to rename if bookkeeping fails.
    with pending.open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
    try:moved=execute_rename(plan)
    except (OSError,ToolError) as exc:
        # A partial rollback must leave the pending mapping for manual recovery.
        if not (isinstance(exc,ToolError) and exc.key=='rename_rollback'):
            try:pending.unlink()
            except OSError:pass
        raise
    try:os.replace(pending,record);warning=None
    except OSError as exc:warning=str(exc)
    return moved,warning

def load_undo(settings_path):
    record,pending=paths_for(settings_path)
    if pending.exists():raise ToolError('undo_pending',str(pending))
    if not record.exists():raise ToolError('undo_empty')
    try:
        if record.stat().st_size>20_000_000:raise ValueError('Journal too large')
        data=json.loads(record.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('entries'),list) or not data['entries']:raise ValueError('Invalid journal')
        plan=[]; seen=set(); targets=set()
        for src,dst,identity in data['entries']:
            if not isinstance(src,str) or not isinstance(dst,str) or not isinstance(identity,list) or len(identity)!=4 or any(type(x)!=int for x in identity):raise ValueError('Invalid entry')
            a,b=Path(src),Path(dst)
            if not a.is_absolute() or not b.is_absolute() or a.parent!=b.parent or not valid_filename(a.name) or not valid_filename(b.name):raise ValueError('Invalid path')
            k=os.path.normcase(src).casefold(); l=os.path.normcase(dst).casefold()
            if k==l or k in seen or l in targets:raise ValueError('Duplicate path')
            seen.add(k);targets.add(l);plan.append((src,dst,tuple(identity)))
        if seen&targets:raise ValueError('Conflicting paths')
        return plan
    except (OSError,ValueError,TypeError,KeyError) as exc:raise ToolError('undo_invalid',str(exc)) from exc

def execute_undo(plan,settings_path):
    record,pending=paths_for(settings_path)
    if load_undo(settings_path)!=plan:raise ToolError('undo_invalid','Journal changed')
    moved=execute_rename(plan)
    try:record.unlink(); warning=None
    except OSError as exc:warning=str(exc)
    return moved,warning
