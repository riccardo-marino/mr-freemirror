"""MR FreeMirror Agent 0.8.0-rc1 · Riccardo Marino · GPL-2.0-or-later"""
import argparse, getpass, hashlib, json, os, re, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib import request, parse
from urllib.error import HTTPError

VERSION='0.9.0-alpha1' if os.name=='nt' else '0.8.0-rc1'
ROOT=Path.home()/'MR-FreeMirror'
BINS=ROOT/'bin'
import profiles as pf
SITES=dict(pf.tables())
settings=json.loads((ROOT/'settings.json').read_text())
PORT=int(settings['port'])
BASE='http://127.0.0.1:'+str(PORT)
pf.check(1024<=PORT<=65535,'Porta non valida')
class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

http=request.build_opener(request.ProxyHandler({}),NoRedirect())
def send(token,site,**fields):
    if not re.fullmatch('[a-f0-9]{64}',token):
        raise ValueError('Codice non valido')
    data=parse.urlencode(dict(action='mrfm_sync',**fields)).encode()
    req=request.Request(SITES[site][0],data,{'X-MR-Agent':token,'User-Agent':'MR-FreeMirror-Agent/'+VERSION})
    with http.open(req,timeout=30) as reply:
        obj=json.loads(reply.read(12500000))
        if not isinstance(obj,dict):raise ValueError('Risposta inattesa')
        return obj

def ready():
    try:
        with socket.create_connection(('127.0.0.1', PORT),timeout=1):return True
    except OSError:return False

def visible(html,contract):
    url=BASE+'/v1/contract/web/'+contract+'/'
    try:
        with http.open(url,timeout=6) as page:page.read(500000)
        with http.open(url+'?__sandbox=1',timeout=6) as page:
            return html[html.index(b'<header>'):html.index(b'</body>')] in page.read(4000000)
    except (OSError,ValueError):return False

def valid(html, digest):
    return (len(html)<=3000000 and hashlib.sha256(html).hexdigest()==digest
        and html.startswith(b'<!doctype html>') and b'<article>' in html
        and b'<header>' in html and b'</main>' in html and html.rstrip().endswith(b'</body></html>')
        and not re.search(rb'<[^>]*\son\w+\s*=|<style[^>]*>[^<]*(?:@import|url\s*\()|<(?!/?(?:html|head|body|meta|title|style|header|span|aside|main|h1|h2|article|time|details|summary|p|footer|br)\b)[a-z]', html,re.I))

def write_file(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
    os.replace(f.name,path)

directory=pf.folder
profile=pf.credentials

def keys():
    return dict(re.findall(r'(?m)^([a-z0-9_-]+)\s+([A-Za-z0-9]{32,64})\s*$',
        subprocess.check_output([str(pf.binary(BINS/'fdev')),'website','list'],text=True,timeout=20)))

def cycle(site,node):
    token,contract=profile(site)
    cache=directory(site)/'verified.html'
    old=cache.read_bytes() if cache.exists() else b''
    def online():return int(node.poll() is None and ready())
    job=send(token,site,up=online(),have=hashlib.sha256(old).hexdigest())
    if job['mode']=='off':return 'paused'
    if job['mode'] not in ('manual','auto'):raise ValueError('Modalità sconosciuta')
    digest=job.get('digest','')
    html=job['html'].encode() if 'html' in job else old
    status='failed'
    if job.get('error'):status=job['error']
    elif not online():status='offline'
    elif not valid(html,digest):status='invalid'
    else:
        try:
            if not visible(html,contract):
                key=SITES[site][1]
                if keys().get(key)!=contract:raise RuntimeError('Identità non corrispondente')
                with tempfile.TemporaryDirectory() as working:
                    (Path(working)/'index.html').write_bytes(html)
                    if not online():raise RuntimeError('Nodo arrestato')
                    subprocess.run([str(pf.binary(BINS/'fdev')),'--address','127.0.0.1','--port',str(PORT),
                        'website','update',working,'--key',key,'--timeout','40'],
                        timeout=55,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            for _ in range(4):
                if not online():break
                if visible(html,contract):
                    if old!=html:write_file(cache,html)
                    status='ok'
                    break
                time.sleep(1)
        except (OSError,RuntimeError,subprocess.SubprocessError):status='failed'
    result=send(token,site,up=online(),status=status,rev=job['rev'],digest=digest)
    if result.get('received') is not True:raise ValueError('Esito non registrato')
    return status

def log(site,result):
    now=time.strftime('%Y-%m-%d %H:%M:%S')
    print(now,VERSION,site,result,flush=True)
    path=directory(site)/'history.json'
    try:hist=json.loads(path.read_text())
    except (OSError,ValueError):hist=[]
    write_file(path,json.dumps([dict(at=now,status=result)]+hist[:19]).encode())

def poll(node):
    SITES.clear();SITES.update(pf.tables())
    for site in SITES:
        try:result=cycle(site,node)
        except HTTPError as e:result='HTTP '+str(e.code)
        except Exception as e:result=type(e).__name__
        try:log(site,result)
        except Exception:print('Registro non disponibile',site,flush=True)

def run():
    guard=(ROOT/'local.lock').open('a')
    try:pf.exclusive(guard)
    except BlockingIOError:raise SystemExit("Local agent already running.")
    if ready():raise SystemExit('Porta già occupata.')
    for d in ('config','data'):(ROOT/d).mkdir(exist_ok=True)
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
    node=subprocess.Popen([str(pf.binary(BINS/'freenet')),'local','--ws-api-address','127.0.0.1',
        '--ws-api-port',str(PORT),'--config-dir',str(ROOT/'config'),'--data-dir',str(ROOT/'data'),
        '--skip-load-from-network'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(30):
            if node.poll() is not None or ready():break
            time.sleep(1)
        if node.poll() is not None or not ready():raise SystemExit('Nodo non disponibile')
        write_file(ROOT/'agent.ready',f'{VERSION} {os.getpid()}'.encode())
        while True:
            started=time.monotonic()
            poll(node)
            try:node.wait(timeout=max(5,300-(time.monotonic()-started)))
            except subprocess.TimeoutExpired:continue
            raise SystemExit('Nodo arrestato')
    finally:
        (ROOT/'agent.ready').unlink(missing_ok=True)
        if node.poll() is None:
            node.terminate()
            try:node.wait(10)
            except subprocess.TimeoutExpired:node.kill()

def status():
    print('MR FreeMirror Agent',VERSION, '· nodo locale', 'raggiungibile' if ready() else 'non raggiungibile')
    for site in SITES:
        try:_,contract=profile(site)
        except FileNotFoundError:
            print(site,'· da abbinare')
            continue
        file=directory(site)/'history.json'
        row=json.loads(file.read_text())[0] if file.exists() else {'at':'','status':'in attesa'}
        print(site,row['at'],row['status'],BASE+'/v1/contract/web/'+contract+'/')

if __name__=='__main__':
    os.umask(0o077)
    for k in ('FREENET_NODE_URL','FREENET_OPERATION_MODE'):os.environ.pop(k,None)
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--status',action='store_true')
    group.add_argument('--version',action='version',version='MR FreeMirror Agent '+VERSION)
    args=parser.parse_args()
    if args.status:status()
    else:run()
