# SmartCatalog Search

Local, explainable Russian and English catalog search for Python 3.11+. SmartCatalog combines typed predicates with lexical ranking. The core uses the Python standard library. The REST API and browser demo are optional. MIT license. [Русский](README.ru.md).

```sh
python -m venv .venv
. .venv/bin/activate
pip install '.[api]'
smartcatalog examples/catalog.json
```

Open [the local demo](http://127.0.0.1:8000) or [interactive API docs](http://127.0.0.1:8000/docs). The default catalog is synthetic.

Try `generator from 8 kW`, `Стабилизатор от 45 В`, `Cordless drill with two batteries`, or `compressor 50 L or generator without gas`. The engine distinguishes types of power and voltage, checks known values, and explains each match. Queries use inclusive ranges and typed unit conversions. Apparent and active power remain separate.

Test electronics, appliances, and building materials with `smartcatalog examples/industry-catalog.json --config examples/industry-config.json`. Config files define categories, aliases, attributes, units and feature/fuel names. See the [query grammar](docs/query-config.md).

Load a catalog with `load_catalog(data, format="json")` and search it with `SearchEngine(products).search(query)`. Use the same `config` on both calls when extending the schema. See [integration, local public-data example, and self-hosting](docs/integration.md), [catalog format](docs/catalog.md), [API](docs/api.md), [architecture](docs/architecture.md), and [stage 2 audit](docs/audit-v0.1.0.md).

This release candidate supports a bounded grammar and in-memory scans. The optional scoring interface can host a custom scorer. Embeddings and full language reasoning are future work. See the [release plan](docs/release.md) and [roadmap](ROADMAP.md).

```sh
pip install '.[api,test]'
pytest -q
python examples/evaluate.py
python examples/load_test.py
```

Use synthetic or explicitly approved samples in contributions. See [CONTRIBUTING](CONTRIBUTING.md) and [SECURITY](SECURITY.md).
