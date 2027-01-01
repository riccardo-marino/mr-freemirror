"""Offline-only integration test. Runs a disposable local peer and two test contracts."""
import json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
def expect(test,msg):
    if not test:raise RuntimeError(msg)
def exercise(tmp):
    source=Path(__file__).resolve().parent
    os.environ.update(HOME=str(tmp),XDG_DATA_HOME=str(tmp/'data'),XDG_CACHE_HOME=str(tmp/'cache'))
    for k in ('FREENET_NODE_URL','FREENET_OPERATION_MODE'):os.environ.pop(k,None)
    root=tmp/'MR-FreeMirror'
    for d in ('config','data','private','public/automatic'):(root/d).mkdir(parents=True)
    for d in ('bin','public/bin'):(root/d).symlink_to(source/'bin',target_is_directory=True)
    sys.path.insert(0,str(source/'public/automatic'))
    import profiles as p
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    p.write(root/'settings.json',dict(port=port))
    p.write(p.FILE,dict(schema=1,primary=None,sites={}))
    state=p.APP/'active.json'
    p.write(state,dict(sites=[]))
    import manage,agent
    def job(token,site,**args):
        if 'status' in args:return dict(received=True)
        return dict(mode='auto',rev='sample',digest=p.sha(raw),html=raw.decode())
    raw=b'<!doctype html><html><body><header>Demo</header><main><article><time>2026-12-31</time><h2>First</h2><details open><summary>Read</summary><p>Offline test.</p></details></article></main></body></html>'
    def command(action):
        with patch.object(sys,'argv',['manage.py',action,'sample']):manage.main()
    agent.send=job
    with patch('builtins.input',side_effect=['https://example.org/wp-admin/admin-post.php','Demo','en']),patch.object(manage.getpass,'getpass',lambda _:'a'*64):
        command('add')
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
    node=subprocess.Popen([str(root/'bin/freenet'),'local','--ws-api-address','127.0.0.1','--ws-api-port',str(port),'--config-dir',str(root/'config'),'--data-dir',str(root/'data'),'--skip-load-from-network'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(90):
            if agent.ready() or node.poll() is not None:break
            time.sleep(.5)
        expect(node.poll() is None and agent.ready(),'Disposable peer failed to start')
        p.write(state,dict(sites=['sample']))
        for idx,want in enumerate(('Aggiornato','Invariato','Aggiornato')):
            if idx==2:
                time.sleep(2)
                raw=raw.replace(b'First',b'Second')
            agent.poll(node)
            expect(p.load(p.folder('sample')/'history.json')[0]['status']=='ok','Local edition failed')
            result=pa.sync('sample')
            expect(result.startswith(want+' · verifica remota'),result)
            print('Local test contract ·',want,flush=True)
    finally:
        if node.poll() is None:
            node.terminate()
            try:node.wait(15)
            except subprocess.TimeoutExpired:node.kill();node.wait()
if __name__=='__main__':
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as d:exercise(Path(d))
    print('PASS · local only. WordPress, peers and gateway simulated. No public upload.')
