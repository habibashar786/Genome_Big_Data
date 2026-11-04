"""Bounded live broker drill using Kafka CLI transport and production handlers.

Does not claim long-running consumer supervision/offset recovery coverage.
"""
import json
import os
from pathlib import Path
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/'.tools/pipeline-recovery-20261021'
os.environ['GENOMEFLOW_DATA_LAKE_ROOT'] = str(WORK/'streaming')
from streaming.schemas import build_variant_event
from streaming.consumer_bronze_writer import split_valid_invalid, write_bronze_increment
from streaming.dlq import build_dlq_record


def cli(tool, *args, data=None):
    command = ['docker','compose','exec','-T','kafka','/opt/kafka/bin/'+tool+'.sh', *args]
    return subprocess.run(command, input=data, text=True, capture_output=True, timeout=45, check=True).stdout


def send(topic, events):
    cli('kafka-console-producer','--bootstrap-server','localhost:9092','--topic',topic,
        data=''.join(json.dumps(e)+'\n' for e in events))


def receive(topic, count):
    output = cli('kafka-console-consumer','--bootstrap-server','localhost:9092',
                 '--topic',topic,'--from-beginning','--max-messages',str(count),'--timeout-ms','15000')
    rows = [json.loads(line) for line in output.splitlines() if line.strip()]
    assert len(rows) == count
    return rows


def main():
    suffix = uuid.uuid4().hex[:12]
    topic = 'acceptance_variant_'+suffix
    dlq = 'acceptance_dlq_'+suffix
    for name in (topic,dlq):
        cli('kafka-topics','--bootstrap-server','localhost:9092','--create','--topic',name,
            '--partitions','1','--replication-factor','1','--config','retention.ms=86400000')
    good = build_variant_event({'variation_id': 'acceptance-1', 'chromosome':'17',
        'position_vcf':100,'ref_allele_vcf':'A','alt_allele_vcf':'G',
        'clinical_significance':'Pathogenic','gene_symbol':'TP53','reference_build':'GRCh38'})
    bad = {**good,'event_id':'acceptance-invalid','payload':{**good['payload'],'variation_id':None}}
    send(topic,[good,bad])
    valid, invalid = split_valid_invalid(receive(topic,2))
    assert len(valid) == len(invalid) == 1
    path = write_bronze_increment(valid)
    import pandas as pd
    assert len(pd.read_parquet(path)) == 1
    records = [build_dlq_record(event,'; '.join(problems)) for event,problems in invalid]
    send(dlq,records)
    restored = receive(dlq,1)
    assert restored[0]['original_event']['event_id'] == bad['event_id']
    assert 'variation_id' in restored[0]['error_reason']
    receipt = {'status':'passed','transport':'Actual Compose broker via Kafka CLI',
        'handlers':'production schema validation, Bronze writer, DLQ record builder',
        'sent':2,'valid_bronze_rows':1,'invalid_dlq_rows':1,'topics':[topic,dlq],
        'live_serving_data_modified':False,
        'remaining':'Long-running consumer loops, offsets, crash/replay/exactly-once and broker-volume recovery not tested.'}
    out = ROOT/'docs/project_management/evidence/pipeline_recovery_20261021'
    out.mkdir(parents=True,exist_ok=True)
    (out/'kafka_receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
