from pathlib import Path
from fastapi.testclient import TestClient
from smartcatalog import load_catalog
from smartcatalog.api import create_app

client=TestClient(create_app(load_catalog(Path('examples/catalog.json').read_bytes())))
def test_routes():
    assert client.get('/health').json()['products']==13
    assert client.get('/').status_code==200
    assert client.get('/openapi.json').status_code==200
    r=client.get('/search',params={'q':'generator 8 kw'})
    assert r.status_code==200 and r.json()['total']==1

def test_validation():
    for params in ({'q':''},{'q':'x'*501},{'q':'x','limit':101},{'q':'x','limit':0}):
        assert client.get('/search',params=params).status_code==422
    assert client.post('/catalog',json=[]).status_code==404
