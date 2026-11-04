"""Resumable full sealed-population VCV acquisition and technical validation only."""
import argparse
import hashlib
import json
import time
import threading
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ENDPOINT = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def parse_batch(path, expected):
    records = []
    for _, node in ET.iterparse(path, events=('end',)):
        if node.tag != 'VariationArchive':
            continue
        extracted=extract_record(node)
        records.append({'variation_id': node.get('VariationID'), 'accession': node.get('Accession'),
            'version': node.get('Version'), 'updated': node.get('DateLastUpdated'),
            **extracted})
        node.clear()
    ids = [r['variation_id'] for r in records]
    if len(ids) != len(set(ids)) or set(ids) != set(expected):
        raise ValueError(f'XML population mismatch: missing={len(set(expected)-set(ids))}, unexpected={len(set(ids)-set(expected))}, duplicates={len(ids)-len(set(ids))}')
    return records


def extract_record(node):
    scopes=[]
    for kind in ('ClassifiedRecord','IncludedRecord'):
        for parent in node.findall('./'+kind):
            for child in parent:
                if child.tag in ('SimpleAllele','Haplotype','Genotype'):scopes.append((kind,child))
    result={'supported':False,'record_shape':'unsupported','genes':[], 'gene_contexts':[], 'locations':[], 'components':[],
            'included_classification_links_xml':[ET.tostring(x,encoding='unicode') for x in node.findall('./IncludedRecord/ClassifiedVariationList')]}
    if len(scopes)!=1:return result
    kind,allele=scopes[0];result['record_shape']=kind+'/'+allele.tag
    def locations(element):
        return [dict(x.attrib) for x in element.findall('./Location/SequenceLocation') if x.get('Assembly')=='GRCh38']
    def add_genes(element,context):
        for gene in element.findall('./GeneList/Gene'):
            result['genes'].append(dict(gene.attrib));result['gene_contexts'].append(context.copy())
    if allele.tag=='SimpleAllele':
        result['supported']=True;result['locations']=locations(allele)
        add_genes(allele,{'scope':kind+'/SimpleAllele','component_ordinal':None})
    elif allele.tag=='Haplotype':
        children=allele.findall('./SimpleAllele')
        if not children or allele.find('./Genotype') is not None or allele.find('./Haplotype') is not None:return result
        result['supported']=True;result['locations']=locations(allele)
        add_genes(allele,{'scope':kind+'/Haplotype','component_ordinal':None})
        for ordinal,child in enumerate(children,1):
            context={'scope':kind+'/Haplotype/SimpleAllele','component_ordinal':ordinal,
                     'component_variation_id':child.get('VariationID'),'component_allele_id':child.get('AlleleID')}
            result['components'].append({**context,'locations':locations(child)})
            add_genes(child,context)
    return result


def coordinate_status(locations,chromosome,start,stop,components=False):
    if not locations:return 'component_locations_only' if components else 'missing_grch38_location'
    if any(loc.get('Chr')!=str(chromosome) for loc in locations):return 'chromosome_conflict'
    for label,left,right in [('exact_start_stop','start','stop'),('exact_inner_bounds','innerStart','innerStop'),
                             ('exact_outer_bounds','outerStart','outerStop'),('exact_display_bounds','display_start','display_stop')]:
        if all(str(v).isdigit() and int(v)>0 for v in (start,stop)) and any(
            loc.get(left)==str(start) and loc.get(right)==str(stop) for loc in locations):return label
    return 'bounds_mismatch'


