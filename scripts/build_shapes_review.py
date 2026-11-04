"""Derived scientific review packet; technical matches never approve effects."""
import argparse
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from scripts.validate_population_xml import sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--history',type=Path,required=True)
    parser.add_argument('--run-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    summary=json.loads((args.evidence/'validation_summary.json').read_text())
    for name,digest in summary['artifacts'].items():
        if sha(args.evidence/name)!=digest:raise ValueError('Derived evidence hash mismatch')
    a=pd.read_parquet(args.evidence/'annotations.parquet');r=pd.read_parquet(args.evidence/'relationships.parquet')
    prior=Path('.tools/population-xml-20261024')
    previous=json.loads((prior/'population.json').read_text())
    if summary['population']['population_sha256']!=previous['population_sha256']:raise ValueError('Changed population')
    hgnc_dir=args.run_root/'data_lake/bronze/hgnc_reference'
    hgnc_meta=json.loads((hgnc_dir/'manifest.json').read_text())
    if sha(hgnc_dir/'hgnc_complete_set.tsv')!=hgnc_meta['sha256']:raise ValueError('HGNC changed')
    hgnc=pd.read_csv(hgnc_dir/'hgnc_complete_set.tsv',sep='\t',dtype=str).fillna('')
    hgnc_map={key:frame.to_dict('records') for key,frame in hgnc[hgnc.status.eq('Approved')].groupby('entrez_id')}
    pending=r[r.identity_status.ne('identified')].copy(); labels=[]
    for raw in pending.raw_attributes:
        gene=json.loads(raw); rows=hgnc_map.get(gene.get('GeneID'),[]); symbol=gene.get('Symbol','')
        if len(rows)!=1:label='no_unique_hgnc_geneid_record'
        elif symbol==rows[0]['symbol']:label='current_hgnc_symbol'
        elif symbol and symbol in rows[0]['prev_symbol'].split('|'):label='previous_hgnc_symbol_candidate'
        elif symbol and symbol in rows[0]['alias_symbol'].split('|'):label='alias_only_not_accepted'
        else:label='symbol_not_matched_in_hgnc'
        labels.append(label)
    pending['hgnc_investigation']=labels
    pending=pending.merge(a[['variant_key','variation_id']],on='variant_key',validate='many_to_one')
    pending.to_csv(args.evidence/'identity_investigation.csv',index=False)
    a['record_shape']=a.provenance.map(lambda x:json.loads(x)['record_shape'])
    a['coordinate_status']=a.provenance.map(lambda x:json.loads(x)['coordinate_status'])
    a['reviewer']='';a['decision']='';a['evidence_ids']='';a['review_date']='';a['rationale']=''
    a.to_csv(args.evidence/'variant_scientific_queue.csv',index=False)
    a[a.coordinate_status.ne('exact_start_stop')].to_csv(args.evidence/'coordinate_investigation.csv',index=False)
    history=json.loads(args.history.read_text())
    # History was acquired against the previous missing-ID set: do not imply
    # coverage for newly extracted component/IncludedRecord missing IDs.
    new_missing={json.loads(x).get('GeneID') for x in r.loc[r.identity_status.eq('missing'),'raw_attributes']}
    missing_unqueried=sorted(new_missing-set(history['requested_ids']))
    result={'date_local':'2026-10-24','validation':summary,
        'hgnc_investigation_counts':dict(Counter(labels)),'hgnc_reference_sha256':hgnc_meta['sha256'],
        'history':history,'new_missing_ids_not_in_history_query':missing_unqueried,
        'prior_packet':'../population_xml_20261024/scientific_evidence_packet.json',
        'prior_packet_sha256':sha(Path('docs/project_management/evidence/population_xml_20261024/scientific_evidence_packet.json')),
        'migration_boundary':'Prior rehearsal covers v1 artifacts only. New component-context columns have not been migrated or applied to serving.',
        'source_batch_receipt_sha256':{p.name:sha(p) for p in sorted(prior.glob('batch_*.json'))},
        'artifact_sha256':{name:sha(args.evidence/name) for name in ['annotations.parquet','relationships.parquet','population.json',
            'validation_summary.json','identity_investigation.csv','variant_scientific_queue.csv','coordinate_investigation.csv']},
        'review_decisions':{f'SCI-{i:02}':{'reviewer':None,'decision':None,'date':None,'rationale':None} for i in range(1,7)},
        'bounded_identity_examples':json.loads(pending.groupby('hgnc_investigation',group_keys=False).head(2).to_json(orient='records')),
        'legacy_gate_blocked':True,'replacement_applied':False,'independent_scientific_approval':False}
    (args.output/'scientific_evidence_packet.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:result[k] for k in ['hgnc_investigation_counts','new_missing_ids_not_in_history_query','legacy_gate_blocked']},indent=2))


if __name__=='__main__':main()
