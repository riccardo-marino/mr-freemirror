"""Private per-installation registry. No credentials in this file or in the registry."""
import json,re,os,tempfile,hashlib
from pathlib import Path
from urllib.parse import urlsplit
from contextlib import contextmanager
def exclusive(handle, wait=False):
    if os.name == 'nt':
        import msvcrt
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise BlockingIOError("File already locked or unavailable") from exc
    else:
        import fcntl
        fcntl.flock(handle, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))


def binary(path):
    return path.with_suffix('.exe') if os.name == 'nt' else path


ROOT=Path.home()/'MR-FreeMirror'
# Keep this installation's fdev keys separate from existing Freenet identities.
os.environ['XDG_CONFIG_HOME']=str(ROOT/'private')
FILE=ROOT/'publishers.json'
APP=ROOT/'public/automatic'
def check(ok,why):
    if not ok: raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,b):
    if not isinstance(b,bytes):b=json.dumps(b,ensure_ascii=False,indent=2).encode()
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:
        t.write(b);t.flush();os.fsync(t.fileno())
    os.replace(t.name,p)
@contextmanager
def lock():
    with (ROOT/'.profiles.lock').open('a') as f:
        exclusive(f, wait=True)
        yield
def valid_id(s):
    if os.name == 'nt':
        check(not re.fullmatch('con|prn|aux|nul|com[0-9]|lpt[0-9]', s), 'Reserved Windows filename')
    check(re.fullmatch('[a-z][a-z0-9_-]{0,39}',s) and s not in ('both','all','active','settings','profiles','bin','data','config','automatic'),'Identificatore non valido')
def endpoint(url):
    u=urlsplit(url)
    check(u.scheme=='https' and u.hostname and not u.username and not u.password and not u.query and not u.fragment and
        re.fullmatch(r'https://[A-Za-z0-9.-]+(?::[0-9]{1,5})?/(?:[A-Za-z0-9_-]+/)*wp-admin/admin-post\.php',url),'Endpoint HTTPS WordPress non valido')
def validate(reg):
    check(reg['schema']==1 and isinstance(reg['sites'],dict),'Registro non valido')
    keys=set();ids=set();urls=set()
    for s,c in reg['sites'].items():
        valid_id(s);endpoint(c['endpoint'])
        check(c['endpoint'] not in urls,'Endpoint duplicato')
        urls.add(c['endpoint'])
        check(type(c['minutes']) is int and 5<=c['minutes']<=1440,'Intervallo da 5 a 1440 minuti')
        check(c['language'] in ('it','en') and 1<=len(c['title'])<=120,'Titolo o lingua non validi')
        for field in ('local','public'):
            if field=='public' and not c.get(field):continue
            k=c[field]['key'];cid=c[field]['contract']
            check(re.fullmatch('[a-z0-9][a-z0-9_-]{0,70}',k) and re.fullmatch('[1-9A-HJ-NP-Za-km-z]{43,44}',cid),'Identità non valida')
            check(k not in keys and cid not in ids,'Identità duplicata')
            keys.add(k);ids.add(cid)
    check(reg.get('primary') is None or reg.get('primary') in reg['sites'],'Profilo principale assente')
    return reg
def registry():return validate(load(FILE))
def folder(s):return ROOT if s==registry()['primary'] else ROOT/'profiles'/s
def credentials(s):
    c=registry()['sites'][s];d=folder(s)
    if d==ROOT:
        cfg=load(ROOT/'settings.json')
        secret=(ROOT/'agent.token').read_text().strip()
        check(cfg['key']==c['local']['key'],'Chiave locale cambiata')
    else:
        cfg=load(d/'profile.json');secret=cfg['token']
    check(c['endpoint']==cfg['endpoint'] and cfg['contract']==c['local']['contract'] and re.fullmatch('[a-f0-9]{64}',secret),'Abbinamento non valido')
    return secret,cfg['contract']
def tables(public=False):
    for s,c in registry()['sites'].items():
        if not public:yield s,(c['endpoint'],c['local']['key'])
        elif c.get('public'):
            p=c['public'];yield s,(c['endpoint'],p['key'],p['contract'],p.get('seed',''))
def split(doc):
    before,rest=doc.split('<aside>Articoli · ',1)
    n,rest=rest.split(' | ',1)
    nav,rest=rest.split('<nav id="indice"><h3>Articoli</h3><ol>',1)
    _,rest=rest.split('</ol>',1)
    pages,rest=rest.split('</nav><main>',1)
    for i in range(1,int(n)+1):
        check(rest.startswith('<article id="post-%d">'%i),'Archivio non riconosciuto')
        rest=rest.split('</article>',1)[1]
    return [before+'<aside>Articoli · ',' | '+nav+'<nav id="indice"><h3>Articoli</h3><ol>','</ol>'+pages+'</nav><main>',rest]
def frame(s,c):
    if c['public'].get('layout'):
        raw=(APP/(s+'.layout')).read_bytes()
        check(sha(raw)==c['public']['layout'],'Archivio modificato')
        return json.loads(raw)
    from html import escape
    title=escape(c['title']);lang=c['language']
    posts='Articoli' if lang=='it' else 'Articles'
    return [f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>{title}</title><style>body{{margin:6vh auto;padding:0 6%;max-width:42rem;line-height:1.6;font:1.15rem/1.65 Georgia,serif;color:#122941;background:#faf9f4;overflow-wrap:anywhere}}header,article{{border-top:3px solid;padding:1.4rem 0}}h1,h2{{line-height:1.12}}a,summary,time{{color:#00695f}}summary{{cursor:pointer}}</style></head><body><header><h1>{title}</h1></header><aside>{posts} · ','</aside><nav id="indice"><ol>','</ol></nav><main>','</main><footer>MR FreeMirror for Freenet</footer></body></html>']
