"""Map a local vendor export to the canonical catalog without guessing values."""
import argparse
import csv
import io
import json
from pathlib import Path

from .catalog import MAX_BYTES, MAX_PRODUCTS, decode_json, validate
from .cli import read_bounded
from .config import DEFAULT_CONFIG, SearchConfig

TEXT_FIELDS = {'id', 'name', 'category', 'brand', 'model', 'description', 'currency', 'uid', 'sku', 'article', 'stock_status'}
MAPPED_FIELDS = TEXT_FIELDS | {'price', 'attributes', 'features', 'fuels', 'categories', 'purposes', 'welding_current'}

def _number(value):
    if isinstance(value, bool):
        raise ValueError('Boolean is not a quantity')
    if not isinstance(value, (str, int, float)):
        raise ValueError('Expected a number or a numeric string')
    return float(value.strip().replace(',', '.') if isinstance(value, str) else value)

def adapt_rows(rows, mapping, *, config=DEFAULT_CONFIG):
    if not isinstance(rows, list) or len(rows) > MAX_PRODUCTS:
        raise ValueError('Expected a bounded array of export records')
    if not isinstance(mapping, dict) or set(mapping) - MAPPED_FIELDS:
        raise ValueError('Unknown mapped field')
    if not {'id', 'name', 'category'} <= mapping.keys():
        raise ValueError('Map id, name and category')
    attributes = mapping.get('attributes', {})
    if not isinstance(attributes, dict) or set(attributes) - config.attributes.keys():
        raise ValueError('Map attributes declared in the search config')
    output = []
    for index, row in enumerate(rows, 1):
        try:
            if not isinstance(row, dict):
                raise ValueError('Expected an object')
            product = {}
            for key, source in mapping.items():
                if key == 'attributes':
                    continue
                if isinstance(source, str):
                    value = row.get(source)
                elif isinstance(source, dict) and set(source) == {'value'}:
                    value = source['value']
                elif isinstance(source, dict) and set(source) == {'column', 'values'} and isinstance(source['values'], dict):
                    original = row.get(source['column'])
                    if original in (None, ''):
                        continue
                    if original not in source['values']:
                        raise ValueError(f'Unmapped source value for {key}')
                    value = source['values'][original]
                else:
                    raise ValueError(f'Invalid mapping for {key}')
                if value in (None, ''):
                    continue
                if key == 'welding_current' and isinstance(value, str):
                    value = decode_json(value)
                product[key] = _number(value) if key == 'price' else value
            product['attributes'] = {}
            for attr, rule in attributes.items():
                if not isinstance(rule, dict) or set(rule) != {'column', 'unit'}:
                    raise ValueError(f'Attribute mapping requires column and unit: {attr}')
                dimension, factor = config.units.get(rule['unit'], (None, None))
                if dimension != config.attributes[attr].unit:
                    raise ValueError(f'Incompatible source unit: {attr}')
                value = row.get(rule['column'])
                if value not in (None, ''):
                    product['attributes'][attr] = _number(value) * factor
            validate([product], config=config)
            output.append(product)
        except (ValueError, KeyError, TypeError, OverflowError) as exc:
            raise ValueError(f'Export row {index}: {exc}') from exc
    return validate(output, config=config)

def main():
    parser = argparse.ArgumentParser(description='Convert a local CSV/JSON export to canonical JSON on stdout')
    parser.add_argument('source', type=Path)
    parser.add_argument('mapping', type=Path)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    try:
        config = SearchConfig.from_dict(decode_json(read_bounded(args.config, 250_000).decode('utf-8-sig'))) if args.config else DEFAULT_CONFIG
        mapping = decode_json(read_bounded(args.mapping, 250_000).decode('utf-8-sig'))
        text = read_bounded(args.source, MAX_BYTES).decode('utf-8-sig')
        if args.source.suffix.lower() == '.csv':
            reader = csv.DictReader(io.StringIO(text, newline=''), strict=True)
            fields = reader.fieldnames or []
            if not fields or len(fields) != len(set(fields)):
                raise ValueError('Invalid or duplicate CSV header')
            rows = []
            for row in reader:
                if None in row or None in row.values() or len(rows) >= MAX_PRODUCTS:
                    raise ValueError('Invalid CSV shape or row count')
                rows.append(row)
        elif args.source.suffix.lower() == '.json':
            rows = decode_json(text)
        else:
            raise ValueError('Source must be CSV or JSON')
        result = json.dumps(adapt_rows(rows, mapping, config=config),
                            ensure_ascii=False, allow_nan=False)
        if len(result.encode('utf-8')) > MAX_BYTES:
            raise ValueError('Converted catalog exceeds 5 MB')
        print(result)
    except (OSError, ValueError, TypeError, KeyError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))
