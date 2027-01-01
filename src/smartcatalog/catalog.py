"""Bounded, atomic, data-only CSV/JSON import; never fetch URLs or execute input."""
import csv
import io
import json
import math
from .schema import ATTRIBUTES

MAX_BYTES = 5_000_000
MAX_PRODUCTS = 50_000

def validate(rows):
    if not isinstance(rows, list) or len(rows) > MAX_PRODUCTS:
        raise ValueError("Catalog must be an array of at most 50000 products")
    result, ids = [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Product must be an object")
        p = dict(row)
        for key in ("id", "name", "category"):
            if not isinstance(p.get(key), str) or not p[key].strip() or len(p[key]) > 2000:
                raise ValueError(f"Invalid {key}")
        if p['id'] in ids:
            raise ValueError("Duplicate product id")
        ids.add(p['id'])
        for key in ("brand", "model", "description", "currency"):
            if key in p and (not isinstance(p[key], str) or len(p[key]) > 10000):
                raise ValueError(f"Invalid {key}")
        attrs = p.get("attributes", {})
        if not isinstance(attrs, dict) or len(attrs) > 100:
            raise ValueError("Invalid attributes")
        for key, value in attrs.items():
            if key in ATTRIBUTES and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                raise ValueError(f"Invalid numeric attribute: {key}")
        if "price" in p and (isinstance(p['price'], bool) or not isinstance(p['price'], (int, float)) or not math.isfinite(p['price']) or p['price'] < 0):
            raise ValueError("Invalid price")
        for key in ("features", "fuels"):
            if key in p and (not isinstance(p[key], list) or len(p[key]) > 100 or any(not isinstance(v, str) or len(v) > 200 for v in p[key])):
                raise ValueError(f"Invalid {key}")
        result.append(p)
    return result

def load_catalog(data: bytes, format: str = "json"):
    if len(data) > MAX_BYTES:
        raise ValueError("Catalog exceeds 5 MB")
    try:
        text = data.decode("utf-8-sig")
        if format == "json":
            rows = json.loads(text)
        elif format == "csv":
            rows = list(csv.DictReader(io.StringIO(text)))
            for row in rows:
                row['attributes'] = json.loads(row.get('attributes') or '{}')
                for key in ('features', 'fuels'):
                    row[key] = json.loads(row.get(key) or '[]')
                if row.get('price'):
                    row['price'] = float(row['price'])
                else:
                    row.pop('price', None)
        else:
            raise ValueError("Supported formats: json, csv")
        return validate(rows)
    except (UnicodeError, json.JSONDecodeError, csv.Error, RecursionError, TypeError) as exc:
        raise ValueError("Malformed catalog") from exc
