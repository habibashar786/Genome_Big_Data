"""Pinned NCBI discontinued-ID evidence; replacement candidates never applied."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from scripts.validate_population_xml import sha

URL='https://ftp.ncbi.nlm.nih.gov/gene/DATA/gene_history.gz'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--relationships',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    r=pd.read_parquet(args.relationships)
    targets={json.loads(raw).get('GeneID') for raw in r.loc[r.identity_status.eq('missing'),'raw_attributes']}
    path=args.output/'gene_history.gz'
    with requests.get(URL,stream=True,timeout=(30,120)) as response:
        response.raise_for_status()
        with path.open('wb') as stream:
            for chunk in response.iter_content(1024*1024):stream.write(chunk)
        modified=response.headers.get('Last-Modified')
    matches=[]
    for chunk in pd.read_csv(path,sep='\t',compression='gzip',dtype=str,keep_default_na=False,chunksize=200000):
        if not {'#tax_id','GeneID','Discontinued_GeneID','Discontinued_Symbol','Discontinue_Date'}.issubset(chunk):
            raise ValueError('History schema changed')
        selected=chunk[chunk['#tax_id'].eq('9606') & chunk.Discontinued_GeneID.isin(targets)]
        matches.extend(selected.to_dict('records'))
    found={r['Discontinued_GeneID'] for r in matches}
    result={'source_url':URL,'retrieved_utc':datetime.now(timezone.utc).isoformat(),
        'last_modified':modified,'compressed_sha256':sha(path),'relationships_sha256':sha(args.relationships),
        'requested_ids':sorted(targets),'matched_ids':len(found),'not_in_history':sorted(targets-found),
        'records':matches,'replacement_applied':False,'scientific_approval':False,
        'limitation':'Current history compared to pinned prior reference; replacement GeneID is a review candidate, not expression or effect equivalence'}
    (args.output/'history_review.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:result[k] for k in ['matched_ids','not_in_history','replacement_applied']},indent=2))


if __name__=='__main__':main()
