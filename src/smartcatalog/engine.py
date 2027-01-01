"""Strict attribute filtering plus deterministic lexical ranking."""
from copy import deepcopy
from dataclasses import asdict, replace
from heapq import nsmallest
import math
from typing import Protocol

from .catalog import validate
from .config import DEFAULT_CONFIG, normalize
from .query import WORD, one_edit, parse_clauses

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
        for product in self.products:
            words = ' '.join(product.get(key, '') for key in
                             ('name', 'brand', 'model', 'description', 'category'))
            self._tokens[product['id']] = frozenset(WORD.findall(normalize(words)))
        self._vocabulary = set().union(*self._tokens.values())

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
        if query.category and product['category'] != query.category:
            return None
        for group in ('features', 'fuels'):
            if not all(value in product.get(group, ()) for value in getattr(query, group)):
                return None
        for group, value in query.excluded:
            if group == 'categories':
                if product['category'] == value:
                    return None
            elif group not in product or value in product[group]:
                # Omitted fields describe unknown data. Explicit [] means known absence.
                return None
        low = self.config.low_voltage_attribute
        if query.low_voltage and low not in attrs:
            return None
        reasons = []
        for condition in query.constraints:
            expected = condition.value
            if condition.attribute == 'price':
                actual = product.get('price')
                if product.get('currency') != condition.currency:
                    return None
            else:
                actual = attrs.get(condition.attribute)
            if actual is None:
                return None
            equal = math.isclose(actual, expected, rel_tol=1e-12, abs_tol=0)
            matches = {'eq': equal, 'ge': actual >= expected or equal,
                       'le': actual <= expected or equal,
                       'lt': actual < expected and not equal,
                       'gt': actual > expected and not equal}
            if not matches[condition.op]:
                return None
            reasons.append(f'{condition.attribute}: {actual} {condition.op} {expected}')
        words = self._tokens[product['id']]
        if any(resolved not in words for _, resolved in terms):
            return None
        if query.category:
            reasons.append(f'category: {query.category}')
        reasons.extend(f'feature: {value}' for value in query.features)
        reasons.extend(f'fuel: {value}' for value in query.fuels)
        reasons.extend(f'excluded {group}: {value}' for group, value in query.excluded)
        reasons.extend(f'text: {term}' if term == resolved else f'text: {term} → {resolved}'
                       for term, resolved in terms)
        if query.low_voltage:
            reasons.append(f'{low}: {attrs[low]}')
        score = len(reasons) + sum(1 if term == resolved else .5 for term, resolved in terms)
        return score, reasons

    def search(self, text, limit=20):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('Limit must be 1–100')
        queries = parse_clauses(text, self.config)
        clauses = [(query, self._text_terms(query.terms)) for query in queries]
        order_by_voltage = all(query.low_voltage for query in queries)
        hits = []
        for product in self.products:
            best = None
            for index, (query, terms) in enumerate(clauses):
                match = self._match(product, query, terms)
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
        best_hits = nsmallest(limit, hits, key=lambda hit: hit[0])
        result = {
            'query': asdict(queries[0]),
            'total': len(hits),
            'hits': [{'product': deepcopy(product), 'score': -key[1], 'reasons': reasons}
                     | ({'clause': branch + 1} if len(clauses) > 1 else {})
                     for key, product, reasons, branch in best_hits],
            'method': 'rules+custom-scorer' if self.semantic else 'rules+lexical',
        }
        if len(clauses) > 1:
            result['query']['alternatives'] = [asdict(query) for query in queries]
        return result
