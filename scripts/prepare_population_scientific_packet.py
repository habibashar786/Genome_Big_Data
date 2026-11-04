"""Export unsigned review inputs from complete technical population evidence."""
import argparse
import json
from pathlib import Path

import pandas as pd

from scripts.validate_population_xml import sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    summary=json.loads((args.evidence/'validation_summary.json').read_text())
    for name,digest in summary['artifacts'].items():
        if sha(args.evidence/name)!=digest:raise ValueError('Evidence changed')
    a=pd.read_parquet(args.evidence/'annotations.parquet');r=pd.read_parquet(args.evidence/'relationships.parquet')
    a['validation_states']=a.provenance.map(lambda value:';'.join(json.loads(value)['validation_states']))
    a['reviewer']='';a['decision']='';a['review_date']='';a['evidence_ids']='';a['rationale']=''
    a[['variation_id','variant_key','capture_status','source_entry_count','validation_states',
       'reviewer','decision','review_date','evidence_ids','rationale']].to_csv(args.evidence/'scientific_variant_queue.csv',index=False)
    pending=r[r.identity_status.ne('identified')].merge(a[['variant_key','variation_id']],on='variant_key',validate='many_to_one')
    pending.to_csv(args.evidence/'identity_conflict_queue.csv',index=False)
    examples=r.groupby(['identity_status','entity_type'],dropna=False,group_keys=False).head(3)
    evidence={'validation':summary,'migration':json.loads((args.evidence/'migration_rehearsal.json').read_text()),
        'artifact_sha256':{name:sha(args.evidence/name) for name in ['population.json','validation_summary.json',
            'migration_rehearsal.json','scientific_variant_queue.csv','identity_conflict_queue.csv','unsupported_shapes.json']},
        'batch_receipt_sha256':{p.name:sha(p) for p in sorted(args.evidence.glob('batch_*.json'))},
        'unsupported_shapes':json.loads((args.evidence/'unsupported_shapes.json').read_text()),
        'bounded_relationship_examples':json.loads(examples.to_json(orient='records')),
        'review_decisions':{f'SCI-{i:02}':{'reviewer':None,'decision':None,'date':None,'rationale':None} for i in range(1,7)},
        'legacy_gate_blocked':True,'scope':'Technical evidence only; no scientific approval or production activation'}
    (args.output/'scientific_evidence_packet.json').write_text(json.dumps(evidence,indent=2))
    print(json.dumps({'variants_in_unsigned_queue':len(a),'relationship_identity_conflicts':len(pending),
        'packet':str(args.output/'scientific_evidence_packet.json')},indent=2))


if __name__=='__main__':main()
