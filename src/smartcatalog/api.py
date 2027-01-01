"""Read-only demo API. Catalog replacement is deliberately an offline operation."""
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from .engine import SearchEngine

def create_app(products):
    app = FastAPI(title='SmartCatalog Search', version='0.1.0a1')
    engine = SearchEngine(products)
    @app.get('/health')
    def health(): return {'status': 'ok', 'products': len(engine.products)}
    @app.get('/search')
    def search(q: str = Query(min_length=1, max_length=500), limit: int = Query(default=20, ge=1, le=100)):
        try: return engine.search(q, limit)
        except ValueError as exc: raise HTTPException(422, str(exc)) from exc
    @app.get('/', response_class=HTMLResponse)
    def demo(): return Path(__file__).with_name('static').joinpath('index.html').read_text()
    return app
