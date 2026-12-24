import os, stat
from datetime import datetime

def scan(root, depth=-1, extensions=None, name='', pause=None, stop=None, error=lambda e:None):
    stack=[(os.path.abspath(root),0)]
    extensions=None if extensions is None else tuple("."+x.casefold().lstrip(".") for x in extensions)
    while stack:
        if stop and stop.is_set(): return
        folder, level=stack.pop()
        try:
            with os.scandir(folder) as entries:
                for e in entries:
                    if stop and stop.is_set(): return
                    if pause:
                        while not pause.wait(.1):
                            if stop and stop.is_set(): return
                    try:
                        if e.is_symlink(): continue
                        if e.is_dir(follow_symlinks=False):
                            if getattr(e.stat(follow_symlinks=False), "st_file_attributes", 0) & getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0): continue
                            if depth<0 or level<depth: stack.append((e.path,level+1))
                        elif e.is_file(follow_symlinks=False):
                            if name.casefold() not in e.name.casefold(): continue
                            if extensions is not None and not e.name.casefold().endswith(extensions): continue
                            s=e.stat(follow_symlinks=False)
                            yield (e.name,e.path,datetime.fromtimestamp(getattr(s,'st_birthtime',s.st_ctime)).isoformat(' ',timespec='seconds'),s.st_size,datetime.fromtimestamp(s.st_mtime).isoformat(' ',timespec='seconds'))
                    except OSError as exc: error(str(exc))
        except OSError as exc: error(str(exc))
