# SmartCatalog Search

Explainable Russian/English technical product search, running locally with no paid APIs.
**Alpha: 0.1.0a1.** MIT licensed. [Русский](README.ru.md).

This is a **rule-based query interpreter and lexical ranker**, not a vector or neural search engine. It translates supported phrases into strict attribute predicates and returns evidence for each match. Unsupported language may return no results; it does not invent specifications.

## Quick start

Python 3.11+:

```sh
python -m venv .venv
. .venv/bin/activate
pip install '.[api]'
smartcatalog examples/catalog.json
```

Open http://127.0.0.1:8000 for the interactive demo and `/docs` for OpenAPI. All demo products, brands, prices and specifications are synthetic. Optional dependencies are needed only for the API; the Python core uses the standard library.

```python
from smartcatalog import SearchEngine, load_catalog
from pathlib import Path
engine = SearchEngine(load_catalog(Path('examples/catalog.json').read_bytes()))
result = engine.search('Генератор для дома на 8 кВт')
print(result['hits'])
```

Examples: `Стабилизатор от 45 В`, `Компрессор на 50 литров`, `Шуруповёрт с двумя аккумуляторами`, `Сварочный аппарат TIG DC на 200 ампер`, `Silent inverter generator for home`, `Cordless drill with two batteries`.

## Capabilities and semantics

- RU/EN category aliases, limited word forms, conservative fuzzy text matching; exact numeric model tokens.
- Units W→kW and VA→kVA, decimal commas, numeric ranges and combined AND constraints.
- Separate rated, maximum, engine, consumed and apparent power; input lower bound versus output voltage; dedicated TIG DC current.
- No kVA→kW conversion. Missing required attributes exclude a product.
- `stabilizer from 45 V` in Russian (`от 45 В`) requires `input_min <= 45`; low-voltage intent ranks known lower bounds ascending without an arbitrary cutoff.
- Unqualified generator power means rated power; other categories default to consumed power. Specify an attribute alias for a different meaning.
- Plain numbers with units mean equality, `от`/`at least` mean inclusive minimum, `до`/`under` inclusive maximum. Range endpoints are inclusive.
- Features and multiple fuels are conjunctive; price queries require a matching currency. No currency conversion.
- Extensible attribute registry and optional `SemanticProvider` protocol. No model adapter is bundled.

## Import and integration

[Catalog schema](docs/catalog.md) · [API](docs/api.md) · [Architecture](docs/architecture.md) · [Research](docs/research.md) · [Validation](docs/validation.md) · [Release plan](docs/release.md).

Imports accept bounded UTF-8 JSON/CSV data offline. The web demo is read-only. Catalog replacement requires restarting the process; no unauthenticated write endpoint exists.

```sh
pip install '.[api,test]'
pytest -q
python examples/benchmark.py
python examples/integration.py
docker build -t smartcatalog .
docker run --rm -p 127.0.0.1:8000:8000 smartcatalog
```

## Limits

Linear scan, in-memory catalogs; not intended for large production search clusters. Language coverage is deliberately finite: no full morphology, arbitrary reasoning, negation, OR expressions or unit inference from prose. Features such as `silent` must be explicitly supplied by the catalog owner. The core does not verify physical safety or equipment sizing. Apply reverse-proxy limits and authentication before public deployment. See [SECURITY.md](SECURITY.md).

Contributions with reproducible queries and synthetic fixtures are welcome: [CONTRIBUTING.md](CONTRIBUTING.md). No adoption, performance or neural capabilities are implied beyond the recorded checks.
