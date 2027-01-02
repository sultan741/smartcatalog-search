"""Read-only demo API. Catalog replacement is deliberately an offline operation."""
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from .engine import SearchEngine
from .config import DEFAULT_CONFIG
from .query import UnsupportedQuery

def create_app(products, *, config=DEFAULT_CONFIG):
    app = FastAPI(title='SmartCatalog Search', version='0.1.1rc2')
    engine = SearchEngine(products, config=config)
    @app.get('/health')
    def health(): return {'status': 'ok', 'products': len(engine.products)}
    @app.get('/search')
    def search(q: str = Query(min_length=1, max_length=500), limit: int = Query(default=20, ge=1, le=100),
               offset: int = Query(default=0, ge=0, le=50_000), stock_status: str | None = None):
        try: return engine.search(q, limit, offset=offset, stock_status=stock_status)
        except UnsupportedQuery as exc:
            raise HTTPException(422, {'code': 'unsupported_query', 'message': str(exc)}) from exc
        except ValueError as exc: raise HTTPException(422, str(exc)) from exc
    @app.get('/', response_class=HTMLResponse)
    def demo(): return Path(__file__).with_name('static').joinpath('index.html').read_text(encoding='utf-8')
    return app
