"""Measure build peak and warm in-process search, with the same corpus for both versions."""
import json
import platform
import resource
import statistics
import time
import tracemalloc
from importlib.metadata import version

from smartcatalog import SearchEngine

def ms(start):
    return round((time.perf_counter() - start) * 1000, 3)

queries = ('generator 7 kW', 'generator above', 'generator', 'catalog synthetic',
           'stabilizer 100–240 V', 'generator 8 kW on petrol or diesel')
out = []
for size in (511, 5000):
    products = []
    for i in range(size):
        if i % 4:
            attrs = {'rated_power': i % 9 + 1}
            products.append({'id': f'item-{i}', 'name': f'Synthetic generator e{i % 31}',
                             'category':'generator','attributes':attrs,
                             'fuels':['petrol'] if i % 2 else ['diesel']})
        else:
            products.append({'id': f'item-{i}', 'name': 'Synthetic stabilizer',
                             'category':'stabilizer','attributes':{'input_min':60,'input_max':275}})
    tracemalloc.start()
    start = time.perf_counter()
    engine = SearchEngine(products)
    build_ms = ms(start)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    for query in queries:
        engine.search(query)
    times = []
    for _ in range(25):
        for query in queries:
            start = time.perf_counter()
            engine.search(query)
            times.append(ms(start))
    out.append({'products':size,'requests':len(times),'build_ms_with_tracing':build_ms,
                'build_peak_tracemalloc_bytes':peak,'median_ms':statistics.median(times),
                'p95_ms':sorted(times)[(95 * len(times) + 99)//100 - 1]})
    del engine
print(json.dumps({'version':version('smartcatalog-search'),'python':platform.python_version(),
                  'max_rss_linux_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  'scenarios':out},indent=2))
