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

A clause combines conditions with AND. Separate alternative clauses with `or`, `или` or `либо`. For clarity repeat all shared conditions in each clause. A later clause inherits the first category if it has no category of its own. It does not inherit attribute limits, features or excluded values. A product appearing in several alternatives is returned once with its best clause. Query responses include all alternatives and the matching clause number.

Use `without gas`, `без инвертора`, `not steam` or equivalent configured aliases for exclusion of a recognized fuel, feature or category. For fuel/feature exclusions an omitted field is unknown and does not qualify. An explicit empty array declares known absence. Numeric negation, nested or grouped Boolean expressions, and negative quantities are outside this grammar. Recognized unsupported or incomplete syntax returns HTTP 422 with `unsupported_query`. A valid query with no matching SKU returns 200 with an empty list. Unrecognized plain words remain lexical terms.

Use `from 8 kW` for a lower bound, `under 8 kW` for an inclusive upper bound and `7000 W to 8 kW` for an inclusive range. Stabilizer queries using `from` or `от` for the working minimum mean the product's lower bound must be at most that value. Currency is matched as an explicit condition. No currency conversion. Single edit spelling corrections are conservative, apply to alphabetic terms, and require a unique correction. Numeric model tokens are exact.

The grammar is deliberately finite. Use explicit field labels when a unit has multiple meanings. `generator rated power 8 kW maximum power 9 kW` applies two independent constraints. Scope fillers such as `for home` are ignored, and they do not certify meaningful suitability.
