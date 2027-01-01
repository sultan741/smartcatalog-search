"""Offline Python integration; no server or API dependencies required."""
from pathlib import Path
from smartcatalog import SearchEngine, load_catalog
engine = SearchEngine(load_catalog(Path('examples/catalog.json').read_bytes()))
for hit in engine.search('generator 8 kw')['hits']:
    print(hit['product']['id'], hit['reasons'])
