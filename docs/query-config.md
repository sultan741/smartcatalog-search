# Search configuration and query grammar

Pass `--config examples/industry-config.json` or construct `SearchConfig.from_dict` and pass it to both the loader and engine. JSON overlays the built-in vocabulary. The library also accepts a directly constructed `SearchConfig` for installations replacing the built-in configuration.

| Section | Purpose |
| --- | --- |
| categories | Canonical product category to list of RU/EN aliases |
| attributes | Attribute ID to unit dimension and list of query labels |
| units | Typed alias to [dimension, positive scale to canonical value] |
| defaults | Category and dimension to default attribute, with a `*` fallback |
| features, fuels | Canonical set members to aliases |
| synonyms | Canonical text token to aliases, including phrases. Store the canonical token in a searchable catalog field |

A clause combines conditions with AND. Separate full alternatives with `or`, `или` or `либо`. Repeat the category in each full clause when its numeric and other conditions differ. Unqualified later full clauses inherit the first category. In a simple list of alternative fuels or features, the qualifying conditions are shared. For example, `generator 8 kW on petrol or diesel` and `generator petrol or diesel 8 kW` apply 8 kW to both fuels. Use explicit full clauses for mixed alternatives. A product appearing in several alternatives is returned once with its best clause. Query responses include all alternatives and the matching clause number.

Use `without gas`, `без инвертора`, `not steam` or equivalent configured aliases for exclusion of a recognized fuel, feature or category. For fuel/feature exclusions an omitted field is unknown and does not qualify. An explicit empty array declares known absence. Numeric negation, nested or grouped Boolean expressions, and negative quantities are outside this grammar. Recognized unsupported or incomplete syntax returns HTTP 422 with `unsupported_query`. A valid query with no matching SKU returns 200 with an empty list. Unrecognized plain words remain lexical terms.

Use `from 8 kW` or `>= 8 kW` for an inclusive lower bound, `up to 8 kW` or `<= 8 kW` for an inclusive upper bound, and `> 8 kW` / `< 8 kW` for strict comparisons. English `over` and `under` are strict. `7000 W to 8 kW` is an inclusive range. Comparators such as `<=` cannot qualify an entire range, and incompatible, reversed or contradictory predicates are rejected. Price comparison uses the explicit currency without conversion.

For stabilizers, a bare voltage point or range, or explicit `input voltage`, means the required working voltage must fit inside the product's documented interval. For `stabilizer 150–250 V`, this means `input_min <= 150` and `input_max >= 250`. Both values must be known. The shorthand `stabilizer from 45 V` checks whether the documented range covers 45 V. To compare a single catalog bound directly, use `minimum input voltage` or `maximum input voltage`. `output voltage` checks a separate field.

Single edit spelling corrections apply to alphabetic terms and require a unique correction. Numeric model tokens are exact.

The grammar is deliberately finite. Use explicit field labels when a unit has multiple meanings. `generator rated power 8 kW maximum power 9 kW` applies two independent constraints. Scope fillers such as `for home` are ignored, and they do not certify meaningful suitability.

## 0.1.1 candidate grammar

- Russian `выше` and `ниже` are strict, while `от` and `до` are inclusive.
  Phrases such as `с одним аккумулятором` and `без аккумуляторов` check a
  known count. Two adjacent quantities with different dimensions can form
  separate conditions, for example `220 В до 30 000 рублей`. Conflicting
  dimensions in an explicit range still produce an error.
- Configure `default_currency` (ISO code) for amounts such as `до 20 тысяч`
  without a currency and for a unitless `от N до M` price clause. Explicit
  currencies remain exact. The default configuration does not assume a currency.
- A stabilizer query such as `от 45 В` means it must operate at 45 V.
  Both documented input bounds must cover that point. Full interval queries
  require coverage of the entire interval. Use `minimum input voltage <= 45 V`
  for a lower-edge-only filter. This intentionally changes the old shorthand
  that returned units with an unknown or insufficient upper bound.
- `attribute_ranges` maps an attribute to two registered fields of the same
  dimension. For a known complete pair, equality tests membership and an
  interval tests coverage. Explicit inequalities compare the maximum capability.
  E.g. TIG DC 200 A asks for a working point, while `TIG DC не менее 200 А`
  asks for maximum capability of at least 200 A. Mode features remain separate.
- `brand_aliases` maps canonical product brand names to configured spelling or
  transliteration variants. Comparison uses the brand field. Keyboard-layout
  correction is limited to known alphabetic words and keeps literal words first.
  Russian word forms are supported by explicit domain aliases, not full morphology.
- `purposes` maps purpose IDs to phrases. A product needs a declared purpose
  or must satisfy all configured `purpose_requirements` for that purpose.
  Requirements are triples `[attribute, op, value]`. Rules, when provided,
  override declarations. Missing required data never satisfies a rule. The
  legacy generic `for home` filler can return exploratory matches with a
  suitability warning. No such result confirms sizing or safety.

## Welding current by mode

Catalog items can carry `"welding_current": {"mma": [20, 200], "tig_dc": [10, 160]}`.
Each pair is one confirmed inclusive operating interval in amperes. An equal pair records one confirmed point. Use `welding_modes` to add normalized mode IDs and query aliases, for example `{"micro_arc": ["micro arc"]}`. The bundled aliases cover MMA, MIG/MAG, TIG AC, FCAW and submerged-arc welding. TIG DC retains its existing public name and feature compatibility.

An unqualified welder-current query can use any single confirmed mode. An explicitly qualified query uses that mode. Required points and intervals must fit that mode's range. Ordered comparisons such as `at least 180 A` compare the documented maximum. All current predicates in one clause use the same interval. The result explains which mode and numbers matched. When only older current attributes exist, complete legacy ranges and documented scalar points remain usable. A partial interval does not establish a working range.

## Opt-in approximate quantities

```json
{
  "approximation": {
    "rated_power": ["relative", 0.1],
    "max_power": ["absolute", 0.5]
  }
}
```

The example treats `about 5 kW` on generator rated power as 4.5–5.5 kW inclusive. It lets `maximum power approximately 6 kW` search from 5.5 to 6.5 kW. An absolute margin uses the attribute's canonical unit after query unit conversion. The example tolerance is a catalog policy. Configure only attributes for which proximity is acceptable. The parser rejects approximation for voltage, current, counts and configured operating-range bounds. Strict comparisons and operating-range coverage retain their existing semantics. RU markers include «около», «примерно» and «приблизительно». The applied bounds are included in `query.approximations`.

## Clarifications and purpose guidance

Use `clarifications` to associate an ambiguous query phrase with a message and a configured category suggestion. A matching phrase at the start of the query produces empty exact hits with `query.guidance[].status = "clarification_required"`. The category suggestion is metadata.

```json
{
  "clarifications": {
    "current stabilizer": {
      "message": "Do you need current or voltage regulation?",
      "suggested_category": "stabilizer"
    }
  },
  "purposes": {"spraying": ["for spraying"]},
  "purpose_guidance": {"spraying": ["air demand", "working pressure"]}
}
```

A configured purpose still needs product evidence or matching `purpose_requirements`. Each recognized purpose in the result carries either `confirmed` or `insufficient_evidence`. The latter may include the inputs to ask for and suggested categories. These suggestions do not add products to the exact hit list. An input hint describes how to qualify the request. It does not assert which particular attribute every catalog item is missing.
