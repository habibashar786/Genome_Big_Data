"""Exercise only the isolated review deployment's cache lifecycle and outage."""
import json
import shutil
import argparse

from scripts.validate_context_deployment import OUT, ROOT, compose, digest, write


def recreate_api():
    compose('up', '-d', '--no-deps', '--force-recreate', '--wait', '--wait-timeout', '45', 'api')
    # nginx resolves its upstream on startup; refresh only the rehearsal proxy.
    compose('restart', 'frontend')


def state(name, code):
    result = compose('run', '--rm', '-T', '--no-deps', 'runner', 'state', '--label', name, '--expected', str(code))
    print(result, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', default='')
    prefix = parser.parse_args().prefix
    def check(name, code):
        state(prefix + name, code)
    config_path = OUT / 'compose.json'
    original_config = config_path.read_text()
    target = OUT / 'snapshot/relationships.parquet'
    source = ROOT / '.tools/population-shapes-20261024/relationships.parquet'
    assert digest(target) == digest(source)
    results = {'original_relationship_sha256': digest(source), 'scientific_approval': False, 'gate_blocked': True}
    try:
        check('cached-before-mutation', 200)
        with target.open('ab') as stream:
            stream.write(b'isolated-cache-rehearsal-corruption')
        results['corrupt_copy_sha256'] = digest(target)
        # An already verified in-memory snapshot remains pinned, not live disk.
        check('cached-after-disk-mutation', 200)
        recreate_api()
        check('cold-corrupt-artifact', 503)
        shutil.copy2(source, target)
        config = json.loads(original_config)
        config['services']['api']['environment']['GENOMEFLOW_CONTEXT_REVIEW_MANIFEST_SHA256'] = '0' * 64
        config_path.write_text(json.dumps(config, indent=2))
        recreate_api()
        check('wrong-manifest-pin', 503)
        config = json.loads(original_config)
        for name in ['GENOMEFLOW_CONTEXT_REVIEW_DIR', 'GENOMEFLOW_CONTEXT_REVIEW_MANIFEST_SHA256', 'GENOMEFLOW_CONTEXT_REVIEW_LOCUS_SHA256']:
            config['services']['api']['environment'].pop(name)
        config_path.write_text(json.dumps(config, indent=2))
        recreate_api()
        check('review-default-disabled', 503)
        config_path.write_text(original_config)
        recreate_api()
        check('restored-pinned-snapshot', 200)
        compose('stop', 'api')
        check('upstream-outage', 502)
        compose('up', '-d', '--no-deps', '--wait', '--wait-timeout', '45', 'api')
        compose('restart', 'frontend')
        check('upstream-recovered', 200)
        results['completed'] = True
    finally:
        shutil.copy2(source, target)
        config_path.write_text(original_config)
        results['restored_relationship_sha256'] = digest(target)
        results['config_restored'] = config_path.read_text() == original_config
        write(prefix + 'cache_lifecycle_receipt.json', results)
    assert results['completed'] and results['original_relationship_sha256'] == results['restored_relationship_sha256']


if __name__ == '__main__':
    main()
