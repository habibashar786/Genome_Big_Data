"""Retain all source loci for duplicate VariationIDs; no preferred locus decision."""
import argparse
import json
from pathlib import Path

import pandas as pd

from scripts.validate_population_xml import coordinate_status, sha, source_locus_review


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--run-root',type=Path,required=True)
    args=parser.parse_args()
    files=sorted((args.run_root/'data_lake/bronze/clinvar').rglob('*.parquet'))
    source=pd.concat([pd.read_parquet(p) for p in files],ignore_index=True)
    duplicate=source[source.variation_id.duplicated(keep=False)]
    a=pd.read_parquet(args.evidence/'annotations.parquet').set_index('variation_id')
    rows=[]
    for vid,group in duplicate.groupby('variation_id'):
        provenance=json.loads(a.loc[str(vid),'provenance']);locations=provenance['grch38_locations']
        loci=[]
        for r in group.itertuples():
            same=[loc for loc in locations if loc.get('Chr')==str(r.chromosome)]
            loci.append({'chromosome':str(r.chromosome),'start':str(r.start_grch38),'stop':str(r.stop_grch38),
                'coordinate_match_on_same_chromosome':coordinate_status(same,r.chromosome,r.start_grch38,r.stop_grch38)})
        rows.append({'variation_id':str(vid),'source_loci':loci,'xml_locations':locations,
            'source_locus_review':source_locus_review(locations,[{key:row[key] for key in ('chromosome','start','stop')} for row in loci]),
            'status':'multiple_source_loci_review','preferred_locus':None,'independent_approval':False})
    result={'source_sha256':{str(p):sha(p) for p in files},'records':rows,
        'multi_locus_variants':len(rows),'source_rows_retained':len(duplicate),
        'all_loci_exact_start_stop':sum(all(x['coordinate_match_on_same_chromosome']=='exact_start_stop' for x in r['source_loci']) for r in rows),
        'limitation':'The original first-source-row diagnostic can label additional XML chromosomes as conflicts. All source loci are now retained here; this does not approve choosing or collapsing a locus.',
        'gate_blocked':True}
    out=args.evidence/'multi_locus_investigation.json'
    if out.exists():raise ValueError('Refuse to overwrite review evidence')
    out.write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ('records','source_sha256')},indent=2))


if __name__=='__main__':main()
