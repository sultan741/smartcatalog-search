# Catalog contract

UTF-8 JSON array, or CSV with a header. Required nonempty string fields: `id`, `name`, `category`. IDs must be unique. Optional `brand`, `model`, `description`, `currency` are strings; `price` is finite and nonnegative. Currency is an explicit code (RUB, USD). Features/fuels are arrays of strings. CSV `attributes`, `features`, `fuels` cells contain JSON; quote CSV cells normally.

```json
[{"id":"demo","name":"Example generator","category":"generator","brand":"ExampleWorks","model":"G8","attributes":{"rated_power":8,"max_power":9},"features":["inverter"],"fuels":["petrol","gas"],"price":95000,"currency":"RUB"}]
```

Canonical numeric fields:

| Attribute | Unit | Meaning |
|---|---|---|
| rated_power | kW | Nominal electrical output |
| max_power | kW | Maximum electrical output |
| engine_power | kW | Mechanical engine power |
| consumed_power | kW | Electrical input power |
| apparent_power | kVA | Apparent power |
| input_min | V | Minimum working input voltage |
| input_max | V | Maximum working input voltage |
| output_voltage | V | Output voltage |
| tank_volume | L | Receiver volume |
| battery_count | count | Included batteries |
| tig_dc_current | A | Rated TIG DC current |
| current | A | General current, never a TIG DC fallback |
| noise | dB | Supplier-provided noise figure |

Categories with built-in RU/EN aliases: generator, stabilizer, compressor, drill, welder. Other category strings and arbitrary text are accepted. Features: inverter, silent, cordless, tig_dc. Fuels: petrol, gas. Import adapters must convert their own source units into these canonical units; query-side conversions do not normalize catalog values. Do not copy model-name numbers into missing attributes.

Limits: 5 MB encoded input, 50,000 rows, 100 attributes/product. Unknown attributes are preserved for integrations; declared custom attributes are checked by supplying the same config to the loader and engine. Imports are atomic: invalid rows reject the entire catalog. No network downloads, archive extraction, pickle or execution. Treat returned product text as untrusted; the demo uses textContent.

Stage 2 requires a currency code with price. Blank CSV feature/fuel cells omit the field; use `[]` to explicitly declare known absence. This matters for negation. Duplicate JSON keys, duplicate or ragged CSV headers/records, surrogates, excessive nesting and non-finite numeric values are rejected. Numeric attributes declared in the active configuration are validated by both loading and engine initialization. Unknown bounded JSON metadata remains visible to API callers. Use the external export adapter to include only necessary fields.

Populate both working voltage bounds from manufacturer data. Do not infer input limits from output ratings. Point and full-interval search requires both bounds. An explicit minimum-input-field comparison accepts older entries containing only the lower edge. Import rejects a documented minimum greater than the maximum.

## Fields used by the 0.1.1 candidate

- Optional string identifiers `uid`, `sku`, `article` and `model` are indexed
  alongside required `id`. Case and whitespace are normalized while
  punctuation remains significant. Duplicate business identifiers are allowed.
- Optional arrays `categories` and `purposes` retain overlapping category
  memberships and documented suitability codes. Do not populate purpose codes
  from product category or promotional wording alone.
- `stock_status` accepts `in_stock`, `out_of_stock`, `preorder`, `unknown`.
  Omission means unknown.
- For TIG DC, map documented current limits into `tig_dc_min` and
  `tig_dc_max`, and declare `tig_dc` in features. Never map the MMA, TIG AC or
  unspecified current into these fields. A documented scalar in `tig_dc_current`
  is supported for older imports. A single bound does not establish a range.
