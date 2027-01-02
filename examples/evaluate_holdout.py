"""Exact product sets on an independently written synthetic catalog and query set."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
from smartcatalog import SearchConfig, SearchEngine, UnsupportedQuery

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--baseline', action='store_true',
                    help='use only the configuration keys v0.1.0 accepts')
args = parser.parse_args()
data = json.loads(Path(__file__).with_name('holdout-011.json').read_bytes())
settings = data['config']
if args.baseline:
    settings = {k: v for k, v in settings.items() if k in ('categories','attributes')}
engine = SearchEngine(data['products'], config=SearchConfig.from_dict(settings))
mismatches = []
fp = fn = tp = exact = 0
for query, expected in data['cases']:
    try:
        actual = {hit['product']['id'] for hit in engine.search(query, limit=100)['hits']}
    except UnsupportedQuery:
        actual = None
    target = None if expected is None else set(expected)
    if actual == target:
        exact += 1
    else:
        mismatches.append({'query':query, 'expected':expected,
                           'actual': None if actual is None else sorted(actual)})
    found, want = actual or set(), target or set()
    tp += len(found & want)
    fp += len(found - want)
    fn += len(want - found)
result = {'version': version('smartcatalog-search'), 'cases': len(data['cases']),
          'exact': exact, 'tp': tp, 'fp': fp, 'fn': fn, 'mismatches': mismatches}
print(json.dumps(result, indent=2, ensure_ascii=False))
raise SystemExit(bool(mismatches) and not args.baseline)