def source_locus_review(locations,source_loci):
    """Multiple source rows are reviewed together; never choose a preferred locus."""
    matches=[{**row,'match':coordinate_status([loc for loc in locations if loc.get('Chr')==str(row['chromosome'])],
             row['chromosome'],row['start'],row['stop'])} for row in source_loci]
    return {'status':'multiple_source_loci_review' if len(source_loci)>1 else matches[0]['match'],
            'loci':matches,'preferred_locus':None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--batch-size', type=int, default=200)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 500:
        parser.error('Batch size must be 1–500')
    root = args.run_root/'data_lake'
    fact = pd.read_parquet(root/'gold/fact_variant.parquet')
    ids = fact.variation_id.astype(str).tolist()
    if len(ids) != len(set(ids)) or not all(v.isdigit() for v in ids):
        raise ValueError('Sealed population IDs must be unique numeric IDs')
    ids = sorted(ids, key=int)
    args.output.mkdir(parents=True, exist_ok=True)
    identity = {'population_sha256': hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest(),
        'fact_sha256':sha(root/'gold/fact_variant.parquet'), 'count':len(ids),'batch_size':args.batch_size,
        'policy_sha256':sha(Path('contracts/source_annotation_policy.draft.json'))}
    manifest = args.output/'population.json'
    if manifest.exists() and json.loads(manifest.read_text()) != identity:
        raise ValueError('Cannot resume a different population, policy or batch size')
    manifest.write_text(json.dumps(identity,indent=2))
    failures = []
    request_lock=threading.Lock()
    next_request=[0.0]
    def acquire(offset):
        selected = ids[offset:offset+args.batch_size]
        batch = args.output/f'batch_{offset:06}'
        receipt = batch.with_suffix('.json')
        target = batch.with_suffix('.xml')
        if receipt.exists():
            prior = json.loads(receipt.read_text())
            if prior['ids'] != selected or sha(target) != prior['sha256']:
                raise ValueError('Committed batch changed')
            parse_batch(target,selected)
            return offset,True
        success = False
        for attempt in range(1,4):
            path = args.output/f'batch_{offset:06}_attempt_{attempt}_{time.time_ns()}.xml'
            try:
                started = time.monotonic()
                with request_lock:
                    time.sleep(max(0,next_request[0]-time.monotonic()))
                    next_request[0]=time.monotonic()+0.5
                with requests.get(ENDPOINT,params={'db':'clinvar','rettype':'vcv','is_variationid':'true',
                        'retmode':'xml','id':','.join(selected)},stream=True,timeout=(30,120)) as response:
                    response.raise_for_status()
                    with path.open('wb') as stream:
                        for chunk in response.iter_content(1024*1024):
                            stream.write(chunk)
                parse_batch(path,selected)
                path.rename(target)
                receipt.write_text(json.dumps({'ids':selected,'sha256':sha(target),
                    'retrieved_utc':datetime.now(timezone.utc).isoformat(),'endpoint':ENDPOINT,
                    'seconds':round(time.monotonic()-started,2)},indent=2))
                success = True
                break
            except (requests.RequestException,ValueError,ET.ParseError) as error:
                failure={'offset':offset,'attempt':attempt,'error':str(error),'artifact':str(path)}
                with (args.output/'failures.jsonl').open('a') as log:
                    log.write(json.dumps(failure)+'\n')
                print(json.dumps(failure),flush=True)
                time.sleep(attempt*2)
        return offset,success
    completed=0
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures=[pool.submit(acquire,offset) for offset in range(0,len(ids),args.batch_size)]
        for future in as_completed(futures):
            offset,success=future.result()
            completed+=min(args.batch_size,len(ids)-offset)
            if not success:failures.append(offset)
            print(f'Acquisition {completed}/{len(ids)}; failed batches {len(failures)}',flush=True)
    if failures:
        raise RuntimeError(f'Incomplete acquisition: {failures}; resumable, no success claim')
    validate(args.output,root,identity)


def validate(output,root,identity,destination=None):
    result_dir=destination or output
    result_dir.mkdir(parents=True,exist_ok=True)
    fact=pd.read_parquet(root/'gold/fact_variant.parquet').set_index('variation_id')
    fact.index=fact.index.astype(str)
    source=pd.concat([pd.read_parquet(path) for path in sorted((root/'bronze/clinvar').rglob('*.parquet'))],ignore_index=True)
    duplicate_source=source[source.variation_id.duplicated(keep=False)]
    source_loci={str(vid):[{'chromosome':str(row.chromosome),'start':str(row.start_grch38),'stop':str(row.stop_grch38)}
                 for row in frame.itertuples()] for vid,frame in duplicate_source.groupby('variation_id')}
    source=source.drop_duplicates('variation_id').set_index('variation_id'); source.index=source.index.astype(str)
    refdir=root/'bronze/ncbi_gene_reference'
    meta=json.loads((refdir/'manifest.json').read_text())
    if sha(refdir/'human_gene_reference.tsv')!=meta['sha256']:
        raise ValueError('Reference hash changed')
    reference=pd.read_csv(refdir/'human_gene_reference.tsv',sep='\t',dtype=str).fillna('')
    if not reference.GeneID.is_unique or not reference['#tax_id'].eq('9606').all():
        raise ValueError('Invalid reference identity')
    reference=reference.set_index('GeneID').to_dict('index')
    annotations=[];relationships=[]; seen=set(); vocabulary=Counter(); duplicate_entries=0
    for batch_number,receipt in enumerate(sorted(output.glob('batch_*.json')),1):
        manifest=json.loads(receipt.read_text()); path=receipt.with_suffix('.xml')
        if sha(path)!=manifest['sha256']:raise ValueError('Batch hash changed')
        for record in parse_batch(path,manifest['ids']):
            vid=record['variation_id']
            if vid in seen:raise ValueError('Cross-batch duplicate')
            seen.add(vid); original=source.loc[vid]; key=int(fact.loc[vid,'variant_key'])
            locs=record['locations']; statuses=[]
            coordinate=coordinate_status(locs,original.chromosome,original.start_grch38,original.stop_grch38,bool(record['components']))
            locus_review=source_locus_review(locs,source_loci[vid]) if vid in source_loci else None
            if locus_review:coordinate=locus_review['status']
            if not record['supported']:statuses.append('unsupported_record')
            if not locs:statuses.append('missing_grch38_location')
            if locus_review:statuses.append('multiple_source_loci_review')
            elif locs and not all(l.get('Chr')==str(original.chromosome) for l in locs):statuses.append('chromosome_conflict')
            exact=any(l.get('start')==str(original.start_grch38) and l.get('stop')==str(original.stop_grch38) for l in locs)
            if not exact:statuses.append('coordinate_equivalence_review')
            statuses.append('release_alignment_review')
            annotations.append({'variant_key':key,'variation_id':vid,'accession':record['accession'],
                'version':record['version'],'raw_xml_sha256':manifest['sha256'],'source_entry_count':len(record['genes']),
                'capture_status':'unsupported' if not record['supported'] else 'captured' if record['genes'] else 'source_empty',
                'provenance':json.dumps({'batch':path.name,'retrieved_utc':manifest['retrieved_utc'],'updated':record['updated'],
                    'grch38_locations':locs,'validation_states':statuses,'summary_start':str(original.start_grch38),
                    'summary_stop':str(original.stop_grch38),'policy_sha256':identity['policy_sha256'],
                    'record_shape':record['record_shape'],'components':record['components'],'coordinate_status':coordinate,
                    'source_locus_review':locus_review,
                    'included_classification_links_xml':record['included_classification_links_xml']})})
            for ordinal,gene in enumerate(record['genes'],1):
                vocabulary[(gene.get('Source',''),gene.get('RelationshipType',''))]+=1
                if gene in record['genes'][:ordinal-1]: duplicate_entries+=1
                current=reference.get(gene.get('GeneID','')); state='missing'; entity=None; reasons=[]
                if current:
                    hgnc={x[len('HGNC:'):] for x in current['dbXrefs'].split('|') if x.startswith('HGNC:HGNC:')}
                    good=gene.get('Symbol')==current['Symbol'] and str(original.chromosome) in current['chromosome'].split('|')
                    if gene.get('HGNC_ID'):good=good and gene['HGNC_ID'] in hgnc
                    if gene.get('Symbol')!=current['Symbol']:reasons.append('symbol_conflict')
                    if str(original.chromosome) not in current['chromosome'].split('|'):reasons.append('chromosome_conflict')
                    if gene.get('HGNC_ID') and gene['HGNC_ID'] not in hgnc:reasons.append('hgnc_conflict')
                    state='identified' if good else 'conflict'; entity=current['type_of_gene']
                else:reasons.append('geneid_absent_pinned_reference')
                relationships.append({'variant_key':key,'source_ordinal':ordinal,'raw_attributes':json.dumps(gene),
                    'identity_status':state,'entity_type':entity,'exact_entity_id':gene.get('GeneID') if state=='identified' else None,
                    'reference_sha256':meta['sha256'],'effect_status':'unassessed','quality_credit':False,
                    'relationship_context':json.dumps(record['gene_contexts'][ordinal-1]),
                    'identity_reasons':';'.join(reasons),
                    'reference_evidence':json.dumps(current) if current else None})
        if batch_number%25==0:print(f'Validated {batch_number} batches; {len(annotations)} variants',flush=True)
    if seen!=set(fact.index):raise ValueError('Final population mismatch')
    a=pd.DataFrame(annotations);r=pd.DataFrame(relationships,columns=['variant_key','source_ordinal',
        'raw_attributes','identity_status','entity_type','exact_entity_id','reference_sha256','effect_status','quality_credit',
        'relationship_context','identity_reasons','reference_evidence'])
    a.to_parquet(result_dir/'annotations.parquet',index=False);r.to_parquet(result_dir/'relationships.parquet',index=False)
    summary={'population':identity,'captured_variants':len(a),'relationships':len(r),
        'capture_states':a.capture_status.value_counts().to_dict(),'identity_states':r.identity_status.value_counts().to_dict(),
        'entity_types':r.entity_type.fillna('missing').value_counts().to_dict(),
        'relationship_vocabulary':[{ 'source':k[0], 'relationship_type':k[1], 'count':v,
            'scientific_allowlist_approved':False} for k,v in vocabulary.items()],
        'duplicate_source_entries':duplicate_entries,
        'record_shapes':dict(Counter(json.loads(x)['record_shape'] for x in a.provenance)),
        'coordinate_states':dict(Counter(json.loads(x)['coordinate_status'] for x in a.provenance)),
        'identity_reason_counts':dict(Counter(reason for text in r.identity_reasons for reason in text.split(';') if reason)),
        'source_acceptance':'pending; release, coordinate and vocabulary review required',
        'coordinate_review_count':sum('coordinate_equivalence_review' in x for x in a.provenance),
        'release_alignment_review_count':len(a),'gate_blocked':True,'scientific_approval':False,
        'artifacts':{name:sha(result_dir/name) for name in ['annotations.parquet','relationships.parquet']}}
    (result_dir/'validation_summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':main()
