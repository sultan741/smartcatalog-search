"""Reproducible linear-scan microbenchmark, not a production throughput claim."""
import json
import platform
import statistics
import time
from pathlib import Path
from smartcatalog import SearchEngine, load_catalog

base=load_catalog(Path('examples/catalog.json').read_bytes())
report={'python':platform.python_version(),'platform':platform.platform(),'method':'5 warm searches; wall milliseconds; single process; synthetic data','results':[]}
for n in (100,1000,10000):
    rows=[dict(base[i%len(base)],id=f'p{i}') for i in range(n)]
    start=time.perf_counter();engine=SearchEngine(rows);build=time.perf_counter()-start
    timings=[]
    for _ in range(5):
        start=time.perf_counter();r=engine.search('generator 8 kw');timings.append((time.perf_counter()-start)*1000)
    report['results'].append({'products':n,'build_ms':round(build*1000,2),'median_search_ms':round(statistics.median(timings),2),'max_search_ms':round(max(timings),2),'matches':r['total']})
print(json.dumps(report,indent=2))
