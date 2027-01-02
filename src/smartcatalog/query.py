"""Inspect a bounded RU/EN query as a disjunction of strict clauses."""
from decimal import Decimal
from dataclasses import dataclass, field, replace
from functools import lru_cache
import math
import re

from .config import DEFAULT_CONFIG, SearchConfig, normalize

WORD = re.compile(r'[^\W_]+(?:[-_][^\W_]+)*', re.UNICODE)
STOP = set('для дома на с и в the for home on with and a аппарат'.split())
NUMBER = r'\d+(?:[.,]\d+)?'
LOW = r'\b(?:(?:от\s+)?низк\w*\s+напряж\w*|low voltage|при (?:сильных )?просадках(?: сети)?|при слабой сети)\b'
NEGATION = r'\b(?:без|without|excluding|not|не)\s+'
MINIMUM = r'от|from|over|at least|не менее|>=|≥'
MAXIMUM = r'до|under|up to|at most|не более|<=|≤'
STRICT = {'>': 'gt', '<': 'lt', 'over': 'gt', 'under': 'lt', 'выше': 'gt', 'ниже': 'lt',
          'более': 'gt', 'меньше': 'lt'}
EXACT_OPERATOR = r'выше|ниже|более|меньше|[<>]'
APPROXIMATE = r'около|примерно|приблизительно|about|approximately'
STOCK = {'in_stock': r'в наличии|in stock', 'out_of_stock': r'нет в наличии|не в наличии|out of stock',
         'preorder': r'под заказ|preorder'}
INPUT_RANGE_LABELS = {'input voltage', 'входное напряжение'}
UNSUPPORTED = re.compile(rf'[()|!<>=≤≥]|\b(?:except|unless|кроме|либо\s+либо|between|{APPROXIMATE})\b')
CURRENCIES = {'руб': 'RUB', 'рублей': 'RUB', 'рубля': 'RUB', '₽': 'RUB', 'rub': 'RUB',
              'usd': 'USD', '$': 'USD', 'eur': 'EUR', '€': 'EUR'}

class UnsupportedQuery(ValueError):
    """The parser cannot safely represent the requested condition."""

@dataclass(frozen=True)
class Constraint:
    attribute: str
    op: str
    value: float
    currency: str | None = None
    upper: float | None = None

@dataclass(frozen=True)
class Approximation:
    attribute: str
    unit: str
    target: float
    lower: float
    upper: float
    method: str
    tolerance: float

@dataclass
class Query:
    category: str | None = None
    constraints: list[Constraint] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    fuels: list[str] = field(default_factory=list)
    terms: list[str] = field(default_factory=list)
    excluded: list[tuple[str, str]] = field(default_factory=list)
    low_voltage: bool = False
    currency: str | None = None
    warnings: list[str] = field(default_factory=list)
    brands: list[str] = field(default_factory=list)
    purposes: list[str] = field(default_factory=list)
    stock_status: str | None = None
    welding_mode: str | None = None
    approximations: list[Approximation] = field(default_factory=list)

def _pattern(names):
    return '|'.join(re.escape(n) for n in sorted(names, key=lambda n: (-len(n), n)))

