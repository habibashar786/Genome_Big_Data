"""Review isolated least-privilege candidates; never change active deployment."""
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.tools/context-security-a11y-20261026'
PROJECT = 'genomeflow-context-security-20261026'
FRONTEND_IMAGE = None


def write(name, data):
    (OUT/name).write_text(json.dumps(data,indent=2),encoding='utf-8')


def run(label,*args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=240)
    (OUT/(label+'.txt')).write_text(p.stdout+'\nSTDERR:\n'+p.stderr,encoding='utf-8')
    write(label+'.command.json',{'args':args,'returncode':p.returncode})
    if p.returncode: raise RuntimeError(label+' failed; see preserved evidence')
    return p.stdout.strip()


def compose(label,*args):
    return run(label,'docker','compose','-p',PROJECT,'-f',str(OUT/'compose.json'),*args)


def live():
    ids=subprocess.check_output(['docker','ps','-q'],text=True).split()
    data=json.loads(subprocess.check_output(['docker','inspect',*ids],text=True))
    return [{'name':r['Name'],'id':r['Id'],'image':r['Image'],'started':r['State']['StartedAt'],
             'ports':r['HostConfig']['PortBindings']} for r in data if not r['Name'].startswith('/'+PROJECT)]


def main():
    OUT.mkdir(exist_ok=True)
    assert not (OUT/'security-complete.json').exists(), 'Do not overwrite completed review'
    before=live();write('live-before.json',before)
    cfg=json.loads((ROOT/'.tools/context-soak-20261026/compose.json').read_text())
    if FRONTEND_IMAGE:
        cfg['services']['frontend']['image']=subprocess.check_output(
            ['docker','image','inspect',FRONTEND_IMAGE,'--format','{{.Id}}'],text=True).strip()
    cfg['services']['runner']['volumes'][1]['source']=str(OUT)
    cfg['services']['frontend']['user']='101:101'
    cfg['services']['frontend']['cap_drop']=['ALL']
    cfg['services']['frontend']['tmpfs']=['/tmp:mode=1777','/var/cache/nginx:mode=1777','/var/run:mode=1777']
    write('compose.json',cfg)
    shutil.copy2(ROOT/'.tools/context-soak-20261026/reference-fixture.json',OUT/'reference-fixture.json')
    try:
        compose('start','up','-d','api','frontend')
        script="import time,urllib.request\nfor n in range(90):\n try:\n  assert urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2).status==200\n  break\n except Exception: time.sleep(1)\nelse: raise RuntimeError('not ready')"
        compose('ready','exec','-T','api','python','-c',script)
        compose('nginx-configuration','exec','-T','frontend','nginx','-t')
        compose('frontend-identity','exec','-T','frontend','sh','-c','id; cat /proc/1/status')
        compose('accepted-security','run','--rm','--no-deps','runner','probe','--label','accepted-security')
        compose('fixtures','run','--rm','--no-deps','runner','fixtures')
        ids=compose('ids','ps','-q').split()
        rows=json.loads(subprocess.check_output(['docker','inspect',*ids],text=True))
        runtime=[{'name':r['Name'],'image':r['Image'],'user':r['Config'].get('User',''),
                  'security_opt':r['HostConfig']['SecurityOpt'],'cap_drop':r['HostConfig']['CapDrop'],
                  'read_only':r['HostConfig']['ReadonlyRootfs'],'privileged':r['HostConfig']['Privileged'],
                  'ports':r['HostConfig']['PortBindings'],'mounts':r['Mounts']} for r in rows]
        write('runtime-security.json',runtime)
        assert all(r['read_only'] and not r['privileged'] and not r['ports'] for r in runtime)
        assert all('ALL' in r['cap_drop'] and 'no-new-privileges:true' in r['security_opt'] for r in runtime)
        assert all(r['user'] in ['101:101','appuser'] for r in runtime)
        compose('logs','logs','--no-color')
    finally:
        compose('cleanup','down','--remove-orphans')
        after=live();write('live-after.json',after)
        assert sorted(before,key=lambda r:r['id'])==sorted(after,key=lambda r:r['id'])
    write('security-complete.json',{'complete':True,'gate_blocked':True,'scientific_approval':False,
          'independent_security_approval':False,'scope':'local isolated candidate; not external TLS/auth/rate-limit acceptance'})
    print('Non-root/capability-free frontend and API checks passed; active services unchanged.',flush=True)


if __name__=='__main__': main()
