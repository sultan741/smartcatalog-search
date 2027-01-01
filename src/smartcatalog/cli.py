import argparse
from pathlib import Path

from .catalog import MAX_BYTES, decode_json, load_catalog
from .config import DEFAULT_CONFIG, SearchConfig

def read_bounded(path, limit):
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f'File exceeds {limit} bytes')
    return data

def main():
    parser = argparse.ArgumentParser(description='Serve a local catalog (JSON or CSV)')
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    try:
        config = SearchConfig.from_dict(decode_json(read_bounded(args.config, 250_000).decode('utf-8-sig'))) if args.config else DEFAULT_CONFIG
        products = load_catalog(read_bounded(args.catalog, MAX_BYTES),
                                args.catalog.suffix.lstrip('.').lower(), config=config)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        parser.error(str(exc))
    try:
        import uvicorn
        from .api import create_app
    except ImportError:
        parser.error("Install the API extra: pip install 'smartcatalog-search[api]'")
    uvicorn.run(create_app(products, config=config), host=args.host, port=args.port)
