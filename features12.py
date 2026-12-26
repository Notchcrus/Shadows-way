"""Pure helpers: column settings, local result search, safe release checking."""
import json, re, urllib.request
from urllib.error import HTTPError
from urllib.parse import urlsplit, quote
from pathlib import Path
import os

VERSION = '1.2.2'
OFFICIAL_REPOSITORY = 'Notchcrus/Shadows-way'  # Official public release source.
COLUMN_KEYS = ('name','path','created','size','modified','extension_col','relative_col')
DEFAULT_COLUMNS = {'order':list(range(7)), 'hidden':[5,6], 'widths':[215,335,180,155,180,110,300]}
TAB_KEYS = ('folder','depth','mode','custom','name_filter','copy_mode','selected','advanced','result_query','auto_refresh')

def clean_columns(value):
    value=value if isinstance(value,dict) else {}
    order=value.get('order')
    if not isinstance(order,list) or any(type(x)!=int for x in order) or sorted(order)!=list(range(7)):order=list(DEFAULT_COLUMNS['order'])
    hidden=value.get('hidden')
    if not isinstance(hidden,list) or any(type(x)!=int or x not in range(7) for x in hidden):hidden=list(DEFAULT_COLUMNS['hidden'])
    hidden=sorted(set(hidden))
    if len(hidden)==7:hidden.remove(0)
    widths=value.get('widths')
    if not isinstance(widths,list) or len(widths)!=7 or any(type(x)!=int or not 45<=x<=3000 for x in widths):widths=list(DEFAULT_COLUMNS['widths'])
    return {'order':list(order),'hidden':hidden,'widths':list(widths)}

def relative_path(path,root):
    try:return os.path.relpath(path,root) if root else path
    except (ValueError,OSError):return path

def extra_value(row,column,root):
    return Path(row[0]).suffix.lstrip('.') if column==5 else relative_path(row[1],root)

def search_row(row,query,root):
    # All words must occur somewhere in the row; literal matching, not a regex.
    tokens=query.casefold().split()
    if not tokens:return True
    hay=' '.join(str(x) for x in row)+' '+extra_value(row,5,root)+' '+extra_value(row,6,root)
    hay=hay.casefold()
    return all(word in hay for word in tokens)

def normalize_repo(value):
    """Accept owner/repo or a canonical HTTPS github.com repository URL. No credentials."""
    value=value.strip()
    if not value:return ''
    if '://' in value:
        p=urlsplit(value)
        if p.scheme!='https' or p.netloc.lower()!='github.com' or p.query or p.fragment:raise ValueError('GitHub repository URL required')
        value=p.path.strip('/')
    value=value.removesuffix('.git')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}',value) or value.split('/')[1] in ('.','..'):
        raise ValueError('GitHub repository URL required')
    return value

def version_tuple(tag):
    m=re.fullmatch(r'[vV]?(0|[1-9]\d*)\.(0|[1-9]\d*)(?:\.(0|[1-9]\d*))?',str(tag))
    if not m:raise ValueError('Stable version tag required (v1.2 or v1.2.0)')
    return tuple(int(x or 0) for x in m.groups())

def parse_release(data,repo,current=VERSION):
    repo=normalize_repo(repo)
    if not repo or not isinstance(data,dict) or data.get('draft') is not False or data.get('prerelease') is not False:
        raise ValueError('Invalid stable release')
    tag=data.get('tag_name','')
    remote=version_tuple(tag)
    base=f'https://github.com/{repo}/releases/download/{quote(tag,safe="")}/'
    names=('SHA256SUMS.txt',f'Shadows_way_{tag.lstrip("vV")}_Setup.exe',f'Shadows_way_{tag.lstrip("vV")}_Portable.zip')
    assets={}
    for asset in data.get('assets') or []:
        if not isinstance(asset,dict):continue
        name=asset.get('name')
        size=asset.get('size')
        # Derive the URL ourselves; GitHub owner/repository names ignore case.
        if name in names and type(size) is int and size>0:
            assets[name]={'url':base+name,'size':size}
    return {'newer':remote>version_tuple(current),'tag':tag,'url':f'https://github.com/{repo}/releases/tag/{quote(tag,safe="")}',
            'notes':str(data.get('body') or '')[:5000],'repo':repo,'assets':assets}

def check_release(repo,opener=urllib.request.urlopen):
    repo=normalize_repo(repo)
    if not repo:raise ValueError('Repository is not configured')
    req=urllib.request.Request(f'https://api.github.com/repos/{repo}/releases/latest',
        headers={'Accept':'application/vnd.github+json','User-Agent':f'Shadows-way/{VERSION}'})
    # GitHub's HTTPS API, no credentials. No download or execution of binaries.
    with opener(req,timeout=8) as response:
        final=urlsplit(response.geturl())
        if final.scheme!='https' or final.netloc!='api.github.com':raise ValueError('Unexpected API response host')
        raw=response.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError('Release response too large')
    return parse_release(json.loads(raw),repo)
