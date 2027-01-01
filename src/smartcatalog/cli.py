import argparse
from pathlib import Path
from .catalog import load_catalog
from .api import create_app

def main():
    parser = argparse.ArgumentParser(description='Serve a local catalog (JSON or CSV)')
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    with args.catalog.open('rb') as stream:
        products = load_catalog(stream.read(5_000_001), args.catalog.suffix.lstrip('.'))
    import uvicorn
    uvicorn.run(create_app(products), host=args.host, port=args.port)
