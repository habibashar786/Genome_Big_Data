"""Refresh supported-repository evidence and an unsigned per-advisory review queue."""
import collections
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.tools/context-combined-os-20261026'


def main():
    images={'api':'genomeflow-context-api:followup-final-20261025',
            'frontend':'genomeflow-context-frontend:security-a11y-20261026'}
    checks={'api':'apt-get update && apt-get -s upgrade && apt-cache policy zlib1g libc6 libssl3t64 && dpkg-query -W',
            'frontend':'apk update && apk version -l "<" && apk policy musl && apk info -v'}
    identities={}
    for kind,image in images.items():
        identities[kind]=subprocess.check_output(['docker','image','inspect',image,'--format','{{.Id}}'],text=True).strip()
        args=['docker','run','--rm','--user','0:0','--entrypoint','sh',identities[kind],'-c',checks[kind]]
        p=subprocess.run(args,capture_output=True,text=True,timeout=240)
        (OUT/(kind+'-repository-check.txt')).write_text(p.stdout+'\nSTDERR:\n'+p.stderr,encoding='utf-8')
        (OUT/(kind+'-repository-check.command.json')).write_text(json.dumps({'args':args,'returncode':p.returncode},indent=2))
        if p.returncode:raise RuntimeError(kind+' supported repository check failed')
    queue=[]
    for kind in images:
        rules=json.loads((OUT/(kind+'.sarif.json')).read_text())['runs'][0]['tool']['driver']['rules']
        for r in rules:
            p=r['properties']
            queue.append({'candidate':kind,'image_id':identities[kind],'cve':r['id'],
              'packages':p['purls'],'severity':p['cvssV3_severity'],'affected_range':p['affected_version'],
              'scanner_fixed_version':p['fixed_version'],'scanner_reference':r['helpUri'],
              'vendor_reference':('https://security-tracker.debian.org/tracker/'+r['id']) if kind=='api'
                    else 'https://security.alpinelinux.org/vuln/'+r['id'],
              'review_note':'No automatic not-affected conclusion. Confirm source/binary applicability, exposure and supported remedy; named independent disposition required.',
              'reviewer':None,'decision':None,'risk_accepted':False,'suppressed':False})
    summary={'candidate_image_ids':identities,'advisories':len(queue),
      'severity':dict(collections.Counter(r['severity'] for r in queue)),
      'candidate_counts':dict(collections.Counter(r['candidate'] for r in queue)),
      'scientific_approval':False,'gate_blocked':True,
      'special_review':{'CVE-2026-85091':'Debian tracker lists trixie vulnerable while its description names upstream 1.3.1.2–1.3.2; preserve discrepancy for qualified review. Do not mix unstable packages into supported runtime.',
        'CVE-2026-107891':'Scanner names musl r6 fixed; supported Alpine repository still must be checked. Severity unspecified; unavailable vendor page is not evidence of absence.'}}
    (OUT/'os-advisory-review-queue.json').write_text(json.dumps(queue,indent=2))
    (OUT/'os-review-summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':main()
