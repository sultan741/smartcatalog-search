let engineRuntime;
const runtimeScript = document.querySelector('script[src$="/pyodide.js"]');
const runtimeAvailable = new Promise((resolve, reject) => {
  if (window.loadPyodide) resolve();
  else {
    runtimeScript.addEventListener('load', resolve, {once: true});
    runtimeScript.addEventListener('error', () => reject(new Error('Could not load Python runtime.')), {once: true});
  }
});
// An early network error should surface when the user presses Search.
runtimeAvailable.catch(() => {});

async function startPython() {
  await runtimeAvailable;
  const python = await loadPyodide({indexURL: '__PYODIDE_HOME__'});
  const archive = Uint8Array.from(atob('__PYTHON_ZIP__'), character => character.charCodeAt(0));
  python.unpackArchive(archive, 'zip');
  python.runPython(`
import json
from pathlib import Path
from smartcatalog import SearchEngine, load_catalog
engine = SearchEngine(load_catalog(Path("catalog.json").read_bytes()))

def query_json(query):
    try:
        return json.dumps(engine.search(query))
    except ValueError as exc:
        return json.dumps({"error": str(exc)})
`);
  return python.globals.get('query_json');
}

window.smartCatalogSearch = async query => {
  engineRuntime ??= startPython();
  const execute = await engineRuntime;
  const result = JSON.parse(execute(query));
  if (result.error) throw new Error(result.error);
  return result;
};
