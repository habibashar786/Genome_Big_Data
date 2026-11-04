"""Read durable local alerts without sending external notifications."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dag-id')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]/'.tools/fresh-local-alerts-v1'
    records = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(root.glob('*.json'))]
    if args.dag_id:
        records = [r for r in records if r['dag_id'] == args.dag_id]
    print(json.dumps({'delivery': 'local_file', 'events': records, 'count': len(records)}, indent=2))


if __name__ == '__main__':
    main()
