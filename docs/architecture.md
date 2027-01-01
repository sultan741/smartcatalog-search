# Architecture and implementation plan

Pipeline: validate import → normalize query → category/feature/fuel recognition → typed numeric predicates → strict candidate filtering → lexical scoring → optional custom scorer → deterministic ordering and evidence.

Modules: catalog (bounded parsing), schema (attribute definitions/units), query (inspectable constraints), engine (filter/rank), api (optional REST), cli (local launch), static (dependency-free demo). No database, worker queue, remote requests or mandatory model runtime. Library usage remains independent of FastAPI.

MVP sequence: schema and parser; strict engine; synthetic fixtures and regression cases; REST and responsive demo; documentation, packaging, CI; alpha review PR. Future stages are in ROADMAP.md.

Extension: pass `attributes={**ATTRIBUTES, "custom": Attribute("l", ("custom volume",))}` to SearchEngine for custom quantity phrases. Category alias expansion currently requires editing the registry in query.py. Pass an object implementing `SemanticProvider.score(query, product)` for future local reranking. It sees only candidates satisfying strict numeric constraints. No vector index or model is bundled. Adapters must return deterministic finite scores; production resource isolation is the integrator's responsibility.

Tradeoffs: finite phrases instead of unrestricted NLP, canonical importer schema instead of guessing missing values, O(N) scans instead of infrastructure. Known limitations include generic token fallback for unknown phrases, category ambiguity in multi-category queries and incomplete linguistic coverage. Alpha API/schema may change before stable 1.0.
