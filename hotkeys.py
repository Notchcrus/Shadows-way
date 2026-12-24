"""Win32 global shortcuts. No keyboard hook or key logging; only registered combinations."""
import ctypes, sys, re

MODS={'alt':1,'ctrl':2,'shift':4,'win':8,'meta':8}
MOD_NOREPEAT=0x4000
WM_HOTKEY=0x0312

class HotkeyError(ValueError):
    def __init__(self,key,kind='hotkey_invalid'):
        super().__init__(key)
        self.key,self.kind=key,kind

def parse(text):
    if not text.strip(): return None
    parts=[p.strip().lower() for p in text.split('+')]
    if len(parts)<2 or any(p not in MODS for p in parts[:-1]): raise HotkeyError(text)
    masks=[MODS[p] for p in parts[:-1]]
    if len(set(masks))!=len(masks): raise HotkeyError(text)
    k=parts[-1].upper()
    if re.fullmatch('[A-Z0-9]',k): vk=ord(k)
    elif re.fullmatch(r'F(?:[1-9]|1[0-9]|2[0-4])',k): vk=0x70+int(k[1:])-1
    else: raise HotkeyError(text)
    if k=='F12': raise HotkeyError(text)  # reserved by Windows debugger
    return sum(masks),vk

def validate(mapping):
    seen=set()
    for key in mapping.values():
        combo=parse(key)
        if combo and (combo in seen or combo==(2,ord('C')) or combo==(2,ord('A'))):
            raise HotkeyError(key,'hotkey_conflict')
        if combo: seen.add(combo)

class Registry:
    """Runs on GUI thread; WM_HOTKEY is posted to that thread's message queue."""
    def __init__(self, api=None):
        self.api=api if api is not None else (ctypes.windll.user32 if sys.platform=='win32' else None)
        self.active={}
        self.mapping={}
    def clear(self):
        if self.api:
            for i in self.active: self.api.UnregisterHotKey(None,i)
        self.active={}
    def _register(self,mapping):
        for i,(action,key) in enumerate(mapping.items(),1):
            combo=parse(key)
            if combo is None: continue
            if self.api and not self.api.RegisterHotKey(None,i,combo[0]|MOD_NOREPEAT,combo[1]):
                raise HotkeyError(key,'hotkey_conflict')
            self.active[i]=action
    def configure(self,mapping):
        validate(mapping)
        old=dict(self.mapping)
        self.clear()
        try: self._register(mapping)
        except HotkeyError:
            self.clear()
            try: self._register(old)
            except HotkeyError: pass  # any externally claimed old combination remains unavailable
            raise
        self.mapping=dict(mapping)
