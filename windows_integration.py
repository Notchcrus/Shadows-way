"""Current-user Windows Explorer context-menu integration, opt-in only."""
import sys
from pathlib import Path
ROOTS=(r'Software\Classes\Directory\shell\ShadowsWay',r'Software\Classes\Directory\Background\shell\ShadowsWay')

def command_line(target,frozen,placeholder):
    executable=str(target)
    prefix=f'"{executable}"' if frozen else f'"{sys.executable}" "{executable}"'
    # Appending /. avoids a closing quote immediately after a root-path backslash.
    return prefix+f' --folder "{placeholder}/."'

def set_context_menu(enabled,caption,icon,script,api=None):
    if api is None:
        if sys.platform!='win32':return
        import winreg as api
    frozen=getattr(sys,'frozen',False)
    target=sys.executable if frozen else script
    for root,placeholder in zip(ROOTS,('%1','%V')):
        if enabled:
            with api.CreateKeyEx(api.HKEY_CURRENT_USER,root,0,api.KEY_SET_VALUE) as k:
                api.SetValueEx(k,'',0,api.REG_SZ,caption)
                api.SetValueEx(k,'Icon',0,api.REG_SZ,str(sys.executable if frozen else icon))
            with api.CreateKeyEx(api.HKEY_CURRENT_USER,root+r'\command',0,api.KEY_SET_VALUE) as k:
                api.SetValueEx(k,'',0,api.REG_SZ,command_line(target,frozen,placeholder))
        else:
            for path in (root+r'\command',root):
                try:api.DeleteKey(api.HKEY_CURRENT_USER,path)
                except FileNotFoundError:pass