def one_edit(a, b):
    """One insertion, deletion, substitution or adjacent transposition."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    if len(a) != len(b):
        mismatch = next((i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]), len(a))
        return a[mismatch:] == b[mismatch + 1:]
    changes = [i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]]
    if len(changes) <= 1:
        return True
    if len(changes) != 2:
        return False
    i, j = changes
    return j == i + 1 and a[i] == b[j] and a[j] == b[i]

@lru_cache(maxsize=32)
def _quantity_pattern(units):
    return re.compile(
        rf'(?<![\w.,-])(?:(?P<operator>{MINIMUM}|{MAXIMUM}|{EXACT_OPERATOR}|(?:{APPROXIMATE})(?=\s))\s*)?'
        rf'(?P<number>{NUMBER}(?: \d{{3}}\b)*)\s*'
        rf'(?:(?:(?P<first_unit>{_pattern(units)})\s*)?'
        rf'(?P<separator>-|–|—|to|до)\s*(?P<upper>{NUMBER}(?: \d{{3}}\b)*)\s*)?'
        rf'(?P<unit>{_pattern(units)})(?!\w)'
    )

def _value(number, factor):
    value = float(number.replace(' ', '').replace(',', '.')) * factor
    if not math.isfinite(value):
        raise UnsupportedQuery('Numeric value is too large')
    return value

def _price_shorthand(source, config):
    currency = config.default_currency
    explicit = _pattern(CURRENCIES)
    pattern = rf'(?<![\w.,])({NUMBER})\s*(?:тысяч(?:а|и)?|тыс\.?)(?!\w)(?:\s*({explicit})(?!\w))?'
    def expand(match):
        if currency is None and match[2] is None:
            raise UnsupportedQuery('Price shorthand requires a configured default currency')
        value = Decimal(match[1].replace(',', '.')) * 1000
        return f'{value:f} {match[2] or currency.casefold()}'
    source = re.sub(pattern, expand, source)
    if currency is not None:
        source = re.sub(
            rf'(?<!\w)((?:от|from)\s+{NUMBER}(?: \d{{3}})*\s+(?:до|to)\s+{NUMBER}(?: \d{{3}})*)(?=\s*$)',
            lambda match: f'{match[1]} {currency.casefold()}', source)
    return source

def _quantities(source, units):
    pattern = _quantity_pattern(tuple(units))
    for match in pattern.finditer(source):
        first, last = match['first_unit'], match['unit']
        # A standalone "до" starts another predicate after a complete
        # quantity with a different unit dimension. A range introduced by
        # "от" or joined by a dash still rejects inconsistent endpoints.
        if (first and units[first][0] != units[last][0] and match['separator'] == 'до'
                and not match['operator']):
            middle = match.start('separator')
            left = pattern.match(source, match.start(), middle)
            right = pattern.match(source, middle, match.end())
            if left and right:
                yield left
                yield right
                continue
        yield match

def _clause(source, config, inherited=None):
    query = Query()
    if re.search(r'\btig\s+(?:ac\s*/\s*dc|dc\s*/\s*ac)\b', source):
        raise UnsupportedQuery('Specify TIG AC or TIG DC in separate OR clauses')
    if re.search(r'(?<!\w)[-−]\d', source):
        raise UnsupportedQuery('Negative quantities are unsupported')
    battery_words = r'(?:batter(?:y|ies)|аккумулятор\w*)'
    for number, forms in [(1, 'one|одним|один|одной'), (2, 'two|двумя|два')]:
        source = re.sub(rf'\b(?:{forms}) (?={battery_words}\b)', f'{number} ', source)
    source = re.sub(r'\bбез аккумулятор(?:а|ов)\b', '0 аккумуляторов', source)
    source = re.sub(r'\b(?:в диапазоне|with range)\s+(?=(?:от|from|\d))', '', source)
    source = re.sub(r'\b(?:при просадке до|at a sag of)\s+(?=\d)', '', source)
    source = _price_shorthand(source, config)
    currencies = dict(CURRENCIES)
    if config.default_currency:
        currencies[config.default_currency.casefold()] = config.default_currency
    units = {**config.units, **{key: ('price', 1) for key in currencies}}
    quantities = list(_quantities(source, units))
    masked = list(source)
    for match in quantities:
        masked[match.start():match.end()] = ' ' * len(match[0])
    labels = config.attribute_aliases
    # Consume a label only when it attaches to a compatible quantity.
    selected = []
    previous_end = 0
    for match in quantities:
        unit = match['unit']
        dimension, factor = units[unit]
        context = source[previous_end:match.start()]
        explicit = None
        coverage = False
        if labels:
            label = re.search(rf'(?<![\w-])({_pattern(labels)})\s*(?:на\s+|of\s+)?$', context)
            if label:
                explicit = labels[label[1]]
                coverage = label[1] in INPUT_RANGE_LABELS
                if config.attributes[explicit].unit != dimension:
                    raise UnsupportedQuery('Unit does not match attribute')
                start = previous_end + label.start()
                masked[start:match.start()] = ' ' * (match.start() - start)
        selected.append((match, dimension, factor, explicit, coverage))
        previous_end = match.end()

    residual = ''.join(masked)
    if any(field == 'tig_dc_current' for _, _, _, field, _ in selected):
        query.features.append('tig_dc')
    low = re.search(LOW, residual)
    if low:
        query.low_voltage = True
        residual = re.sub(LOW, ' ', residual)
    stock_phrases = {phrase: state for state, forms in STOCK.items() for phrase in forms.split('|')}
    stock_pattern = rf'(?<![\w-])({_pattern(stock_phrases)})(?![\w-])'
    stock_states = {stock_phrases[m[1]] for m in re.finditer(stock_pattern, residual)}
    if len(stock_states) > 1:
        raise UnsupportedQuery('Contradictory stock conditions')
    if stock_states:
        query.stock_status = stock_states.pop()
        residual = re.sub(stock_pattern, ' ', residual)
    vocabulary = config.vocabulary
    pattern = re.compile(rf'(?<![\w-])({NEGATION})?({_pattern(vocabulary)})(?![\w-])') if vocabulary else None
    categories = set()
    welding_modes = set()

    def accept(group, key, negative=False):
        if negative:
            if group not in ('features', 'fuels', 'categories'):
                raise UnsupportedQuery('Only category, feature and fuel negation is supported')
            query.excluded.append((group, key))
        elif group == 'categories':
            categories.add(key)
        elif group == 'synonyms':
            query.terms.append(key)
        elif group == 'welding_modes':
            welding_modes.add(key)
        else:
            getattr(query, group).append(key)

    def recognize(match):
        group, key = vocabulary[match[2]]
        accept(group, key, bool(match[1]))
        return ' '

    if pattern:
        residual = pattern.sub(recognize, residual)
    if 'tig_dc' in query.features or any(
        field in ('tig_dc_min', 'tig_dc_max') for _, _, _, field, _ in selected
    ):
        welding_modes.add('tig_dc')
    if len(welding_modes) > 1:
        raise UnsupportedQuery('Use a separate OR clause for each welding mode')
    query.welding_mode = next(iter(welding_modes), None)
    if query.welding_mode and any(dimension == 'a' for _, dimension, _, _, _ in selected):
        residual = re.sub(r'\b(?:сварочный ток|ток|welding current|current)\b', ' ', residual)
    if UNSUPPORTED.search(residual) or re.search(r'\b(?:без|without|excluding|not|не)\b', residual) or re.search(r'\b(?:from|under|over|от|до|выше|ниже|более|меньше|at least|at most|up to)\b', residual):
        raise UnsupportedQuery('Unsupported or incomplete condition')
    if quantities and re.search(rf'(?<![\w-])(?:{_pattern(units)})(?![\w-])', residual):
        # A standalone Russian В is also a common preposition.
        without_preposition = re.sub(r'\bв\b', ' ', residual)
        if re.search(rf'(?<![\w-])(?:{_pattern(units)})(?![\w-])', without_preposition):
            raise UnsupportedQuery('Extra unit outside a numeric condition')
    if re.search(r'\b(?:для|for)\b', residual):
        # Keep the original generic home wording parseable, but disclose that
        # the engine has not verified suitability without a purpose rule.
        if re.search(r'\b(?:для|for)\s+[\w-]+', residual):
            query.warnings.append('Suitability not verified: no configured purpose evidence.')
    # Request fillers are ignored only when a substantive condition remains.
    residual = re.sub(r'\b(?:нужен|нужна|нужно|подберите|покажите)\b', ' ', residual)
    for token in WORD.findall(residual):
        if token in STOP:
            continue
        corrections = {entry for alias, entry in vocabulary.items()
                       if entry[0] == 'categories' and len(token) >= 5
                       and token.isalpha() and alias.isalpha() and one_edit(token, alias)}
        if len(corrections) == 1:
            accept(*corrections.pop())
            query.warnings.append(f'Category spelling correction: {token}')
        elif len(corrections) > 1:
            raise UnsupportedQuery('Ambiguous category spelling')
        else:
            query.terms.append(token)
    if len(categories) > 1:
        raise UnsupportedQuery('Use OR between alternative categories')
    query.category = next(iter(categories), inherited)
    if query.low_voltage:
        if config.low_voltage_category is None or query.category not in (None, config.low_voltage_category):
            raise UnsupportedQuery('Low-voltage ordering is not configured for this category')
        query.category = config.low_voltage_category
        query.warnings.append('Ranked by minimum working input voltage; no threshold assumed.')

    for match, dimension, factor, explicit, coverage in selected:
        prefix, upper, unit = match['operator'], match['upper'], match['unit']
        currency = currencies.get(unit)
        if currency and query.currency not in (None, currency):
            raise UnsupportedQuery('Mixed currencies in one clause')
        if currency:
            query.currency = currency
        field_name = explicit
        if not field_name:
            if currency:
                field_name = 'price'
            elif dimension == 'a' and 'tig_dc' in query.features and 'tig_dc_current' in config.attributes:
                field_name = 'tig_dc_current'
            else:
                field_name = config.defaults.get(query.category, {}).get(dimension, config.defaults.get('*', {}).get(dimension))
        if not field_name:
            raise UnsupportedQuery(f'Name the attribute for {unit}')
        first_dimension, first_factor = units.get(match['first_unit'], (dimension, factor))
        if first_dimension != dimension or (match['first_unit'] and currency and currencies.get(match['first_unit']) != currency):
            raise UnsupportedQuery('Range units do not match')
        number = _value(match['number'], first_factor)
        coverage = coverage or (not explicit and dimension == 'v'
                                and query.category == config.low_voltage_category
                                and field_name == 'input_min')
        if upper:
            if prefix not in (None, 'from', 'от'):
                raise UnsupportedQuery('A comparator cannot qualify a complete range')
            high = _value(upper, factor)
            if high < number:
                raise UnsupportedQuery('Reversed numeric range')
            if coverage:
                _cover_input(query, number, high, config)
            elif (field_name in config.attribute_ranges or
                  (field_name == 'current' and (query.category == 'welder' or query.welding_mode))):
                query.constraints.append(Constraint(field_name, 'covers', number, upper=high))
            else:
                query.constraints.extend([Constraint(field_name, 'ge', number, currency),
                                          Constraint(field_name, 'le', high, currency)])
        elif prefix and re.fullmatch(APPROXIMATE, prefix):
            if coverage or field_name not in config.approximation:
                raise UnsupportedQuery('Approximation is disabled for this attribute')
            method, tolerance = config.approximation[field_name]
            margin = number * tolerance if method == 'relative' else tolerance
            lower, high = max(0, number - margin), number + margin
            if not math.isfinite(high):
                raise UnsupportedQuery('Approximate range is too large')
            query.approximations.append(Approximation(field_name, dimension, number, lower, high, method, tolerance))
            query.constraints.extend([Constraint(field_name, 'ge', lower), Constraint(field_name, 'le', high)])
        elif coverage and prefix in (None, 'от', 'from'):
            _cover_input(query, number, number, config)
        else:
            op = STRICT.get(prefix)
            if op is None:
                op = 'le' if prefix and re.fullmatch(MAXIMUM, prefix) else 'ge' if prefix else 'eq'
            if coverage:
                raise UnsupportedQuery('Use a voltage interval or name the minimum or maximum input voltage')
            query.constraints.append(Constraint(field_name, op, number, currency))
    if not any((categories, query.low_voltage, query.constraints, query.terms, query.features, query.fuels, query.excluded,
                query.brands, query.purposes, query.stock_status, query.welding_mode)):
        raise UnsupportedQuery('Query contains no search condition')
    query.terms = list(dict.fromkeys(query.terms))
    query.features = list(dict.fromkeys(query.features))
    return query

def _cover_input(query, start, end, config):
    if 'input_min' not in config.attributes or 'input_max' not in config.attributes:
        raise UnsupportedQuery('Both working input voltage bounds must be configured')
    query.constraints.extend([Constraint('input_min', 'le', start),
                              Constraint('input_max', 'ge', end)])

def _check_consistency(query):
    if (('categories', query.category) in query.excluded
            or any(value in getattr(query, group) for group, value in query.excluded
                   if group in ('features', 'fuels'))):
        raise UnsupportedQuery('Contradictory included and excluded conditions')
    bounds = {}
    for constraint in query.constraints:
        if (constraint.op == 'eq' and constraint.attribute in ('current', 'tig_dc_current')
                and (query.category == 'welder' or query.welding_mode)):
            # A requested operating point is not an equality on the maximum.
            continue
        low, high = bounds.setdefault(constraint.attribute, ([], []))
        if constraint.op in ('ge', 'gt', 'eq'):
            low.append((constraint.value, constraint.op == 'gt'))
        if constraint.op in ('le', 'lt', 'eq'):
            high.append((constraint.value, constraint.op == 'lt'))
    for low, high in bounds.values():
        if low and high:
            a, strict_a = max(low)
            reversed_b, strict_b = max((-value, strict) for value, strict in high)
            b = -reversed_b
            equal = math.isclose(a, b, rel_tol=1e-12, abs_tol=0)
            if (a > b and not equal) or (equal and (strict_a or strict_b)):
                raise UnsupportedQuery('Contradictory numeric conditions')

def parse_clauses(text, config=DEFAULT_CONFIG):
    if not isinstance(text, str) or not text.strip() or len(text) > 500:
        raise ValueError('Query must contain 1–500 characters')
    parts = re.split(r'(?<![\w-])(?:or|или|либо)(?![\w-])', normalize(text))
    if len(parts) > 8 or any(not part.strip() for part in parts):
        raise UnsupportedQuery('Expected one to eight nonempty OR clauses')
    first = _clause(parts[0], config)
    clauses = [first]
    shorthand = []
    alternative_group = None
    for part in parts[1:]:
        part = part.strip()
        alias = config.vocabulary.get(part)
        if alias in first.excluded or (alias and any(group == alias[0] for group, _ in first.excluded)
                                        and not getattr(first, alias[0], None)):
            raise UnsupportedQuery('Repeat the exclusion explicitly in each alternative')
        clause = _clause(part, config, inherited=first.category)
        # A standalone same-kind value replaces one alternative, preserving the
        # first clause's category, numeric conditions and other qualifiers.
        for group in ('fuels', 'features'):
            if len(getattr(first, group)) != 1 or len(getattr(clause, group)) != 1:
                continue
            if alias and alias[0] == group:
                alternative_group = group if alternative_group in (None, group) else 'mixed'
                clause = replace(first, **{group: [alias[1]]})
                shorthand.append(len(clauses))
                break
            if (not first.constraints and clause.constraints and not clause.terms
                    and not clause.excluded and not clause.low_voltage
                    and not clause.stock_status and not clause.purposes and not clause.brands
                    and not clause.welding_mode and not first.welding_mode
                    and clause.category == first.category
                    and not getattr(clause, 'features' if group == 'fuels' else 'fuels')):
                value = getattr(clause, group)[0]
                names = [name for name, entry in config.vocabulary.items() if entry == (group, value)]
                # A trailing numeric condition can be shared by a list of aliases.
                # Explicit complete clauses keep independent conditions.
                if (len(shorthand) == len(clauses) - 1
                        and len(clauses) == len(parts) - 1
                        and alternative_group in (None, group)
                        and re.match(rf'(?:{_pattern(names)})(?![\w-])\s+', part)):
                    constraint_fields = {'constraints': clause.constraints, 'currency': clause.currency,
                                         'approximations': clause.approximations}
                    clauses = [replace(item, **constraint_fields) for item in clauses]
                    clause = replace(clauses[0], **{group: [value]})
                    break
        clauses.append(clause)
    for clause in clauses:
        _check_consistency(clause)
    return clauses

def parse(text, attributes=None):
    """Compatibility helper for callers parsing a single clause."""
    config = DEFAULT_CONFIG if attributes is None else SearchConfig(attributes=attributes)
    clauses = parse_clauses(text, config)
    if len(clauses) != 1:
        raise UnsupportedQuery('Use parse_clauses for OR queries')
    return clauses[0]
