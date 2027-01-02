"""Strict attribute filtering plus deterministic lexical ranking."""
from collections import defaultdict
from copy import deepcopy
from dataclasses import asdict, replace
from heapq import nsmallest
import math
from typing import Protocol

from .catalog import STOCK_STATUSES, validate
from .config import DEFAULT_CONFIG, normalize
from .query import Query, WORD, one_edit, parse_clauses
from .text import repair_layout

IDENTIFIERS = ('id', 'uid', 'sku', 'article', 'model')

def _numeric_match(actual, op, expected):
    equal = math.isclose(actual, expected, rel_tol=1e-12, abs_tol=0)
    if op == 'eq':
        return equal
    if op == 'ge':
        return actual >= expected or equal
    if op == 'le':
        return actual <= expected or equal
    if op == 'lt':
        return actual < expected and not equal
    return actual > expected and not equal

def _welding_evidence(product, config, mode, conditions):
    """Use one complete, confirmed interval for every current predicate."""
    attrs = product.get('attributes', {})
    candidates = dict(product.get('welding_current', {}))
    for kind, field in (('generic', 'current'), ('tig_dc', 'tig_dc_current')):
        if kind in candidates:
            continue
        bounds = config.attribute_ranges.get(field, ())
        if bounds and any(bound in attrs for bound in bounds):
            if all(bound in attrs for bound in bounds):
                candidates[kind] = [attrs[bound] for bound in bounds]
        elif field in attrs:
            candidates[kind] = [attrs[field], attrs[field]]
    for kind, (low, high) in candidates.items():
        if mode and mode != kind:
            continue
        reasons = []
        for condition in conditions:
            field, op, value = condition.attribute, condition.op, condition.value
            if op in ('eq', 'covers') and field in ('current', 'tig_dc_current'):
                upper = condition.upper if condition.upper is not None else value
                if not (_numeric_match(low, 'le', value) and _numeric_match(high, 'ge', upper)):
                    break
                reasons.append(f'welding current ({kind}): [{low}, {high}] A covers [{value}, {upper}] A')
            else:
                actual = low if field == 'tig_dc_min' else high
                if not _numeric_match(actual, op, value):
                    break
                reasons.append(f'welding current ({kind}): {actual} A {op} {value} A')
        else:
            return reasons
    return None

class SemanticProvider(Protocol):
    """Optional local scorer; strict constraints apply before reranking."""
    def score(self, query: str, product: dict) -> float: ...

