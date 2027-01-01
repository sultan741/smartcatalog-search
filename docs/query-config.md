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

For stabilizers, a bare voltage point or range, or explicit `input voltage`, means the required working voltage must fit inside the product's documented interval. For `stabilizer 150–250 V`, this means `input_min <= 150` and `input_max >= 250`. Both values must be known. The one-sided shorthand `stabilizer from 45 V` checks the lower working edge alone. To compare a single catalog bound directly, use `minimum input voltage` or `maximum input voltage`. `output voltage` checks a separate field.

Single edit spelling corrections apply to alphabetic terms and require a unique correction. Numeric model tokens are exact.

The grammar is deliberately finite. Use explicit field labels when a unit has multiple meanings. `generator rated power 8 kW maximum power 9 kW` applies two independent constraints. Scope fillers such as `for home` are ignored, and they do not certify meaningful suitability.
