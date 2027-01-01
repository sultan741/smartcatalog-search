"""Package the real Python core and synthetic catalog for a static browser host."""
import argparse
import base64
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'src' / 'smartcatalog'
RUNTIME = 'https://cdn.jsdelivr.net/pyodide/v0.28.3/full/'

def build(destination):
    code = BytesIO()
    with ZipFile(code, 'w', compression=ZIP_DEFLATED) as archive:
        for module in ('__init__', 'catalog', 'config', 'engine', 'query', 'schema', 'text'):
            archive.write(PACKAGE / f'{module}.py', f'smartcatalog/{module}.py')
        archive.write(ROOT / 'examples' / 'catalog.json', 'catalog.json')
    encoded = base64.b64encode(code.getvalue()).decode('ascii')
    loader = (ROOT / 'examples' / 'browser-runtime.js').read_text(encoding='utf-8')
    loader = loader.replace('__PYTHON_ZIP__', encoded).replace('__PYODIDE_HOME__', RUNTIME)
    page = (PACKAGE / 'static' / 'index.html').read_text(encoding='utf-8')
    page = page.replace('href="/docs">REST API documentation',
                        'href="https://github.com/sultan741/smartcatalog-search/tree/main#readme">Project documentation')
    page = page.replace('<!-- browser-runtime -->',
                        f'<script async src="{RUNTIME}pyodide.js"></script><script>{loader}</script>')
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'index.html').write_text(page, encoding='utf-8')
    (destination / '.nojekyll').touch()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    build(parser.parse_args().destination)
