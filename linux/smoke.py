"""Offline-only integration test. Runs a disposable local peer and two test contracts."""
import json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
def expect(test,msg):
    if not test:raise RuntimeError(msg)
def exercise(tmp, duration=0, report=None):
    source=Path(__file__).resolve().parent
    os.environ.update(HOME=str(tmp),XDG_DATA_HOME=str(tmp/'data'),XDG_CACHE_HOME=str(tmp/'cache'))
    for k in ('FREENET_NODE_URL','FREENET_OPERATION_MODE'):os.environ.pop(k,None)
    root=tmp/'MR-FreeMirror'
    for d in ('config','data','private','public/automatic'):(root/d).mkdir(parents=True)
    if os.name=='nt':
        import shutil
        os.environ['USERPROFILE']=str(tmp)
        for d in ('bin','public/bin'):
            shutil.copytree(source/'bin',root/d)
    else:
        for d in ('bin','public/bin'):(root/d).symlink_to(source/'bin',target_is_directory=True)
    sys.path.insert(0,str(source/'public/automatic'))
    import profiles as p
    expect(p.ROOT == root, 'Unsafe test directory')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    p.write(root/'settings.json',dict(port=port))
    p.write(p.FILE,dict(schema=1,primary=None,sites={}))
    state=p.APP/'active.json'
    p.write(state,dict(sites=[]))
    import manage,agent
    if os.name=='nt':
        from win_test import test_key
        manage.newkey=test_key(manage.newkey)
    def job(token,site,**args):
        if outage and site=='sample':
            raise TimeoutError('simulated outage')
        if 'status' in args:return dict(received=True)
        return dict(mode='auto',rev='sample',digest=p.sha(raw),html=raw.decode())
    outage=False
    raw=b'<!doctype html><html><body><header>Demo</header><main><article><time>2026-12-31</time><h2>First</h2><details open><summary>Read</summary><p>Offline test.</p></details></article></main></body></html>'
    def command(action, site='sample'):
        with patch.object(sys,'argv',['manage.py',action,site]):manage.main()
    agent.send=job
    with patch('builtins.input',side_effect=['https://example.org/wp-admin/admin-post.php','Demo','en']),patch.object(manage.getpass,'getpass',lambda _:'a'*64):
        command('add')
    with patch('builtins.input',side_effect=['https://second.example.org/wp-admin/admin-post.php','Second','it']),patch.object(manage.getpass,'getpass',lambda _:'b'*64):
        command('add','second')
    expect(not dict(p.tables(True)),'Unexpected public profile')
    command('prepare')
    expect(p.load(state)['sites']==[],'Public delivery was not paused')
    import public_agent as pa
    pa.PORT=port
    pa.peers=lambda:None
    pa.contact=lambda s:dict(public_api=1,**job('',s))
    read=pa.read
    def loopback(url):
        return read('http://127.0.0.1:'+str(port)+'/v1/contract/web/'+pa.SITES['sample'][2]+'/')
    pa.read=loopback
    print('Local isolated peer ·',port,flush=True)
    node=subprocess.Popen([str(p.binary(root/'bin/freenet')),'local','--ws-api-address','127.0.0.1','--ws-api-port',str(port),'--config-dir',str(root/'config'),'--data-dir',str(root/'data'),'--skip-load-from-network'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(90):
            if agent.ready() or node.poll() is not None:break
            time.sleep(.5)
        expect(node.poll() is None and agent.ready(),'Disposable peer failed to start')
        p.write(state,dict(sites=['sample']))
        def status(site):
            return p.load(p.folder(site)/'history.json')[0]['status']

        for idx,want in enumerate(('Aggiornato','Invariato','Aggiornato')):
            if idx==2:
                time.sleep(2)
                raw=raw.replace(b'First',b'Second')
            agent.poll(node)
            expect(p.load(p.folder('sample')/'history.json')[0]['status']=='ok','Local edition failed')
            result=pa.sync('sample')
            expect(result.startswith(want+' · verifica remota'),result)
            print('Local test contract ·',want,flush=True)
        # An unreachable WordPress endpoint must not block other profiles.
        outage=True
        agent.poll(node)
        expect(status('sample')=='TimeoutError' and status('second')=='ok','Isolation failed')
        outage=False  # WordPress responds again, but local verification is stale.
        try:
            pa.job('sample')
        except pa.Stop:
            pass
        else:
            raise RuntimeError('Stale local state accepted')
        agent.poll(node)
        expect(status('sample')==status('second')=='ok','Recovery failed')
        print('PASS: isolated outage, stale edition blocked, both sites recovered',flush=True)
        if duration:
            started=time.monotonic()
            count=0
            peak=0
            while True:
                expect(node.poll() is None and agent.ready(),'Peer stopped')
                agent.poll(node)
                expect(status('sample')==status('second')=='ok','Local readback failed')
                expect(pa.sync('sample').startswith('Invariato'),'Unexpected change')
                count+=1
                elapsed=time.monotonic()-started
                rss=Path(f'/proc/{node.pid}/status').read_text()
                peak=max(peak,next((int(l.split()[1]) for l in rss.splitlines() if l.startswith('VmRSS:')),0))
                report(elapsed,count,peak)
                if elapsed>=duration:break
                time.sleep(min(300,duration-elapsed))
    finally:
        if node.poll() is None:
            node.terminate()
            try:node.wait(15)
            except subprocess.TimeoutExpired:node.kill();node.wait()
if __name__=='__main__':
    os.umask(0o077)
    if os.name=='nt':
        from win_test import isolated_test
        isolated_test(exercise)
    else:
        with tempfile.TemporaryDirectory() as d:exercise(Path(d))
    print('PASS · local only. WordPress, peers and gateway simulated. No public upload.')