class SearchEngine:
    def __init__(self, products, *, attributes=None, semantic: SemanticProvider | None = None,
                 config=None):
        if config is not None and attributes is not None:
            raise ValueError('Pass either config or attributes')
        self.config = config or (replace(DEFAULT_CONFIG, attributes=attributes)
                                 if attributes is not None else DEFAULT_CONFIG)
        self.products = deepcopy(validate(products, config=self.config))
        self.semantic = semantic
        self._tokens = {}
        self._identifiers = defaultdict(dict)
        self._categories = {}
        self._by_category = defaultdict(list)
        self._brands = {}
        for product in self.products:
            pid = product['id']
            categories = {product['category'], *product.get('categories', [])}
            self._categories[pid] = categories
            for category in categories:
                self._by_category[category].append(product)
            brand = normalize(product.get('brand', ''))
            self._brands[pid] = self.config.brand_lookup.get(brand, brand)
            words = ' '.join([*(product.get(key, '') for key in
                               ('name', 'brand', 'description', *IDENTIFIERS)), *categories])
            self._tokens[pid] = frozenset(WORD.findall(normalize(words)))
            for key in reversed(IDENTIFIERS):
                value = product.get(key, '').strip()
                if value:
                    self._identifiers[normalize(value)][pid] = (product, key)
        self._vocabulary = set().union(*self._tokens.values())
        self._layout_words = self._vocabulary | self.config.vocabulary.keys()

    def _text_terms(self, terms):
        resolved = []
        for term in terms:
            replacement = term
            if len(term) >= 5 and term.isalpha() and term not in self._vocabulary:
                candidates = [word for word in self._vocabulary
                              if word.isalpha() and one_edit(term, word)]
                if len(candidates) == 1:
                    replacement = candidates[0]
            resolved.append((term, replacement))
        return resolved

    def _match(self, product, query, terms):
        attrs = product.get('attributes', {})
        pid = product['id']
        categories = self._categories[pid]
        if query.category and query.category not in categories:
            return None
        if query.stock_status and product.get('stock_status', 'unknown') != query.stock_status:
            return None
        if query.brands and any(brand != self._brands[pid] for brand in query.brands):
            return None
        modes = product.get('welding_current', {})
        for group in ('features', 'fuels'):
            if not all(value in product.get(group, ()) or (group == 'features' and value in modes)
                       for value in getattr(query, group)):
                return None
        if (query.welding_mode and query.welding_mode not in modes and
                query.welding_mode not in product.get('features', ())):
            return None
        for group, value in query.excluded:
            if group == 'categories':
                if value in categories:
                    return None
            elif (group == 'features' and value in modes) or group not in product or value in product[group]:
                # Omitted fields describe unknown data. Explicit [] means known absence.
                return None
        low = self.config.low_voltage_attribute
        if query.low_voltage and low not in attrs:
            return None
        reasons = []
        for purpose in query.purposes:
            rules = self.config.purpose_requirements.get(purpose)
            if rules:
                if not all(name in attrs and _numeric_match(attrs[name], op, value)
                           for name, op, value in rules):
                    return None
                evidence = ', '.join(f'{name}: {attrs[name]} {op} {value}'
                                     for name, op, value in rules)
                reasons.append(f'purpose: {purpose} ({evidence})')
            elif purpose in product.get('purposes', ()):
                reasons.append(f'purpose: {purpose} (declared)')
            else:
                return None
        constraints = query.constraints
        if constraints and (query.welding_mode or 'welder' in categories):
            current_fields = ('current', 'tig_dc_current', 'tig_dc_min', 'tig_dc_max')
            current = [condition for condition in constraints if condition.attribute in current_fields]
            if current:
                evidence = _welding_evidence(product, self.config, query.welding_mode, current)
                if evidence is None:
                    return None
                reasons.extend(evidence)
                constraints = [condition for condition in constraints if condition.attribute not in current_fields]
        for condition in constraints:
            expected = condition.value
            field = condition.attribute
            if field == 'price':
                actual = product.get('price')
                if product.get('currency') != condition.currency:
                    return None
            else:
                actual = attrs.get(field)
            pair = self.config.attribute_ranges.get(field)
            if pair and any(bound in attrs for bound in pair):
                if not all(bound in attrs for bound in pair):
                    return None
                lower, maximum = (attrs[bound] for bound in pair)
                if condition.op in ('eq', 'covers'):
                    right = condition.upper if condition.upper is not None else expected
                    if not (_numeric_match(lower, 'le', expected) and _numeric_match(maximum, 'ge', right)):
                        return None
                    reasons.append(f'{field}: [{lower}, {maximum}] covers [{expected}, {right}]')
                    continue
                actual = maximum
            if actual is None or condition.op == 'covers' or not _numeric_match(actual, condition.op, expected):
                return None
            reasons.append(f'{field}: {actual} {condition.op} {expected}')
        words = self._tokens[pid]
        if any(resolved not in words for _, resolved in terms):
            return None
        if query.category:
            reasons.append(f'category: {query.category}')
        reasons.extend(f'feature: {value}' for value in query.features)
        reasons.extend(f'fuel: {value}' for value in query.fuels)
        reasons.extend(f'excluded {group}: {value}' for group, value in query.excluded)
        reasons.extend(f'text: {term}' if term == resolved else f'text: {term} → {resolved}'
                       for term, resolved in terms)
        reasons.extend(f'brand: {brand}' for brand in query.brands)
        if query.stock_status:
            reasons.append(f'stock_status: {query.stock_status}')
        if query.low_voltage:
            reasons.append(f'{low}: {attrs[low]}')
        score = len(reasons) + sum(1 if term == resolved else .5 for term, resolved in terms)
        return score, reasons

    def search(self, text, limit=20, *, offset=0, stock_status=None):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('Limit must be 1–100')
        if type(offset) is not int or not 0 <= offset <= 50_000:
            raise ValueError('Offset must be 0–50000')
        if stock_status is not None and (not isinstance(stock_status, str) or stock_status not in STOCK_STATUSES):
            raise ValueError('Invalid stock_status')
        if not isinstance(text, str) or not text.strip() or len(text) > 500:
            raise ValueError('Query must contain 1–500 characters')
        normalized = normalize(text)
        exact = self._identifiers.get(normalized)
        if exact:
            hits = []
            for product, key in sorted(exact.values(), key=lambda item: item[0]['id']):
                if stock_status is not None and product.get('stock_status', 'unknown') != stock_status:
                    continue
                reasons = [f'exact {key}: {product[key]}']
                if stock_status:
                    reasons.append(f'stock_status: {stock_status}')
                hits.append({'product': product, 'score': 1, 'reasons': reasons})
            query = Query(terms=[normalized], stock_status=stock_status)
            result = {'query': asdict(query), 'total': len(hits), 'method': 'rules+lexical',
                      'hits': deepcopy(hits[offset:offset+limit])}
            result['query']['exact_identifier'] = normalized
            self._page(result, offset, limit)
            return result
        normalized, replacements = repair_layout(normalized, self._layout_words)
        for phrase, clarification in self.config.clarifications.items():
            if normalized == phrase or normalized.startswith(phrase + ' '):
                guidance = {'status': 'clarification_required', **clarification}
                result = {'query': asdict(Query(terms=WORD.findall(normalized), stock_status=stock_status)),
                          'total': 0, 'hits': [], 'method': 'rules+lexical'}
                result['query']['guidance'] = [guidance]
                self._page(result, offset, limit)
                return result
        queries = parse_clauses(normalized, self.config)
        for query in queries:
            query.warnings.extend(f'Keyboard layout: {word}' for word in replacements)
            if stock_status:
                if query.stock_status and query.stock_status != stock_status:
                    raise ValueError('Contradictory stock filters')
                query.stock_status = stock_status
        clauses = [(query, self._text_terms(query.terms)) for query in queries]
        order_by_voltage = all(query.low_voltage for query in queries)
        hits = []
        purposes = {purpose for query in queries for purpose in query.purposes}
        confirmed_purposes = set()
        category = queries[0].category
        candidates = (self._by_category.get(category, ()) if category and
                      all(query.category == category for query in queries) else self.products)
        for product in candidates:
            best = None
            for index, (query, terms) in enumerate(clauses):
                match = self._match(product, query, terms)
                if match is not None and query.purposes:
                    confirmed_purposes.update(query.purposes)
                if match is not None and (best is None or match[0] > best[0]):
                    best = (*match, index)
            if best is None:
                continue
            score, reasons, branch = best
            if self.semantic:
                adjustment = self.semantic.score(text, deepcopy(product))
                if not math.isfinite(adjustment) or not math.isfinite(score + adjustment):
                    raise ValueError('Custom score must be finite')
                score += adjustment
            priority = product['attributes'][self.config.low_voltage_attribute] if order_by_voltage else 0
            hits.append(((priority, -score, product['id']), product, reasons, branch))
        best_hits = nsmallest(offset + limit, hits, key=lambda hit: hit[0])[offset:]
        result = {
            'query': asdict(queries[0]),
            'total': len(hits),
            'hits': [{'product': deepcopy(product), 'score': -key[1], 'reasons': reasons}
                     | ({'clause': branch + 1} if len(clauses) > 1 else {})
                     for key, product, reasons, branch in best_hits],
            'method': 'rules+custom-scorer' if self.semantic else 'rules+lexical',
        }
        if not hits and any(query.purposes for query in queries):
            result['query']['warnings'].append('No products with sufficient evidence for the requested purpose.')
        if purposes:
            result['query']['guidance'] = [
                {'purpose': purpose, 'status': 'confirmed'} if purpose in confirmed_purposes else {
                    'purpose': purpose, 'status': 'insufficient_evidence',
                    'required': list(self.config.purpose_guidance.get(purpose, ())),
                    'suggested_categories': sorted({query.category for query in queries
                                                    if purpose in query.purposes and query.category}),
                }
                for purpose in sorted(purposes)
            ]
        if len(clauses) > 1:
            result['query']['alternatives'] = [asdict(query) for query in queries]
        self._page(result, offset, limit)
        return result

    @staticmethod
    def _page(result, offset, limit):
        result['offset'] = offset
        result['limit'] = limit
        result['next_offset'] = offset + limit if offset + limit < result['total'] else None
