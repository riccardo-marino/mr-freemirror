"""Fresh Linux installation of MR FreeMirror. No service is enabled here."""
import argparse,hashlib,json,os,platform,shutil,struct,subprocess,sys,tarfile,tempfile,urllib.request
from pathlib import Path
BASE='https://github.com/freenet/freenet-core/releases/download/v1.0.2/'
SRC=Path(__file__).resolve().parent
DEST=Path.home()/'MR-FreeMirror'
def require(ok,why):
    if not ok: raise RuntimeError(why)
def arch(machine,bits):
    machine={'arm64':'aarch64','amd64':'x86_64'}.get(machine.lower(),machine.lower())
    require(machine in ('x86_64','aarch64') and bits==64,'Requires 64-bit Linux x86_64 or ARM64 with 64-bit Python.')
    return machine
def extract(name,machine,package,target):
    trusted=json.loads((SRC/'assets.json').read_text())
    require(hashlib.sha256(package.read_bytes()).hexdigest()==trusted[package.name],'SHA-256 mismatch: '+package.name)
    with tarfile.open(package,'r:gz') as f:
        entry=f.getmember(name)
        require(entry.isfile() and entry.size<=250000000,'Unexpected archive entry')
        with f.extractfile(entry) as src,target.open('xb') as out:shutil.copyfileobj(src,out)
    with target.open('rb') as binary:h=binary.read(20)
    require(h[:6]==b'\x7fELF\x02\x01' and int.from_bytes(h[18:20],'little')=={'x86_64':62,'aarch64':183}[machine],'Wrong executable architecture')
    target.chmod(0o700)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true',help='Check the host without installing')
    parser.add_argument('--offline',type=Path,help='Directory containing the two official release archives')
    args=parser.parse_args()
    require(sys.platform.startswith('linux') and sys.version_info>=(3,9),'Requires Linux and Python 3.9+')
    require(os.getuid()!=0,'Run as your regular user, without sudo.')
    machine=arch(platform.machine(),struct.calcsize('P')*8)
    print('MR FreeMirror 0.8.0-rc1 ·',machine,'· Python',platform.python_version())
    print('Home:',DEST,'·',shutil.disk_usage(Path.home()).free//2**20,'MiB free')
    print('systemctl:',shutil.which('systemctl') or 'not installed; use foreground mode')
    require(not DEST.exists() and not DEST.is_symlink(),'Existing MR-FreeMirror directory. Nothing overwritten.')
    if args.check:return
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir=DEST.parent) as temp:
        stage=Path(temp)/'stage'
        for part in ['bin','private','config','data','profiles','public/config','public/data','public/automatic','systemd']:
            (stage/part).mkdir(parents=True,exist_ok=True)
        for name in ['fdev','freenet']:
            fname=f'{name}-{machine}-unknown-linux-musl.tar.gz'
            package=(args.offline or Path(temp))/fname
            if not args.offline:
                print('Downloading',fname,flush=True)
                with urllib.request.urlopen(BASE+fname,timeout=100) as response,package.open('xb') as f:
                    shutil.copyfileobj(response,f)
            exe=stage/'bin'/name
            extract(name,machine,package,exe)
            subprocess.run([str(exe),'--version'],check=True,timeout=20)
        (stage/'public/bin').symlink_to('../bin',target_is_directory=True)
        for name in ('agent.py','manage.py','profiles.py','smoke.py','trial.py','README.md','LICENSE','LEGGIMI.txt'):
            shutil.copyfile(SRC/name,stage/name)
        shutil.copyfile(SRC/'public_agent.py',stage/'public/automatic/public_agent.py')
        for f in (SRC/'systemd').glob('*.service'):shutil.copyfile(f,stage/'systemd'/f.name)
        for name,obj in [('settings.json',dict(port=17510)),('publishers.json',dict(schema=1,primary=None,sites={})),('public/automatic/active.json',dict(sites=[]))]:
            (stage/name).write_text(json.dumps(obj))
        stage.rename(DEST)
    print('Installed. Both services are stopped. Public delivery is disabled.')
    print('Next: python3 ~/MR-FreeMirror/smoke.py')
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('Installation stopped: '+str(e))
