"""Audit remaining identities against pinned HGNC and explicit NCBI history."""
import hashlib
import json
from pathlib import Path

import pandas as pd

from data_transformation.gene_reconciliation import load_reference

root=Path.cwd()
base=root/'.tools/identity-followup-20261031'
out=root/'.tools/identity-423-20261031'
out.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original=base/'candidate_relationships.parquet'
assert sha(original)==json.loads((base/'summary.json').read_text())['candidate_sha256']
candidate=pd.read_parquet(original)
pending=candidate[candidate.identity_status.ne('identified')]
assert pending.variant_key.nunique()==423
bronze=root/'.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/bronze'
hgnc,hm=load_reference(bronze/'hgnc_reference')
fresh=pd.read_csv(base/'gene_info.gz',sep='\t',dtype=str).fillna('')
assert sha(base/'gene_info.gz')==json.loads((base/'reference_receipt.json').read_text())['sha256']
fresh=fresh[fresh['#tax_id'].eq('9606')].set_index('GeneID').to_dict('index')
history_path=root/'.tools/population-shapes-history-20261024/history_review.json'
history=json.loads(history_path.read_text())
history_lookup={r['Discontinued_GeneID']:r for r in history['records']}
genes=pd.read_parquet(root/'.tools/reconciliation-rerun-20261031/gold/dim_gene.parquet')
known=set(genes.ensembl_gene_id)
rows=[]
for index,row in pending.iterrows():
    raw=json.loads(row.raw_attributes)
    gid=raw.get('GeneID','')
    current=fresh.get(gid,{})
    matches=hgnc[hgnc.entrez_id.eq(gid)&hgnc.status.eq('Approved')]
    resolved=False
    disposition='unresolved_source_reference_disagreement'
    if row.identity_reasons=='hgnc_conflict' and len(matches)==1 and current:
        h=matches.iloc[0]
        if raw.get('HGNC_ID')==h.hgnc_id and raw.get('Symbol')==h.symbol==current['Symbol'] and current['chromosome']==json.loads(row.reference_evidence)['chromosome']:
            resolved=True
            disposition='exact_hgnc_geneid_corroborates_missing_ncbi_xref'
            candidate.loc[index,['identity_status','exact_entity_id','technical_identity_method']]=['identified',gid,disposition]
    hist=history_lookup.get(gid,{})
    replacement=hist.get('GeneID','')
    target=fresh.get(replacement,{})
    targets=[x.split(':',1)[1] for x in target.get('dbXrefs','').split('|') if x.startswith('Ensembl:')]
    if row.identity_status=='missing':
        disposition='retired_without_replacement' if replacement=='-' else 'explicit_history_replacement_requires_chronology_review' if replacement else 'history_unestablished'
    rows.append({'variant_key':row.variant_key,'source_ordinal':row.source_ordinal,'source_geneid':gid,'source_symbol':raw.get('Symbol'),
                 'original_reason':row.identity_reasons,'disposition':disposition,'resolved':resolved,
                 'history_replacement':replacement,'history_date':hist.get('Discontinue_Date'),
                 'replacement_local_targets':'|'.join(t for t in targets if t in known),'replacement_applied':False})
audit=pd.DataFrame(rows)
audit.to_csv(out/'remaining_adjudication.csv',index=False)
candidate.to_parquet(out/'candidate_relationships.parquet',index=False)
remaining=candidate[candidate.identity_status.ne('identified')]
summary={'starting_variants':423,'starting_entries':len(pending),'additional_resolved_entries':int(audit.resolved.sum()),
         'remaining_variants':int(remaining.variant_key.nunique()),'remaining_entries':len(remaining),
         'history_entries_with_local_target_candidates':int(audit.replacement_local_targets.ne('').sum()),
         'dispositions':audit.disposition.value_counts().to_dict(),'gene_links_applied':0,'scientific_approval':False,
         'hgnc_sha256':hm['sha256'],'history_review_sha256':sha(history_path),'prior_candidate_sha256':sha(original),'candidate_sha256':sha(out/'candidate_relationships.parquet')}
(out/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
