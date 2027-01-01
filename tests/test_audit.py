import json
from pathlib import Path

import pytest

from smartcatalog import SearchConfig, SearchEngine, UnsupportedQuery, load_catalog

def ids(engine, query):
    return [hit['product']['id'] for hit in engine.search(query)['hits']]

@pytest.fixture
def engine():
    return SearchEngine(load_catalog(Path('examples/catalog.json').read_bytes()))

@pytest.fixture
def industry():
    config = SearchConfig.from_dict(json.loads(Path('examples/industry-config.json').read_bytes()))
    products = load_catalog(Path('examples/industry-catalog.json').read_bytes(), config=config)
    return SearchEngine(products, config=config)

def test_fuel_words(engine):
    assert set(ids(engine, 'gasoline generator')) == {'g7', 'g8'}
    assert ids(engine, 'gas generator') == ['g8']
    assert ids(engine, 'generator on gasoline and gas') == ['g8']
    assert engine.search('gasoline generator')['query']['fuels'] == ['petrol']

def test_english_from_and_mixed_units(engine):
    assert ids(engine, 'generator from 8 kw') == ['g10', 'g8']
    assert ids(engine, 'stabilizer from 45 v') == ['s35', 's45']
    assert ids(engine, 'generator from 7000 W to 8 kW') == ['g7', 'g8']

def test_negation_requires_known_field(engine, industry):
    assert ids(engine, 'generator without gas') == ['g7']
    assert ids(engine, 'генератор без газа') == ['g7']
    assert ids(industry, 'washing machine without steam') == ['w6']

def test_or_dedup_and_constraints(engine, industry):
    assert set(ids(engine, 'drill or compressor')) == {'c50', 'd1', 'd2'}
    assert ids(engine, 'generator gasoline or gas').count('g8') == 1
    assert set(ids(industry, 'laptop 8 GB or 16 GB')) == {'l8', 'l16'}
    assert set(ids(industry, 'laptop 16 GB or утеплитель 5 см')) == {'l16', 'm50'}

@pytest.mark.parametrize('query', ['generator or', 'or generator', 'without unknown',
                                   'drill (gas or inverter)', 'generator from',
                                   'generator rated power 10 kva', 'для дома',
                                   'generator 8 kw except inverter', 'generator >> 8 kw'])
def test_unsupported_is_explicit(engine, query):
    with pytest.raises(UnsupportedQuery):
        engine.search(query)

def test_cross_industry_and_typos(industry):
    assert ids(industry, 'ноутубк от 16 гб') == ['l16']
    assert ids(industry, 'стиральная машина загрузка 6 кг') == ['w6']
    assert ids(industry, 'утеплитель толщина 5 см') == ['m50']
    assert set(ids(industry, 'quiet series')) == {'w6', 'w8'}
    assert ids(industry, 'Northwnd X-16') == ['l16']
    assert ids(industry, 'Northwind X-61') == []

@pytest.mark.parametrize('attributes', [{'memory': '16'}, {'memory': True}, {'memory': -1},
                                       {'extra': float('nan')}, {'extra': float('inf')}])
def test_bad_import(industry, attributes):
    row = {'id': 'l', 'name': 'Laptop', 'category': 'laptop', 'attributes': attributes}
    with pytest.raises(ValueError):
        load_catalog(json.dumps([row]).encode(), config=industry.config)
    with pytest.raises(ValueError):
        SearchEngine([row], config=industry.config)

@pytest.mark.parametrize('raw,fmt', [
    (b'[{"id":"a","id":"b","name":"a","category":"laptop"}]', 'json'),
    (b'id,name,name,category\na,a,a,a\n', 'csv'),
    (b'id,name,category\na,a,a,extra\n', 'csv'),
    (b'id,name,category\na,a\n', 'csv'),
    (b'[{"id":"a","name":"\\ud800","category":"a"}]', 'json'),
    (b'[{"id":"a","name":"a","category":"a","price":3}]', 'json'),
])
def test_malformed_import(raw, fmt):
    with pytest.raises(ValueError):
        load_catalog(raw, fmt)

def test_vendor_adapter(industry):
    from smartcatalog.adapt import adapt_rows
    mapping = json.loads(Path('examples/vendor-mapping.json').read_bytes())
    rows = [{'SKU':'X', 'Title':'Portable PC', 'Department':'Computers', 'RAM_GB':'16'},
            {'SKU':'Y', 'Title':'Portable PC', 'Department':'Computers'}]
    products = adapt_rows(rows, mapping, config=industry.config)
    assert ids(SearchEngine(products, config=industry.config), 'ноутбук 16 гб') == ['X']
    assert products[1]['attributes'] == {}
    rows[0]['Department'] = 'Unmapped'
    with pytest.raises(ValueError, match='Export row 1'):
        adapt_rows(rows, mapping, config=industry.config)

def test_empty_alternative(engine):
    with pytest.raises(UnsupportedQuery):
        engine.search('generator or and')
