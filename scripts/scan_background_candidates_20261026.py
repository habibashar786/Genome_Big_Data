"""Unfiltered local candidate scans under existing Scout metadata approval."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.tools/context-background-os-20261026'

def main():
    images = {'api':'genomeflow-context-api:followup-final-20261025',
              'frontend-fixed':'genomeflow-context-frontend:cache-errors-20261026'}
    identities = {}
    for kind, image in images.items():
        identity = subprocess.check_output(['docker','image','inspect',image,'--format','{{.Id}}'],text=True).strip()
        identities[kind] = identity
        dest = OUT / (kind+'-fresh.sarif.json')
        assert not dest.exists(), 'Preserve completed scans'
        args = ['docker','scout','cves','--format','sarif','--output',str(dest),'local://'+identity]
        result = subprocess.run(args,capture_output=True,text=True,timeout=240)
        (OUT/(kind+'-fresh-scan.log')).write_text(result.stdout+'\nSTDERR:\n'+result.stderr,encoding='utf-8')
        (OUT/(kind+'-fresh-scan-result.json')).write_text(json.dumps(dict(args=args,returncode=result.returncode,unfiltered=True),indent=2))
        assert result.returncode == 0
    (OUT/'fresh-scan-images.json').write_text(json.dumps(identities,indent=2))
    print(json.dumps(identities))

if __name__ == '__main__':
    main()
