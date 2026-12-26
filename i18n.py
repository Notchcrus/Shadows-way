"""UI language dictionaries; built-in category identifiers are language-independent."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
LANGUAGES = {'ru':'Русский', 'uk':'Українська', 'en':'English', 'fr':'Français', 'de':'Deutsch','zh':'简体中文','hi':'हिन्दी','es':'Español','ja':'日本語'}
CAT_KEYS = ('images','videos','audio','documents','archives','programs','development','games','fonts','disk','models','data','design','other')
HEAD_KEYS = ('name','path','created','size','modified')

class Translator:
    def __init__(self, language='ru'):
        self.language = language if language in LANGUAGES else 'ru'
        self.messages = json.loads((BASE/'languages'/f'{self.language}.json').read_text(encoding='utf-8'))
    def __call__(self, message_key, **kwargs):
        return self.messages[message_key].format(**kwargs)
    def category(self, key):
        return self(key) if key in CAT_KEYS else key
    def size_header(self, unit):
        return self('size') if unit == 'bytes' else self('size_' + unit)

    @property
    def headers(self):
        return [self(k) for k in HEAD_KEYS]
