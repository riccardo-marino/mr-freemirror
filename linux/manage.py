"""Manage local profiles. Only an explicit resume in the public agent authorizes distribution."""
import argparse,getpass,subprocess,sys,os,re
import profiles as p
from profiles import ROOT,APP,check,write
def newkey(binary,name):
    def run(*cmd):return subprocess.check_output([str(p.binary(binary)),'website',*cmd],text=True,timeout=35,stderr=subprocess.PIPE)
    def keys():return dict(re.findall(r'(?m)^([a-z0-9_-]+)\s+([A-Za-z0-9]{43,44})\s*$',run('list')))
    check(name not in keys(),'Nome chiave già in uso. Scegli un altro ID.')
    run('init',name)
    return dict(key=name,contract=keys()[name])
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['list','add','pair','interval','prepare'])
    parser.add_argument('site',nargs='?')
    args=parser.parse_args()
    reg=p.registry();sites=reg['sites'];s=args.site
    if args.action=='list':
        for name,c in sites.items():
            print(name,c['title'],c['endpoint'],'·',c['minutes'],'min ·',c.get('public',{}).get('contract','solo locale'))
        return
    check(s,'Specifica un ID');p.valid_id(s)
    if args.action=='add':
        check(s not in sites and not (ROOT/'profiles'/s).exists() and not (ROOT/'public'/(s+'.json')).exists() and not list(APP.glob(s+'.*')),'Profilo già presente')
        url=input('Endpoint HTTPS completo di /wp-admin/admin-post.php: ').strip()
        p.endpoint(url)
        check(all(c['endpoint']!=url for c in sites.values()),'Endpoint già presente')
        title=input('Nome della testata: ').strip()
        lang=input('Lingua del modello pubblico (it/en): ').strip()
        check(lang in ('it','en') and 1<=len(title)<=120,'Dati non validi')
        c=dict(endpoint=url,title=title,language=lang,minutes=5)
    else:
        check(s in sites,'Profilo inesistente')
        c=sites[s]
    if args.action in ('add','pair'):
        import agent
        agent.SITES[s]=(c['endpoint'],'')
        print('WordPress ·',c['endpoint'])
        token=getpass.getpass('Codice WordPress (invisibile): ').strip()
        check(agent.send(token,s,up=0).get('mode') in ('manual','off','auto'),'Risposta inattesa')
        if args.action=='add':
            c['local']=newkey(ROOT/'bin/fdev','mrfm-'+s+'-lab')
            sites[s]=c
        if s==reg['primary']:write(ROOT/'agent.token',token.encode())
        else:
            d=ROOT/'profiles'/s
            d.mkdir(mode=0o700,parents=True,exist_ok=True)
            write(d/'profile.json',dict(endpoint=c['endpoint'],contract=c['local']['contract'],token=token))
    if args.action=='interval':
        c['minutes']=int(input('Minuti tra i controlli pubblici (5–1440): '))
    if args.action=='prepare':
        check(not c.get('public') and s not in p.load(APP/'active.json')['sites'] and not (APP/(s+'.last')).exists() and not (APP/(s+'.pending')).exists() and not (ROOT/'public'/(s+'.json')).exists(),'Profilo già configurato o stato incerto')
        c['public']=newkey(ROOT/'public/bin/fdev','mrfm-'+s+'-public')
        write(APP/(s+'.fresh'),c['public']['contract'].encode())
        print('Nuovo contratto in pausa ·',c['public']['contract'])
    write(p.FILE,p.validate(reg))
    print('Profilo aggiornato ·',s)
if __name__=='__main__':
    os.umask(0o077)
    for k in ('FREENET_NODE_URL','FREENET_OPERATION_MODE'):os.environ.pop(k,None)
    try:
        with p.lock():main()
    except Exception as e:sys.exit(str(e) if isinstance(e,ValueError) else type(e).__name__)
