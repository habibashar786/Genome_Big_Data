"""Verify the cache-policy derivative preserves the previously tested UI assets."""
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.tools/context-background-os-20261026'

def main():
    rows={}
    for kind,tag in [('prior','security-a11y-20261026'),('fixed','cache-errors-20261026')]:
        image='genomeflow-context-frontend:'+tag
        identity=subprocess.check_output(['docker','image','inspect',image,'--format','{{.Id}}'],text=True).strip()
        layers=json.loads(subprocess.check_output(['docker','image','inspect',image,'--format','{{json .RootFS.Layers}}'],text=True))
        hashes=subprocess.check_output(['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--entrypoint','sh',identity,'-c','find /usr/share/nginx/html -type f -exec sha256sum {} +'],text=True)
        rows[kind]=dict(image_id=identity,layers=layers,static_file_hashes=sorted(hashes.splitlines()))
    assert rows['prior']['static_file_hashes']==rows['fixed']['static_file_hashes']
    assert rows['fixed']['layers'][:-1]==rows['prior']['layers']
    rows['assets_identical']=True
    rows['added_layers']=1
    (OUT/'frontend-derivative-verification.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps(dict(files=len(rows['fixed']['static_file_hashes']),assets_identical=True,added_layers=1)))

if __name__=='__main__':
    main()
