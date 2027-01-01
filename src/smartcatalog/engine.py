"""Strict attribute filtering plus deterministic lexical ranking."""
from copy import deepcopy
from dataclasses import asdict
from difflib import SequenceMatcher
from typing import Protocol
from .catalog import validate
from .query import parse, normalize

class SemanticProvider(Protocol):
    """Optional local scorer; strict constraints always apply before reranking."""
    def score(self, query: str, product: dict) -> float: ...

class SearchEngine:
    def __init__(self, products, *, attributes=None, semantic: SemanticProvider | None = None):
        self.products = deepcopy(validate(products))
        self.attributes, self.semantic = attributes, semantic

    def search(self, text, limit=20):
        if not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ValueError('Limit must be 1–100')
        q, hits = parse(text, self.attributes), []
        for p in self.products:
            attrs, reasons = p.get('attributes', {}), []
            if q.category and p['category'] != q.category: continue
            if any(f not in p.get('features', []) for f in q.features): continue
            if any(f not in p.get('fuels', []) for f in q.fuels): continue
            if q.currency and p.get('currency') != q.currency: continue
            if q.low_voltage and 'input_min' not in attrs: continue
            valid = True
            for c in q.constraints:
                v = p.get('price') if c.attribute == 'price' else attrs.get(c.attribute)
                if v is None or not {'eq': lambda: abs(v-c.value) <= 1e-9, 'ge': lambda: v >= c.value, 'le': lambda: v <= c.value}[c.op]():
                    valid = False
                    break
                reasons.append(f'{c.attribute}: {v} {c.op} {c.value}')
            if not valid: continue
            words = normalize(' '.join(str(p.get(k, '')) for k in ('name', 'brand', 'model', 'description', 'category'))).split()
            scores = [max((1 if t == w else SequenceMatcher(None, t, w).ratio() if len(t) >= 4 and not any(ch.isdigit() for ch in t) else 0 for w in words), default=0) for t in q.terms]
            if scores and min(scores) < .75: continue
            reasons += [f'category: {q.category}'] if q.category else []
            reasons += [f'feature: {f}' for f in q.features] + [f'fuel: {f}' for f in q.fuels]
            reasons += [f'text: {t}' for t in q.terms]
            score = round(sum(scores) + len(reasons), 4)
            if self.semantic: score += self.semantic.score(text, deepcopy(p))
            hits.append({'product': deepcopy(p), 'score': score, 'reasons': reasons})
        hits.sort(key=lambda h: ((h['product']['attributes']['input_min'] if q.low_voltage else 0), -h['score'], h['product']['id']))
        return {'query': asdict(q), 'total': len(hits), 'hits': hits[:limit], 'method': 'rules+lexical' if not self.semantic else 'rules+custom-scorer'}
