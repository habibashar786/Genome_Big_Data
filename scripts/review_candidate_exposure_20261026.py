"""Bounded import inventory, never an automatic advisory applicability waiver."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.tools/context-background-os-20261026'
CODE = '''import ast,json,pathlib,zlib
root=pathlib.Path('/app')
hits=[]
count=0
for name in ['api','ml','analytics','data_quality','data_ingestion']:
 for p in (root/name).rglob('*.py'):
  count+=1
  for n in ast.walk(ast.parse(p.read_text())):
   modules=[a.name for a in n.names] if isinstance(n,ast.Import) else [n.module or ''] if isinstance(n,ast.ImportFrom) else []
   for module in modules:
    if module.split('.')[0] in ['tarfile','shutil','subprocess','ctypes']:
     hits.append(dict(path=str(p),line=n.lineno,module=module))
print(json.dumps(dict(python_zlib_runtime=zlib.ZLIB_RUNTIME_VERSION,files_parsed=count,
 imports_requiring_review=hits,
 scope='First-party Python imports only; not proof of native-library reachability or non-applicability.'),indent=2))
'''

def main():
    args=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL',
          '--security-opt','no-new-privileges:true','--entrypoint','python',
          'genomeflow-context-api:followup-final-20261025','-c',CODE]
    p=subprocess.run(args,capture_output=True,text=True,timeout=60)
    (OUT/'candidate-exposure-review.txt').write_text(p.stdout+'\nSTDERR:\n'+p.stderr)
    (OUT/'candidate-exposure-review.command.json').write_text(json.dumps(dict(args=args,returncode=p.returncode),indent=2))
    assert p.returncode == 0
    (OUT/'candidate-exposure-review.json').write_text(json.dumps(json.loads(p.stdout),indent=2))
    print(p.stdout)

if __name__ == '__main__':
    main()
