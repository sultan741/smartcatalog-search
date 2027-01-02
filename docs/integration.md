# Integrate an existing store

1. Export a small batch of public products to UTF-8 CSV or a JSON array. Use a stable product ID. Start with one category and one meaningful attribute.
2. Describe source columns using the mapping format. Keys are canonical fields. A string identifies a source column. `{"value":"laptop"}` supplies a fixed value. `{"column":"Department","values":{"Computers":"laptop"}}` translates an enumerated category or feature value. Feature/fuel translations return arrays. Missing input stays missing. Unknown enum values fail the import with the row number.
3. Add a local vocabulary and units for the category. Use the same config for conversion and search. CSV export headers are exact and use commas. Numeric cells accept decimal points or commas in quoted fields. Missing numeric cells are omitted.

```sh
pip install '.[api]'
smartcatalog-adapt examples/vendor-export.csv examples/vendor-mapping.json \
  --config examples/industry-config.json > converted.json
smartcatalog converted.json --config examples/industry-config.json
curl -G http://127.0.0.1:8000/search --data-urlencode 'q=ноутбук от 16 гб'
```

The example returns SKU DX16 and leaves the unknown-memory item out. Network calls are not part of the adapter. The converter emits only mapped canonical fields. Keep originals and only replace the deployed export after a successful conversion and smoke test. To avoid replacing an existing good file on failure, write to a temporary path and rename it after success.

[Catalog contract](catalog.md) and [REST API](api.md) explain fields and responses.

## Local public-data sample from SvarExpert

```sh
smartcatalog examples/public-data/svar-experts.json
```

Three public generator cards illustrate the workflow. Try `генератор на 5 кВт`, `generator maximum power 5.5 kW`, and `инверторный генератор 8,5 кВт`. Only publicly listed product identifiers, names, brand/model and selected technical facts are used. Individual source URLs are included for verification. The file is a manually curated snapshot, not a live feed or the full store catalog. Missing values are left unknown. The store is not contacted when starting the example.

## Self-host an interactive public demo

Use the default synthetic catalog in the Docker image. Bind the container port to loopback and expose it with an existing reverse proxy on a host you control. No SaaS account, paid API, domain purchase or cloud subscription is required by the app. A public host still needs network reachability and a trusted HTTPS endpoint.

```sh
docker build -t smartcatalog-demo .
docker run --rm --name smartcatalog-demo --memory=256m --cpus=1 \
  -p 127.0.0.1:8000:8000 smartcatalog-demo
```

Proxy incoming HTTPS to `http://127.0.0.1:8000`. Set request rate, connection and timeout limits at the proxy, and disable query logging if shoppers might enter personal information. Serve only synthetic or explicitly approved fields, since the read-only response includes supplied metadata. Users can run the demo locally with the same commands and no proxy. No public deployment is required to exercise the demo.

## Candidate replay on a private staging host

Create a separate environment for each engine version and load the same
read-only, fingerprinted source snapshot. Run the existing baseline and replay
the new candidate without modifying the production route. Preserve the frozen
expectations. Record ambiguous intent and missing technical facts separately,
and approve any revised fixtures before comparing again.

For pages, follow `next_offset` until null. Keep the snapshot unchanged and
report unstable ordering or changed totals as a measurement failure. Capture
full-set precision/recall, exact identifier top-1 and nDCG@5 separately. Time the
same page size over the same transport for both implementations. Report cold
load, warm serial and concurrent measurements separately and collect process RSS.
