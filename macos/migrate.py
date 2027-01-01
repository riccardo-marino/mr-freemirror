"""Upgrade an existing pair of macOS agents. No public calls during preflight."""
import ast,sys,time,plistlib,os,subprocess,fcntl,json,tempfile,shutil,re,socket
from pathlib import Path
import profiles as pf
from profiles import ROOT,APP,check,write,load,sha
HERE=Path(__file__).resolve().parent
OLD=['e00f5d84bf5b72328c9d8bdec4778c38ea640c372e215c8ad9e8635d4d69eb2d','88cb288ea9f6178146c892fa2a67828382672cdf4d7689b61c4343b8c7a421cf']
SCRIPTS=[ROOT/'agent.py',APP/'public_agent.py']
STATE=APP/'active.json'
BACK=ROOT/'backup-before-060'
LABEL='it.riccardomarino.freemirror'
DOMAIN='gui/'+str(os.getuid())
def service(i):return LABEL+('.public' if i else '')
def plist(i):return Path.home()/'Library/LaunchAgents'/(service(i)+'.plist')
def table(f):
    for stmt in ast.parse(f.read_bytes()).body:
        if isinstance(stmt,ast.Assign) and getattr(stmt.targets[0],'id',None)=='SITES':return ast.literal_eval(stmt.value)
    raise ValueError('Configurazione precedente non trovata')
def keys(binary):
    return dict(re.findall(r'(?m)^([a-z0-9_-]+)\s+([A-Za-z0-9]{43,44})\s*$',subprocess.check_output([str(binary),'website','list'],timeout=25,text=True,stderr=subprocess.PIPE)))
def prepare():
    check([sha(f.read_bytes()) for f in SCRIPTS]==OLD,'Servono Agent 0.4.0 e Public 0.5.1 originali')
    local,public=map(table,SCRIPTS)
    cfg=load(ROOT/'settings.json')
    primary=next(s for s,x in local.items() if x==(cfg['endpoint'],cfg['key']))
    reg=dict(schema=1,primary=primary,sites={})
    layouts={}
    lk=keys(ROOT/'bin/fdev');pk=keys(ROOT/'public/bin/fdev')
    for s,(url,k) in local.items():
        d=ROOT if s==primary else ROOT/'profiles'/s
        a=cfg if d==ROOT else load(d/'profile.json')
        secret=(ROOT/'agent.token').read_text().strip() if d==ROOT else a['token']
        check(re.fullmatch('[a-f0-9]{64}',secret) and a['endpoint']==url and lk.get(k)==a['contract'],'Chiave locale o abbinamento non valido · '+s)
        c=dict(endpoint=url,local=dict(key=k,contract=a['contract']),minutes=5,title=url.split('/')[2],language='it')
        reg['sites'][s]=c
        if s in public:
            up,key,cid,seed=public[s]
            check(up==url and pk.get(key)==cid and sha((APP/(s+'.html')).read_bytes())==seed,'Archivio o chiave pubblica inattesi · '+s)
            check(not (APP/(s+'.pending')).exists(),'Invio in sospeso · riprova dopo la verifica')
            last=(APP/(s+'.last')).read_bytes()
            r=load(ROOT/'public'/(s+'.json'))
            check(r['contract']==cid and r['sha256']==sha(last),'Ricevuta inattesa · '+s)
            c['title']=re.search('<h1>([^<]+)</h1>',last.decode()).group(1)
            raw=json.dumps(pf.split(last.decode()),ensure_ascii=False).encode()
            layouts[APP/(s+'.layout')]=raw
            c['public']=dict(key=key,contract=cid,seed=seed,layout=sha(raw))
    pf.validate(reg)
    check(set(load(STATE)['sites'])<=set(public) and set(public)<=set(local),'Piano pubblico sconosciuto')
    original=pf.registry
    try:
        pf.registry=lambda:reg
        import public_agent as pa
        with tempfile.TemporaryDirectory() as work:
            pf.APP=Path(work)
            for path,b in layouts.items():write(pf.APP/path.name,b)
            for s in public:
                raw=(pf.folder(s)/'verified.html').read_bytes()
                b,t=pa.build(s,raw)
                check(b==(APP/(s+'.last')).read_bytes(),'Articoli diversi dall’ultima edizione · attendi la sincronizzazione di '+s)
                print(s,len(t),'articoli · HTML identico ·',public[s][2])
    finally:pf.registry=original;pf.APP=APP
    print(primary,'· solo locale')
    return reg,layouts
def launch(*args):
    try:return subprocess.run(['launchctl',*args],capture_output=True,timeout=45).returncode==0
    except subprocess.TimeoutExpired:raise ValueError('Timeout launchctl · '+args[0])
