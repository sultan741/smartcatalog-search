"""Reproducible loopback HTTP load test using one Uvicorn process."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import urlopen

SEED = json.loads(Path(__file__).with_name('catalog.json').read_bytes())
QUERIES = ['generator 8 kw', 'generator from 8 kw or compressor 50 l',
           'Стабилизатор от 45 В', 'Cordless drill with two batteries',
           'g999999', 'gasoline generator without gas']
report = {'python': platform.python_version(), 'requests_per_case': 150,
          'worker_processes': 1, 'transport': 'HTTP loopback', 'cases': []}
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'catalog.json'
    for size in (1000, 10000, 20000):
        path.write_text(json.dumps([dict(SEED[i % len(SEED)], id=f'p{i}')
                                    for i in range(size)], ensure_ascii=False), encoding='utf-8')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        code = 'from smartcatalog.cli import main; main()'
        with subprocess.Popen([sys.executable, '-c', code, str(path), '--port', str(port)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
            try:
                for _ in range(100):
                    if server.poll() is not None:
                        raise RuntimeError('Server exited during startup')
                    try:
                        with urlopen(base + '/health', timeout=1) as response:
                            assert json.load(response)['products'] == size
                        break
                    except OSError:
                        time.sleep(.05)
                else:
                    raise RuntimeError('Server did not start')

                def request(i):
                    started = time.perf_counter()
                    url = base + '/search?' + urlencode({'q': QUERIES[i % len(QUERIES)], 'limit': 5})
                    with urlopen(url, timeout=30) as response:
                        data = json.load(response)
                    assert data['total'] >= len(data['hits'])
                    return (time.perf_counter() - started) * 1000

                for concurrency in (1, 8):
                    started = time.perf_counter()
                    with ThreadPoolExecutor(concurrency) as executor:
                        times = sorted(executor.map(request, range(150)))
                    report['cases'].append({'products': size, 'concurrency': concurrency,
                        'median_ms': round(statistics.median(times), 2),
                        'p95_ms': round(times[142], 2),
                        'requests_per_second': round(150 / (time.perf_counter() - started), 2),
                        'errors': 0})
            finally:
                server.terminate()
print(json.dumps(report, indent=2))
