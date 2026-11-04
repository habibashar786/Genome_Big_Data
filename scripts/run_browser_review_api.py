"""Loopback-only service for browser review; no scheduling or deployment changes."""
import json
import os
from pathlib import Path

import uvicorn

from api.config import api_settings
from scripts.validate_population_xml import sha

ROOT=Path(__file__).resolve().parents[1]


def main():
    port = int(os.environ.get('GENOMEFLOW_BROWSER_PORT', '8094'))
    if port not in {8094, 8096}:
        raise ValueError('Use a designated loopback review port')
    evidence=ROOT/os.environ.get('GENOMEFLOW_BROWSER_SNAPSHOT', '.tools/population-shapes-20261024')
    if os.environ.get('GENOMEFLOW_BROWSER_SNAPSHOT'):
        if sha(evidence/'validation_summary.json') != os.environ.get('GENOMEFLOW_BROWSER_MANIFEST_SHA256'):
            raise ValueError('Browser candidate manifest pin mismatch')
    output=ROOT/os.environ.get('GENOMEFLOW_BROWSER_OUTPUT','.tools/context-os-a11y-20261024');output.mkdir(exist_ok=True)
    api_settings.gold_root=ROOT/'.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold'
    api_settings.context_review_dir=evidence
    api_settings.context_review_manifest_sha256=sha(evidence/'validation_summary.json')
    api_settings.context_review_locus_sha256=sha(evidence/'multi_locus_investigation.json')
    api_settings.model_dir=output/'unconfigured-model'
    api_settings.analytics_root=output/'unconfigured-analytics'
    (output/'api_service.json').write_text(json.dumps({'pid':os.getpid(),'host':'127.0.0.1','port':port,
        'review_manifest_sha256':api_settings.context_review_manifest_sha256,
        'biological_evidence_manifest_sha256':api_settings.biological_evidence_manifest_sha256,
        'scientific_approval':False,'runtime_activation':False,'gate_blocked':True},indent=2))
    from api.main import app
    from fastapi import Request, HTTPException
    from fastapi.responses import JSONResponse
    @app.middleware('http')
    async def review_fault_rehearsal(request: Request, call_next):
        fault_path = output/'fault.json'
        fault = json.loads(fault_path.read_text()) if fault_path.exists() else {}
        if request.url.path.startswith('/api/v1/evidence/variant-context/'):
            if fault.get('disabled') or (fault.get('export_disabled') and request.url.path.endswith('/export')):
                return JSONResponse({'detail': 'Isolated review snapshot unavailable during recovery rehearsal.'}, status_code=503)
        return await call_next(request)
    delay_ms = int(os.environ.get('GENOMEFLOW_BROWSER_PAGE_DELAY_MS', '0'))
    if not 0 <= delay_ms <= 3000:
        raise ValueError('Review-only page delay must be between zero and 3000ms')
    if delay_ms:
        @app.middleware('http')
        async def review_page_delay(request: Request, call_next):
            if request.url.path.startswith('/api/v1/evidence/variant-context/') and request.query_params.get('offset') == '50':
                import asyncio
                await asyncio.sleep(delay_ms / 1000)
            return await call_next(request)
    @app.post('/_review/audit')
    async def record_audit(request: Request):
        if request.client.host not in {'127.0.0.1', '::1'}:
            raise HTTPException(403)
        payload = await request.body()
        if len(payload) > 8_000_000:
            raise HTTPException(413)
        data=json.loads(payload)
        import time
        name=f"browser-audit-{time.time_ns()}.json"
        (output/name).write_text(json.dumps(data,indent=2))
        return {'file': name}

    uvicorn.run(app,host='127.0.0.1',port=port)


if __name__=='__main__':main()