def loaded(i):return launch('print',DOMAIN+'/'+service(i))
def stop(i):
    if loaded(i):launch('bootout',DOMAIN+'/'+service(i))
    for _ in range(50):
        if not loaded(i):
            if i:return
            try:
                with socket.create_connection(('127.0.0.1',int(load(ROOT/'settings.json')['port'])),timeout=.4):pass
            except OSError:return
        time.sleep(.5)
    raise ValueError('Servizio occupato · '+service(i))
def start(i,new):
    marker=APP/'public.ready' if i else ROOT/'agent.ready'
    marker.unlink(missing_ok=True)
    if not loaded(i):check(launch('bootstrap',DOMAIN,str(plist(i))),'Bootstrap fallito · '+service(i))
    if not new:return
    for _ in range(55):
        if marker.exists() and marker.read_text().startswith('0.6.0 ') and loaded(i):return
        time.sleep(1)
    raise ValueError('Avvio non confermato · '+service(i))
def backup():
    if not BACK.exists():
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            d=Path(temp)/'old';d.mkdir()
            for f in SCRIPTS+[STATE]:write(d/f.name,f.read_bytes())
            d.rename(BACK)
    check([sha((BACK/f.name).read_bytes()) for f in SCRIPTS]==OLD,'Backup non valido')
def restore_files():
    for f in SCRIPTS:write(f,(BACK/f.name).read_bytes())
def main(action):
    check(action in ('check','upgrade','rollback'),'Usa Verifica, Aggiorna o Ripristina')
    check(sys.platform=='darwin','Richiesto macOS')
    for i,f in enumerate(SCRIPTS):
        job=plistlib.loads(plist(i).read_bytes())
        check(job['Label']==service(i) and job['ProgramArguments']==['/usr/bin/python3','-u',str(f)]+(['daemon'] if i else []),'LaunchAgent inatteso')
    undo=action=='rollback'
    if not undo and all(f.read_bytes()==(HERE/f.name).read_bytes() for f in SCRIPTS):
        pf.registry();print('0.6.0 già installata.');return
    if undo:
        check(BACK.is_dir(),'Backup mancante')
        backup()
        valid=set(table(BACK/'public_agent.py'))
        check(set(load(STATE)['sites'])<=valid,'Sospendi prima i nuovi profili pubblici')
        check(all(f.read_bytes()==(HERE/f.name).read_bytes() for f in SCRIPTS),'Versione corrente inattesa')
    else:
        for name in ('agent.py','public_agent.py','profiles.py','manage.py'):compile((HERE/name).read_bytes(),name,'exec')
        reg,layouts=prepare()
        if action=='check':return
        check(not pf.FILE.exists(),'Registro già presente. Verifica prima di sovrascrivere.')
        for name in ('profiles.py','manage.py'):
            check(not (ROOT/name).exists(),'File già presente · '+name)
        backup()
    check(all(loaded(i) for i in (0,1)),'Avvia prima entrambi i servizi')
    old=STATE.read_bytes()
    check(not list(APP.glob('*.pending')),'Invio in corso, riprova più tardi')
    created=[]
    try:
        write(STATE,dict(sites=[]))
        time.sleep(2)
        check(not list(APP.glob('*.pending')),'Invio in corso, riprova più tardi')
        stop(1);stop(0)
        check(not list(APP.glob('*.pending')),'Controlla le ricevute')
        if undo:
            restore_files()
        else:
            reg,layouts=prepare()
            for path,b in {**layouts,pf.FILE:reg,ROOT/'profiles.py':(HERE/'profiles.py').read_bytes(),ROOT/'manage.py':(HERE/'manage.py').read_bytes()}.items():
                check(not path.exists(),'File già presente · '+path.name)
                write(path,b);created.append(path)
            for f in SCRIPTS:write(f,(HERE/f.name).read_bytes())
        start(0,not undo);start(1,not undo)
    except BaseException:
        print('Migrazione interrotta. Ripristino della versione di partenza…')
        stop(1);stop(0)
        if undo:
            for f in SCRIPTS:write(f,(HERE/f.name).read_bytes())
        else:
            restore_files()
            for path in created:path.unlink(missing_ok=True)
        start(0,False);start(1,False)
        raise
    finally:write(STATE,old)
    if undo:
        d=Path(tempfile.mkdtemp(prefix='saved-060-',dir=ROOT))
        for f in [pf.FILE,ROOT/'profiles.py',ROOT/'manage.py',*APP.glob('*.layout')]:
            if f.exists():f.rename(d/f.name)
        print('Ripristinati gli agenti precedenti. Profili 0.6 conservati in',d)
    else:print('Agenti 0.6.0 avviati. Piano pubblico ripristinato.')
if __name__=='__main__':
    os.umask(0o077)
    for k in ('FREENET_NODE_URL','FREENET_OPERATION_MODE'):os.environ.pop(k,None)
    try:
        with pf.lock():main(sys.argv[1])
    except FileNotFoundError as e:sys.exit('File richiesto assente · '+str(e.filename))
    except Exception as e:sys.exit('Interrotto · '+(str(e) if isinstance(e,(ValueError,OSError)) else type(e).__name__))
