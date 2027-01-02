"""Bounded, atomic, data-only CSV/JSON import."""
import csv
import io
import json
import math
import re

from .config import DEFAULT_CONFIG

MAX_BYTES = 5_000_000
MAX_PRODUCTS = 50_000
STOCK_STATUSES = frozenset({'in_stock', 'out_of_stock', 'preorder', 'unknown'})

def _finite(value):
    return type(value) in (float, int) and 0 <= value <= 1e100 and math.isfinite(value)

def _check_json(value, depth=0):
    if depth > 12:
        raise ValueError('Catalog nested too deeply')
    if isinstance(value, str):
        value.encode('utf-8')
    elif type(value) in (int, float):
        if not -1e100 <= value <= 1e100:
            raise ValueError('Invalid JSON number')
    elif isinstance(value, list):
        for item in value:
            _check_json(item, depth + 1)
    elif isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError('Object keys must be strings')
            key.encode('utf-8')
            _check_json(item, depth + 1)
    elif value is not None and type(value) is not bool:
        raise ValueError('Value is not JSON data')

def validate(rows, *, config=DEFAULT_CONFIG):
    if not isinstance(rows, list) or len(rows) > MAX_PRODUCTS:
        raise ValueError('Catalog must be an array of at most 50000 products')
    ids = set()
    for product in rows:
        if not isinstance(product, dict):
            raise ValueError('Product must be an object')
        _check_json(product)
        for key in ('id', 'name', 'category'):
            value = product.get(key)
            if not isinstance(value, str) or not value.strip() or len(value) > 2000:
                raise ValueError(f'Invalid {key}')
        if product['id'] in ids:
            raise ValueError('Duplicate product id')
        ids.add(product['id'])
        for key in ('brand', 'model', 'description', 'uid', 'sku', 'article'):
            if key in product and (not isinstance(product[key], str) or len(product[key]) > 10000):
                raise ValueError(f'Invalid {key}')
        attrs = product.get('attributes', {})
        if not isinstance(attrs, dict) or len(attrs) > 100:
            raise ValueError('Invalid attributes')
        for key, value in attrs.items():
            spec = config.attributes.get(key)
            if spec and (not _finite(value) or (spec.unit == 'count' and int(value) != value)):
                raise ValueError(f'Invalid numeric attribute: {key}')
        if {'input_min', 'input_max'} <= config.attributes.keys() and {'input_min', 'input_max'} <= attrs.keys():
            if attrs['input_min'] > attrs['input_max']:
                raise ValueError('Reversed working input voltage bounds')
        for lower, upper in config.attribute_ranges.values():
            if lower in attrs and upper in attrs and attrs[lower] > attrs[upper]:
                raise ValueError(f'Reversed working bounds: {lower}/{upper}')
        if 'welding_current' in product:
            modes = product['welding_current']
            if not isinstance(modes, dict) or len(modes) > 24:
                raise ValueError('Invalid welding_current')
            for mode, interval in modes.items():
                if (mode not in config.welding_modes and mode != 'tig_dc'
                        or not isinstance(interval, list) or len(interval) != 2
                        or not all(_finite(value) for value in interval)
                        or interval[0] > interval[1]):
                    raise ValueError(f'Invalid welding current bounds: {mode}')
        if 'stock_status' in product and (not isinstance(product['stock_status'], str)
                or product['stock_status'] not in STOCK_STATUSES):
            raise ValueError('Invalid stock_status')
        currency = product.get('currency')
        if 'currency' in product and (not isinstance(currency, str) or not re.fullmatch('[A-Z]{3}', currency)):
            raise ValueError('Invalid currency')
        if 'price' in product and (not _finite(product['price']) or not currency):
            raise ValueError('Price requires a finite nonnegative value and currency')
        for key in ('features', 'fuels', 'categories', 'purposes'):
            if key not in product:
                continue
            values = product[key]
            if (not isinstance(values, list) or len(values) > 100
                    or any(not isinstance(value, str) or not 1 <= len(value.strip()) <= 200 for value in values)):
                raise ValueError(f'Invalid {key}')
    return rows

def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key[:80]}')
        result[key] = value
    return result

def _reject_constant(value):
    raise ValueError(f'Invalid JSON constant: {value}')

def decode_json(text):
    return json.loads(text, object_pairs_hook=_object, parse_constant=_reject_constant)

def _csv(text):
    reader = csv.DictReader(io.StringIO(text, newline=''), strict=True)
    fields = reader.fieldnames or []
    if not {'id', 'name', 'category'} <= set(fields) or len(fields) != len(set(fields)):
        raise ValueError('Invalid or duplicate CSV headers')
    rows = []
    for row in reader:
        if len(rows) >= MAX_PRODUCTS:
            raise ValueError('Too many CSV rows')
        if None in row or None in row.values():
            raise ValueError('CSV column count does not match header')
        for key in ('attributes', 'features', 'fuels', 'categories', 'purposes', 'welding_current'):
            if row.get(key):
                row[key] = decode_json(row[key])
            else:
                row.pop(key, None)
        if row.get('price'):
            row['price'] = float(row['price'])
        else:
            row.pop('price', None)
        for key in ('currency', 'stock_status'):
            if not row.get(key):
                row.pop(key, None)
        rows.append(row)
    return rows

def load_catalog(data: bytes, format: str = 'json', *, config=DEFAULT_CONFIG):
    if len(data) > MAX_BYTES:
        raise ValueError('Catalog exceeds 5 MB')
    try:
        text = data.decode('utf-8-sig')
        if format == 'json':
            rows = decode_json(text)
        elif format == 'csv':
            rows = _csv(text)
        else:
            raise ValueError('Supported formats: json, csv')
        return validate(rows, config=config)
    except (UnicodeError, json.JSONDecodeError, csv.Error, RecursionError, TypeError) as exc:
        raise ValueError('Malformed catalog') from exc
