"""Browser-independent, pinned-image candidate performance qualification."""
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.tools/context-soak-20261026'
PROJECT = 'genomeflow-context-soak-20261026'


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2), encoding='utf-8')


def run(name, *args, timeout=240):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    write(name + '.command.json', {'args': args, 'returncode': p.returncode})
    (OUT / (name + '.txt')).write_text(p.stdout + '\nSTDERR:\n' + p.stderr, encoding='utf-8')
    if p.returncode:
        raise RuntimeError(f'{name} failed ({p.returncode}); see retained log')
    return p.stdout.strip()


def docker(name, *args):
    return run(name, 'docker', *args)


def compose(name, *args):
    return docker(name, 'compose', '-p', PROJECT, '-f', str(OUT / 'compose.json'), *args)


def live(name):
    ids = subprocess.check_output(['docker', 'ps', '-q'], text=True).split()
    rows = json.loads(subprocess.check_output(['docker', 'inspect', *ids], text=True))
    result = [{'name': r['Name'], 'id': r['Id'], 'image': r['Image'], 'started': r['State']['StartedAt']}
              for r in rows if not r['Name'].startswith('/' + PROJECT + '-')]
    write(name + '.json', result)
    return result


def ready(label):
    # Health readiness never touches the cold relationship snapshot.
    script = "import time,urllib.request\nfor n in range(90):\n try:\n  assert urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2).status==200\n  break\n except Exception:\n  time.sleep(1)\nelse:\n raise RuntimeError('health readiness timeout')"
    compose(label, 'exec', '-T', 'api', 'python', '-c', script)


def resources(label):
    script = "import json,pathlib; p=pathlib.Path('/sys/fs/cgroup'); print(json.dumps({n:(p/n).read_text() for n in ['memory.current','memory.peak','memory.events','cpu.stat']}))"
    data = json.loads(compose(label + '-resources', 'exec', '-T', 'api', 'python', '-c', script))
    write(label + '-resources.json', data)
    return data


def workload(action, label, count=96):
    compose(label, 'run', '--rm', '--no-deps', 'runner', action, '--label', label, '--count', str(count))
    if action in ['cold', 'performance', 'population']:
        result = json.loads((OUT / (label + '_performance.json')).read_text())['summary']
        print(json.dumps({'label': label, **result}), flush=True)
        return result


def main():
    if OUT.exists():
        raise ValueError('Use a new evidence directory; never overwrite earlier attempts')
    OUT.mkdir(parents=True)
    baseline = live('live-before')
    host = json.loads(docker('host', 'info', '--format', '{{json .}}'))
    write('host-summary.json', {k: host[k] for k in ['Name','OperatingSystem','KernelVersion','NCPU','MemTotal','ServerVersion','CgroupVersion']})
    cfg = json.loads((ROOT / '.tools/context-final-20261026/compose.json').read_text())
    cfg['services']['runner']['volumes'][1]['source'] = str(OUT)
    for service in cfg['services'].values():
        assert service['image'].startswith('sha256:')
    write('compose.json', cfg)
    for name in ['reference-fixture.json', 'population-cases.json']:
        shutil.copy2(ROOT / '.tools/context-followup-20261025' / name, OUT / name)
    findings = []
    cold = []
    rounds = []
    samples = []
    try:
        compose('start', 'up', '-d', 'api', 'frontend')
        ready('ready-1')
        for n in range(1, 4):
            if n > 1:
                compose('restart-' + str(n), 'restart', 'api')
                ready('ready-' + str(n))
            result = workload('cold', 'cold-' + str(n))
            cold.append(result)
            if not all(result['engineering_guardrails'].values()):
                findings.append({'label': 'cold-' + str(n), 'finding': 'cold local guardrail exceeded'})
        workload('fixtures', 'fixtures')
        workload('probe', 'http')
        population = workload('population', 'population')
        if not all(population['engineering_guardrails'].values()):
            findings.append({'label': 'population', 'finding': 'population local guardrail exceeded'})
        samples.append(resources('soak-before'))
        started = time.monotonic()
        # Repeated concurrent batches, no deliberate idle; runner startup gaps retained.
        while time.monotonic() - started < 300:
            label = 'soak-' + str(len(rounds) + 1)
            result = workload('performance', label, 960)
            rounds.append({'label': label, **result})
            if not all(result['engineering_guardrails'].values()):
                findings.append({'label': label, 'finding': 'warm local guardrail exceeded'})
            samples.append(resources(label))
        write('soak.json', {'elapsed_s': time.monotonic() - started, 'rounds': rounds,
                           'requests': sum(r['requests'] for r in rounds), 'minimum_duration_s': 300,
                           'workload': 'sequential 960-request batches, concurrency 8; runner/startup gaps included',
                           'independent_acceptance': False})
        write('resource-samples.json', samples)
        runtime = json.loads(compose('runtime', 'ps', '-q', 'api')) if False else compose('api-id', 'ps', '-q', 'api')
        info = json.loads(subprocess.check_output(['docker','inspect',runtime], text=True))[0]
        write('runtime-summary.json', {k: info[k] for k in ['Id','Image','State','RestartCount','HostConfig','Mounts']})
        compose('logs', 'logs', '--no-color')
        write('results.json', {'complete': True, 'cold': cold, 'population': population, 'findings': findings,
                              'gate_blocked': True, 'scientific_approval': False,
                              'independent_performance_acceptance': False})
    finally:
        compose('cleanup', 'down', '--remove-orphans')
        after = live('live-after')
        assert sorted(baseline,key=lambda r:r['id']) == sorted(after,key=lambda r:r['id'])
        write('cleanup-verification.json', {'active_services_unchanged': True,
              'isolated_container_ids': docker('remaining-containers','ps','-aq','--filter','label=com.docker.compose.project='+PROJECT),
              'isolated_network_ids': docker('remaining-network','network','ls','-q','--filter','label=com.docker.compose.project='+PROJECT)})
    print('Candidate qualification complete; independent approvals remain pending.', flush=True)


if __name__ == '__main__':
    main()
