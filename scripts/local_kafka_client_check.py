"""Bounded broker check with the real Python transport and production flush handler."""
import json
import os
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
suffix = uuid.uuid4().hex[:12]
topic = 'acceptance_python_' + suffix
dlq = 'acceptance_python_dlq_' + suffix
os.environ['KAFKA_VARIANT_TOPIC'] = topic
os.environ['KAFKA_DLQ_TOPIC'] = dlq
os.environ['GENOMEFLOW_DATA_LAKE_ROOT'] = str(ROOT/'.tools'/('kafka-python-'+suffix))
from kafka import KafkaConsumer, KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic

from data_ingestion.config import settings
from streaming.consumer_bronze_writer import _flush
from streaming.consumer_pathogenic_alert import (
    detect_significance_flip,
    load_state,
    save_state,
)
from streaming.schemas import build_variant_event


def read_events(name, count):
    consumer = KafkaConsumer(name, bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id='acceptance_'+suffix+'_'+name, auto_offset_reset='earliest', enable_auto_commit=False,
        value_deserializer=lambda b: json.loads(b.decode()))
    events = []
    deadline = time.monotonic()+30
    try:
        while len(events) < count and time.monotonic() < deadline:
            for messages in consumer.poll(timeout_ms=1000).values():
                events.extend(message.value for message in messages)
        assert len(events) == count, (name,len(events))
        return events
    finally:
        consumer.close()


def main():
    admin = KafkaAdminClient(bootstrap_servers=settings.kafka_bootstrap_servers)
    admin.create_topics([NewTopic(name, 1, 1, topic_configs={'retention.ms':'86400000'}) for name in (topic,dlq)])
    admin.close()
    first = build_variant_event({'variation_id':'acceptance-python-1','gene_symbol':'TP53',
        'chromosome':'17','position_vcf':100,'ref_allele_vcf':'A','alt_allele_vcf':'G',
        'clinical_significance':'Benign','reference_build':'GRCh38'})
    second = {**first,'event_id':uuid.uuid4().hex,'payload':{**first['payload'],'clinical_significance':'Pathogenic'}}
    invalid = {**first,'event_id':uuid.uuid4().hex,'payload':{**first['payload'],'variation_id':None}}
    producer = KafkaProducer(bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda value: json.dumps(value).encode())
    for event in (first,second,invalid):
        producer.send(topic,event).get(timeout=15)
    producer.flush(); producer.close()
    events = read_events(topic,3)
    _flush(events)
    dead = read_events(dlq,1)
    assert dead[0]['original_event']['event_id'] == invalid['event_id']
    import pandas as pd
    files = list(settings.bronze_root.rglob('*.parquet'))
    assert sum(len(pd.read_parquet(p)) for p in files) == 2
    state = {}
    assert detect_significance_flip(first,state) is None
    assert detect_significance_flip(second,state) is not None
    state_path = settings.data_lake_root/'alert_state.json'
    save_state(state,state_path)
    assert load_state(state_path) == state
    receipt = {'status':'passed','transport':'kafka-python against actual Compose broker',
        'production_handlers':['schema validation','_flush/Bronze writer','send_to_dlq','significance flip and state save/load'],
        'sent':3,'bronze_rows':2,'dlq_rows':1,'pathogenic_flip_detected':True,
        'topics':[topic,dlq],'limitations':'Bounded handler harness; long-running loops, crash/offset recovery and broker-volume restore remain untested.'}
    out=ROOT/'docs/project_management/evidence/spark_ml_20261021/kafka_python_receipt.json'
    out.write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
