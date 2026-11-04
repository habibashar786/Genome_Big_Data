"""Negative boundary probes on isolated localhost candidates; no credentials."""
import http.client
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

OUT=Path(os.environ['GENOMEFLOW_REVIEW_OUTPUT'])
BASE=os.environ.get('GENOMEFLOW_REVIEW_BASE','http://frontend')


def request(path,method='GET',headers=None,body=None):
    target=urlsplit(BASE)
    connection=http.client.HTTPConnection(target.hostname,target.port or 80,timeout=30)
    try:
        connection.request(method,path,body=body,headers={'Host':'127.0.0.1',**(headers or {})})
        response=connection.getresponse(); payload=response.read()
        return {'path':path,'method':method,'status':response.status,
                'headers':dict(response.getheaders()),'body_bytes':len(payload),
                'body_sample':payload[:180].decode(errors='replace')}
    finally: connection.close()


def main():
    cases=[('/.env',404),('/.env.production',404),('/.git/config',404),('/%2eenv',404),
           ('/api/../.env',404),('/api/v1/evidence/variant-context/not-numeric',422)]
    results=[]
    def checked(row,expected):
        row['expected_status']=expected;results.append(row)
        assert row['status']==expected, row
        h={k.lower():v for k,v in row['headers'].items()}
        assert h.get('x-content-type-options')=='nosniff'
        assert h.get('cache-control')=='no-store'
        assert 'traceback' not in row['body_sample'].lower()
    try:
        for path,expected in cases: checked(request(path),expected)
        checked(request('/api/v1/knowledge/ask',method='POST',headers={'Content-Type':'application/json'},body='{'),422)
        checked(request('/api/v1/knowledge/ask',method='POST',headers={'Content-Type':'application/json'},body='x'*(1024*1024+1)),413)
        checked(request('/api/v1/evidence/variant-context/39353',method='TRACE'),405)
        invalid=request('/api/v1/evidence/variant-context/39353',headers={'X-Request-ID':'x'*300})
        checked(invalid,200)
        assert re.fullmatch('[a-f0-9]{32}',{k.lower():v for k,v in invalid['headers'].items()}['x-request-id'])
        spoof=request('/api/v1/evidence/variant-context/39353',headers={'X-Forwarded-Host':'untrusted.example','X-Forwarded-Proto':'https'})
        checked(spoof,200)
        assert 'strict-transport-security' not in {k.lower() for k in spoof['headers']}
        # The internal HTTP/no-auth boundary is measured and remains restricted,
        # never mislabeled as external TLS or identity acceptance.
        write={'scope':'isolated internal HTTP candidate','negative_cases_passed':True,'cases':results,
               'external_release_ready':False,'observed_boundary':{'unauthenticated_context_get_status':invalid['status'],
               'transport':'HTTP internal bridge; no TLS tested','identity_and_rate_limit_acceptance':False},
               'gate_blocked':True,'scientific_approval':False}
        (OUT/'local-security-negative.json').write_text(json.dumps(write,indent=2))
        print(json.dumps({'negative_cases':len(results),'passed':True,'external_release_ready':False}))
    except BaseException:
        (OUT/'local-security-negative-failed.json').write_text(json.dumps(results,indent=2))
        raise


if __name__=='__main__': main()
