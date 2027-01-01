"""MR FreeMirror Public Agent 0.8.0-rc1 · Riccardo Marino · GPL-2.0-or-later"""
import argparse,hashlib,html,json,os,re,signal,socket,subprocess,sys,tempfile,time
from pathlib import Path
from urllib import request,parse
from urllib.error import HTTPError

ROOT=Path.home()/'MR-FreeMirror'
PUB=ROOT/'public'
HERE=Path(__file__).resolve().parent
APP=PUB/'automatic'
LABEL='mr-freemirror-public.service'


PORT=17511
sys.path.insert(0,str(ROOT))
import profiles as pf
SITES=dict(pf.tables(True))
class Stop(Exception):pass
def require(ok,why):
    if not ok:raise Stop(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
    if isinstance(b,(dict,list)):b=json.dumps(b,ensure_ascii=False,indent=2).encode()
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:
        t.write(b);t.flush();os.fsync(t.fileno())
    os.replace(t.name,p)
def load(p):return json.loads(p.read_bytes())
def seed(site):
    b=(HERE/(site+'.html')).read_bytes()
    require(digest(b)==SITES[site][3],'Archivio iniziale non valido')
    return b
def build(site,raw):
    # Rebuild from escaped text only. Never copy WordPress markup, URLs or scripts.
    cfg=pf.registry()['sites'][site]
    head,nav,pages,tail=pf.frame(site,cfg)
    en=cfg['language']=='en'
    def safe(x):return html.escape(html.unescape(x.strip()),quote=True)
    rows=re.findall(r'<article>(.*?)</article>',raw.decode(),re.S)
    require(1<=len(rows)<=20 and len(rows)==raw.count(b'<article>'),'Conteggio non valido')
    items=[]; index=[]; titles=[]
    for i,row in enumerate(rows,1):
        m=re.fullmatch(r'<time>(\d{4}-\d\d-\d\d)</time>\s*<h2>([^<]+)</h2>\s*<details\s*(?:open)?><summary>[^<]+</summary>\s*((?:<p>[^<]+</p>\s*)+)</details>\s*',row)
        require(m,'Formato del plugin inatteso')
        date,title,paragraphs=m.groups()
        titles.append(html.unescape(title))
        title=safe(title)
        body=''.join('<p>'+safe(p)+'</p>' for p in re.findall('<p>([^<]+)</p>',paragraphs))
        index.append(f'<li><a href="#post-{i}">{title}</a></li>')
        items.append(f'<article id="post-{i}"><time>{date}</time><h2>{title}</h2><details'+(' open' if i==1 else '')+'><summary>Leggi il testo</summary>'+body+'</details><a href="#indice">Torna all’indice</a></article>')
    articles=''.join(items)
    if en:
        articles=articles.replace('<summary>Leggi il testo</summary>','<summary>Read article</summary>').replace('>Torna all’indice</a>','>Back to index</a>')
    result=(head+str(len(rows))+nav+''.join(index)+pages+articles+tail).encode()
    require(len(result)<=3000000,'Edizione troppo grande')
    return result,titles

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
http=request.build_opener(request.ProxyHandler({}),NoRedirect())
def contact(site,report=""):
    token,_=pf.credentials(site)
    cfg=dict(endpoint=pf.registry()['sites'][site]['endpoint'],token=token)
    url=SITES[site][0]
    require(cfg['endpoint']==url and re.fullmatch('[a-f0-9]{64}',cfg['token']),'Profilo errato')
    req=request.Request(url,parse.urlencode(dict(action='mrfm_sync',channel="public",report=report)).encode(),{'X-MR-Agent':cfg['token'],'User-Agent':'MR-FreeMirror-Public/0.8.0-rc1'})
    with http.open(req,timeout=25) as r:j=json.loads(r.read(12500000))
    return j
def job(site):
    j=contact(site)
    require(j.get('public_api')==1,'Serve il plugin 0.5.0 o successivo')
    require(j.get('mode')=='auto','WordPress in pausa o modalità manuale')
    folder=pf.folder(site)
    raw=(folder/'verified.html').read_bytes()
    history=load(folder/'history.json')[0]
    require(history['status']=='ok' and -30<=time.time()-time.mktime(time.strptime(history['at'],'%Y-%m-%d %H:%M:%S'))<900,'Attendo verifica locale recente')
    require(not j.get('error') and j.get('digest')==digest(raw) and j.get('rev'),'Attendo allineamento con WordPress')
    return raw,j['rev']
def fdev(*args):
    return subprocess.check_output([str(pf.binary(PUB/'bin/fdev')),'--address','127.0.0.1','--port',str(PORT),*args],stderr=subprocess.STDOUT,timeout=160,text=True)
def identity(site):
    _,key,cid,_=SITES[site]
    require(re.search(r'(?m)^'+re.escape(key)+r'\s+'+cid+r'\s*$',fdev('website','list')),'Chiave pubblica diversa o assente')
    return cid
def peers():
    require(re.search(r'\|\s*[^|]+\|\s*[^|\n]+:\d+\s*\|',fdev('query')),'Nessun peer pubblico rilevato')
def read(url):
    with http.open(url,timeout=14) as r:r.read(500000)
    with http.open(url+'?__sandbox=1',timeout=14) as r:return r.read(4200000)
def body(b):return b[b.index(b'<header>'):b.index(b'</body>')]
def selected(site):return site in load(APP/'active.json')['sites']
def sync(site):
    raw,rev=job(site)
    data,_=build(site,raw)
    cid=identity(site)
    url=f'http://127.0.0.1:{PORT}/v1/contract/web/{cid}/'
    receipt=PUB/(site+'.json')
    last=APP/(site+'.last')
    pending=APP/(site+'.pending')
    initial=not receipt.exists()
    if initial:
        require(not last.exists() and not SITES[site][3] and (APP/(site+'.fresh')).read_text()==cid,'Ricevuta assente')
        require(not pending.exists(),'Primo invio incerto. Verifica prima di riprovare')
        previous=b''
    else:
        previous=last.read_bytes() if last.exists() else seed(site)
        rec=load(receipt)
        require(rec['contract']==cid,'Identità della ricevuta inattesa')
        cur=read(url)
        if pending.exists() and body(pending.read_bytes()) in cur:
            previous=pending.read_bytes()
            save(last,previous);save(receipt,dict(contract=cid,url=url,sha256=digest(previous)))
            pending.unlink()
        require(load(receipt)['sha256']==digest(previous) and body(previous) in cur,'Edizione modificata altrove. Invio bloccato')
        if pending.exists():
            require(pending.read_bytes()==data,'Esito precedente incerto')
            require(time.time()-pending.stat().st_mtime>900,'Attendo conferma del tentativo precedente')
    changed=data!=previous
    if changed:
        peers()
        require(job(site)==(raw,rev) and selected(site),'Piano cambiato. Invio annullato')
        save(pending,data)
        with tempfile.TemporaryDirectory() as work:
            (Path(work)/'index.html').write_bytes(data)
            out=fdev('website','publish' if initial else 'update',work,'--key',SITES[site][1],'--timeout','120')
            require(cid in out,'Esito da verificare')
        for _ in range(5):
            if body(data) in read(url):break
            time.sleep(2)
        else:raise Stop('In attesa di rilettura. Nessuna conferma')
        save(last,data);save(receipt,dict(contract=cid,url=url,sha256=digest(data)))
        pending.unlink()
    (APP/(site+'.fresh')).unlink(missing_ok=True)
    remote=APP/(site+'.remote')
    if not remote.exists() or load(remote)['digest']!=digest(data) or time.time()-remote.stat().st_mtime>3600:
        try:
            if body(data) not in read('https://web.freenet.org/v1/contract/web/'+cid+'/'):return 'Origine OK · remoto non allineato'
        except OSError:return 'Origine OK · remoto da verificare'
        save(remote,dict(digest=digest(data),at=time.strftime('%Y-%m-%d %H:%M:%S')))
    return ('Aggiornato' if changed else 'Invariato')+' · verifica remota '+load(remote)['at']

def port_open():
    try:
        with socket.create_connection(('127.0.0.1',PORT),timeout=1):return True
    except OSError:return False
def explain(e):
    if isinstance(e,Stop):return str(e)
    if isinstance(e,HTTPError):return 'HTTP '+str(e.code)
    if isinstance(e,FileNotFoundError):return 'Manca '+Path(e.filename or '?').name
    return type(e).__name__
def log(site,message):
    row=dict(at=time.strftime('%Y-%m-%d %H:%M:%S'),status=message)
    path=APP/(site+'.history')
    try:old=load(path)
    except (OSError,ValueError):old=[]
    if not isinstance(old,list):old=[]
    try:save(path,[row]+old[:29])
    except OSError as err:print('Errore storico',site,err,flush=True)
def daemon():
    lock=(APP/'lock').open('a')
    try:pf.exclusive(lock)
    except BlockingIOError:raise SystemExit("Public agent already running.")
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
    node=None
    due={}
    save(APP/'public.ready',('0.8.0-rc1 '+str(os.getpid())).encode())
    try:
        while True:
            start=time.monotonic()
            SITES.clear();SITES.update(pf.tables(True))
            active=load(APP/'active.json')['sites']
            for s in set(due)-set(active):due.pop(s)
            enabled=[s for s in SITES if s in active and start>=due.get(s,0)]
            if not active and node is not None:
                node.terminate()
                try:node.wait(timeout=20)
                except subprocess.TimeoutExpired:node.kill();node.wait()
                node=None
            if not enabled:
                time.sleep(10);continue
            if node and node.poll() is not None:
                if node.returncode==42:
                    save(APP/'needs-update',dict(binary=digest((PUB/'bin/freenet').read_bytes())))
                node=None
            if node is None and port_open():
                for s in enabled:log(s,'Porta pubblica già occupata da un altro processo')
                time.sleep(60);continue
            if not port_open() and not node:
                marker=APP/'needs-update'
                if marker.exists() and load(marker)['binary']==digest((PUB/'bin/freenet').read_bytes()):
                    for s in enabled:log(s,'Codice 42 · aggiornare il binario Freenet pubblico')
                    time.sleep(300);continue
                # Inherit stderr so systemd-journald handles storage and rotation.
                node=subprocess.Popen([str(pf.binary(PUB/'bin/freenet')),'network','--ws-api-address','127.0.0.1','--ws-api-port',str(PORT),'--network-port','31411','--config-dir',str(PUB/'config'),'--data-dir',str(PUB/'data')],stdout=sys.stderr,stderr=sys.stderr)
                for _ in range(45):
                    if node.poll() is not None or port_open():break
                    time.sleep(1)
            for site in enabled:
                if not selected(site):continue
                due[site]=start+60*pf.registry()['sites'][site]['minutes']
                try:
                    require(node is not None and node.poll() is None and port_open(),'Attendo il nodo pubblico')
                    peers()
                    result=sync(site)
                except Exception as e:result=explain(e)
                log(site,result)
                status='remote' if 'verifica remota ' in result else 'origin' if result.startswith('Origine OK') else 'paused' if result.startswith('WordPress in pausa') else 'error'
                try:contact(site,status)
                except Exception:pass
            delay=5
            if node and node.poll() is None:
                try:node.wait(timeout=delay)
                except subprocess.TimeoutExpired:pass
            else:time.sleep(delay)
    finally:
        (APP/'public.ready').unlink(missing_ok=True)
        if node and node.poll() is None:
            node.terminate()
            try:node.wait(15)
            except subprocess.TimeoutExpired:node.kill()
def service():
    with (APP/'lock').open('a') as lock:
        try:pf.exclusive(lock)
        except BlockingIOError:return (APP/'public.ready').is_file()
    return False
def preflight(s):
    cid=identity(s)
    if (PUB/(s+'.json')).exists():
        rec=load(PUB/(s+'.json'))
        previous=APP/(s+'.last')
        expected=previous.read_bytes() if previous.exists() else seed(s)
        require(rec['contract']==cid and rec['sha256']==digest(expected),'Ricevuta inattesa per '+s)
    else:
        require(not SITES[s][3] and (APP/(s+'.fresh')).read_text()==cid and not (APP/(s+'.pending')).exists(),'Identità non confermata')
    raw,rev=job(s)
    data,titles=build(s,raw)
    save(APP/(s+'-preview.html'),data)
    print(s+' · '+str(len(titles))+' articoli')
    for t in titles:print('  •',re.sub(r'[\x00-\x1f\x7f]',' ',t))
    return digest(data)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['status','pause','resume','daemon','preview'])
    parser.add_argument('site',choices=list(SITES)+['both'],nargs='?',default='both')
    args=parser.parse_args()
    require(sys.platform.startswith('linux') or (os.name=='nt' and args.action=='status'), 'Windows preview: public delivery disabled')
    sites=list(SITES) if args.site=='both' else [args.site]
    if args.action=='daemon':daemon();return
    if args.action!='status':require(sites,'Nessun profilo pubblico preparato')
    state=APP/'active.json'
    active=load(state)['sites'] if state.exists() else []
    if args.action=='status':
        print('MR FreeMirror Public 0.8.0-rc1 · servizio', 'caricato' if service() else 'fermo','· porta 17511', 'aperta' if port_open() else 'chiusa')
        for s in sites:
            f=APP/(s+'.history')
            row=load(f)[0] if f.exists() else dict(at='',status='in attesa')
            print(s,'abilitato' if s in active else 'in pausa',row['at'],row['status'])
        return
    if args.action=='pause':
        with pf.lock():
            save(state,dict(sites=[s for s in load(state)['sites'] if s not in sites]))
        for site in sites:
            try:contact(site,'paused')
            except Exception:pass
        print('Invii successivi sospesi per',*sites)
        return
    require(all((PUB/p).exists() for p in ['bin/fdev','bin/freenet','config','data']),'Configurazione del nodo pubblico incompleta')
    APP.mkdir(exist_ok=True,mode=0o700)
    require(args.site!='both' or args.action=='preview','Indica il singolo profilo da attivare')
    prepared={s:preflight(s) for s in sites}
    if args.action=='preview':
        print('Anteprime in',APP);return
    require(service(),'Servizio non caricato')
    for s in sites:print('Anteprima HTML ·',APP/(s+'-preview.html'))
    print('I contenuti e le modifiche future saranno pubblici. Le copie possono persistere.')
    if input('Dopo aver controllato le anteprime, digita ATTIVA per avviare oppure Invio per annullare: ').strip()!='ATTIVA':
        print('Nessuna nuova attivazione.');return
    for s in sites:require(preflight(s)==prepared[s],'Contenuti cambiati. Controlla di nuovo.')
    with pf.lock():
        save(state,dict(sites=sorted(set(load(state)['sites']+sites))))
    print('Abilitato. Controlla status dopo il prossimo ciclo.')
if __name__=='__main__':
    os.umask(0o077)
    for k in ('FREENET_NODE_URL','FREENET_OPERATION_MODE'):os.environ.pop(k,None)
    try:main()
    except Exception as e:sys.exit('Interrotto · '+explain(e))
