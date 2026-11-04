"""Isolated candidate checks on the user-selected Docker Desktop host."""
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.tools/context-final-20261026'
PROJECT = 'genomeflow-context-final-20261026'


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2), encoding='utf-8')


def run(name, args, timeout=240):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    write(name + '.command.json', {'args': args, 'returncode': p.returncode})
    (OUT / (name + '.txt')).write_text(p.stdout + '\nSTDERR:\n' + p.stderr, encoding='utf-8')
    if p.returncode:
        raise RuntimeError(f'{name} failed ({p.returncode}); see retained log')
    return p.stdout


def docker(name, *args, **kw):
    return run(name, ['docker', *args], **kw)


def compose(name, *args):
    return docker(name, 'compose', '-p', PROJECT, '-f', str(OUT / 'compose.json'), *args)


def live(name):
    ids = docker(name + '-ids', 'ps', '-q').split()
    rows = json.loads(docker(name + '-inspect', 'inspect', *ids))
    write(name + '.json', [{'name': r['Name'], 'id': r['Id'], 'image': r['Image'],
                          'started': r['State']['StartedAt']} for r in rows])


def workload(action, label, count=96):
    compose(label, 'run', '--rm', '--no-deps', 'runner', action, '--label', label, '--count', str(count))


def main():
    live('live-before')
    docker('host', 'info', '--format', '{{json .}}')
    docker('context', 'context', 'inspect')
    cfg = json.loads((ROOT / '.tools/context-followup-20261025/compose.json').read_text())
    cfg['services']['runner']['volumes'][1]['source'] = str(OUT)
    # Pin the exact locally reviewed images, independent of mutable tag changes.
    for service in ['api', 'frontend', 'runner']:
        image = cfg['services'][service]['image']
        rows = json.loads(docker(service + '-image', 'image', 'inspect', image))
        cfg['services'][service]['image'] = rows[0]['Id']
    write('compose.json', cfg)
    for name in ['reference-fixture.json', 'population-cases.json']:
        shutil.copy2(ROOT / '.tools/context-followup-20261025' / name, OUT / name)
    api = cfg['services']['api']['image']
    frontend = cfg['services']['frontend']['image']
    # Disposable package checks; never update a live container or image tag.
    docker('debian-supported-updates', 'run', '--rm', '--user', '0:0', '--entrypoint', 'sh', api,
           '-c', 'apt-get update && apt-get -s upgrade && apt-cache policy zlib1g libc6 libssl3t64', timeout=360)
    docker('alpine-supported-updates', 'run', '--rm', '--user', '0:0', '--entrypoint', 'sh', frontend,
           '-c', 'apk update && apk version -l "<" && apk policy musl', timeout=360)
    try:
        compose('start', 'up', '-d', 'api', 'frontend')
        time.sleep(4)
        for n in range(1, 4):
            if n > 1:
                compose('restart-' + str(n), 'restart', 'api')
                time.sleep(4)
            workload('cold', 'cold-' + str(n))
        workload('fixtures', 'fixtures')
        workload('probe', 'http')
        workload('population', 'population')
        started = time.monotonic()
        rounds = []
        # A bounded five-minute candidate soak, not independent SLA acceptance.
        while time.monotonic() - started < 300:
            label = 'soak-' + str(len(rounds) + 1)
            workload('performance', label, 960)
            rounds.append(label)
            time.sleep(3)
        write('soak.json', {'elapsed_s': time.monotonic() - started, 'rounds': rounds,
                           'minimum_duration_s': 300, 'independent_acceptance': False})
        api_id = compose('api-id', 'ps', '-q', 'api').strip()
        docker('runtime', 'inspect', api_id)
        docker('resource-events', 'exec', api_id, 'sh', '-c',
               'cat /sys/fs/cgroup/memory.peak /sys/fs/cgroup/memory.events /sys/fs/cgroup/cpu.stat')
        compose('logs', 'logs', '--no-color')
    finally:
        compose('cleanup', 'down', '--remove-orphans')
        live('live-after')
    write('qualification-complete.json', {'complete': True, 'gate_blocked': True,
          'scientific_approval': False, 'independent_performance_acceptance': False})


if __name__ == '__main__':
    main()
