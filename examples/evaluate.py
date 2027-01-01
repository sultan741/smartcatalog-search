"""Score held-out SKU sets. null denotes an intentionally unsupported request."""
import json
from pathlib import Path
from smartcatalog import SearchConfig, SearchEngine, UnsupportedQuery, load_catalog

root = Path(__file__).parent
config = SearchConfig.from_dict(json.loads((root / 'industry-config.json').read_bytes()))
engines = {
    'industry': SearchEngine(load_catalog((root / 'industry-catalog.json').read_bytes(), config=config), config=config),
    'public': SearchEngine(load_catalog((root / 'public-data/svar-experts.json').read_bytes())),
}
count = exact = tp = fp = fn = rejected = 0
errors = []
for catalog, query, expected in json.loads((root / 'evaluation.json').read_bytes()):
    count += 1
    try:
        actual = {hit['product']['id'] for hit in engines[catalog].search(query, limit=100)['hits']}
    except UnsupportedQuery:
        actual = None
    target = None if expected is None else set(expected)
    if actual == target:
        exact += 1
    else:
        errors.append({'query': query, 'expected': expected, 'actual': None if actual is None else sorted(actual)})
    rejected += actual is None and target is None
    found, want = actual or set(), target or set()
    tp += len(found & want)
    fp += len(found - want)
    fn += len(want - found)
print(json.dumps({'queries': count, 'exact_sets': exact, 'expected_rejections': rejected,
                  'true_positives': tp, 'false_positives': fp, 'false_negatives': fn,
                  'micro_precision': tp / (tp + fp), 'micro_recall': tp / (tp + fn),
                  'errors': errors}, ensure_ascii=False, indent=2))
raise SystemExit(bool(errors))
