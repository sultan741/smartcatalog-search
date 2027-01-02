# SmartCatalog Search

[![CI](https://github.com/sultan741/smartcatalog-search/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sultan741/smartcatalog-search/actions/workflows/ci.yml) [![GitHub release](https://img.shields.io/github/v/release/sultan741/smartcatalog-search)](https://github.com/sultan741/smartcatalog-search/releases/latest)

Local, explainable Russian and English catalog search for Python 3.11+. SmartCatalog combines typed predicates with lexical ranking. The core uses the Python standard library. The REST API and browser demo are optional. MIT license. [Русский](README.ru.md).

```sh
python -m venv .venv
. .venv/bin/activate
pip install '.[api]'
smartcatalog examples/catalog.json
```

Open [the local demo](http://127.0.0.1:8000) or [interactive API docs](http://127.0.0.1:8000/docs). The default catalog is synthetic.

Try `generator from 8 kW`, `Стабилизатор от 45 В`, `Cordless drill with two batteries`, or `compressor 50 L or generator without gas`. The engine distinguishes types of power and voltage, checks known values, and explains each match. Queries use inclusive ranges and typed unit conversions. Apparent and active power remain separate. `generator 8 kW on petrol or diesel` applies 8 kW to both fuels. A stabilizer voltage interval is matched against both documented working input bounds.

## How search works

```mermaid
flowchart LR
  A["RU or EN query"] --> B["Normalize units and terms"]
  B --> C["Parse alternatives and constraints"]
  C --> D["Filter the catalog"]
  D --> E["Rank and explain results"]
  F["CSV or JSON catalog"] --> G["Validate attributes"]
  G --> D
```

[Download v0.1.0, including the browser demo](https://github.com/sultan741/smartcatalog-search/releases/tag/v0.1.0). The demo archive runs the Python engine in your browser and includes a synthetic catalog. See [static demo setup](docs/release.md#browser-demo) and the [mobile screenshot](https://github.com/sultan741/smartcatalog-search/releases/download/v0.1.0/demo-390.png).

![SmartCatalog Search showing matched stabilizers and their voltage limits](https://github.com/sultan741/smartcatalog-search/releases/download/v0.1.0/demo-1440.png)

Test electronics, appliances, and building materials with `smartcatalog examples/industry-catalog.json --config examples/industry-config.json`. Config files define categories, aliases, attributes, units and feature/fuel names. See the [query grammar](docs/query-config.md).

Load a catalog with `load_catalog(data, format="json")` and search it with `SearchEngine(products).search(query)`. Use the same `config` on both calls when extending the schema. See [integration, local public-data example, and self-hosting](docs/integration.md), [catalog format](docs/catalog.md), [API](docs/api.md), [architecture](docs/architecture.md), the [stage 2 audit](docs/audit-v0.1.0.md), and the [v0.1.0 validation notes](docs/final-validation.md).

Version 0.1.0 supports a bounded grammar and in-memory scans. The optional scoring interface can host a custom scorer. Embeddings and full language reasoning are future work. See the [release plan](docs/release.md) and [roadmap](ROADMAP.md).

```sh
pip install '.[api,test]'
pytest -q
python examples/evaluate.py
python examples/load_test.py
```

Use synthetic or explicitly approved samples in contributions. See [CONTRIBUTING](CONTRIBUTING.md) and [SECURITY](SECURITY.md).

The 0.1.1 candidate adds exact identifiers, keyboard-layout correction,
configurable brand aliases, stock filtering, stable pagination and documented
working-range coverage. See [query grammar](docs/query-config.md#011-candidate-grammar)
and [private staging replay](docs/integration.md#candidate-replay-on-a-private-staging-host).
