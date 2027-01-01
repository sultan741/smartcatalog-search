import json
from pathlib import Path
import pytest
from smartcatalog import SearchEngine, load_catalog
from smartcatalog.query import parse
from smartcatalog.schema import ATTRIBUTES, Attribute

@pytest.fixture
def engine():
    return SearchEngine(load_catalog(Path('examples/catalog.json').read_bytes()))

def ids(engine, query):
    return [h['product']['id'] for h in engine.search(query)['hits']]

@pytest.mark.parametrize('query,expected', [
 ('Генератор для дома на 8 кВт',['g8']),
 ('Генератор на бензине и газе',['g8']),
 ('Стабилизатор от 45 В',['s35','s45']),
 ('Стабилизатор для низкого напряжения',['s35','s45','s90']),
 ('Компрессор на 50 литров',['c50']),
 ('Шуруповёрт с двумя аккумуляторами',['d2']),
 ('Сварочный аппарат TIG DC на 200 ампер',['w200']),
 ('Инверторный генератор до 100 000 рублей',['g8']),
 ('Silent inverter generator for home',['g8']),
 ('Cordless drill with two batteries',['d2']),
 ('генератр на 8000 Вт',['g8']),
 ('generator maximum power 8 kw',['g7']),
 ('generator from 7 to 8 kw',['g7','g8']),
 ('ExampleWorks G8',['g8']),
 ('Desk lamp',['lamp']),
 ('stabilizer 10 kva',['s35']),
 ('stabilizer output voltage 45 v',['su']),
])
def test_queries(engine,query,expected):
    assert ids(engine,query)==expected

def test_no_cross_dimension(engine):
    assert ids(engine,'stabilizer 10 kw')==[]
    assert ids(engine,'generator engine power 8 kw')==[]

def test_unknown_and_boundaries(engine):
    assert 'su' not in ids(engine,'Стабилизатор от 45 В')
    assert ids(engine,'generator до 7 kw')==['g7']
    assert ids(engine,'generator от 10 kw')==['g10']
    assert ids(engine,'generator 7,5 kw')==[]
    assert ids(engine,'generator 0 kw')==[]
    assert ids(engine,'G9')==[]

def test_explanations(engine):
    hit=engine.search('generator 8 kw')['hits'][0]
    assert 'rated_power: 8 eq 8.0' in hit['reasons']
    assert engine.search('generator')['method']=='rules+lexical'

@pytest.mark.parametrize('q',['',' '*10,'x'*501,'generator 8-7 kw'])
def test_invalid_query(engine,q):
    with pytest.raises(ValueError): engine.search(q)

def test_registry():
    registry={**ATTRIBUTES,'length':Attribute('l',('custom volume',))}
    q=parse('custom volume 20 l',registry)
    assert q.constraints[0].attribute=='length'

def test_no_mutation(engine):
    r=engine.search('generator');r['hits'][0]['product']['name']='changed'
    assert engine.search('generator')['hits'][0]['product']['name']!='changed'

@pytest.mark.parametrize('raw', [b'{}',b'null',b'NaN',b'[]'*4,b'\xff',b'x'*5_000_001,
 json.dumps([{'id':'x','name':'x','category':'x','attributes':{'rated_power':float('nan')}}]).encode(),
 json.dumps([{'id':'x','name':'x','category':'x','attributes':{'rated_power':True}}]).encode(),
 json.dumps([{'id':'x','name':'x','category':'x','features':'inverter'}]).encode()])
def test_import_rejects(raw):
    with pytest.raises(ValueError): load_catalog(raw)

def test_duplicates():
    p={'id':'x','name':'x','category':'x'}
    with pytest.raises(ValueError): load_catalog(json.dumps([p,p]).encode())

def test_csv():
    data=b'id,name,category,price,currency,attributes\nx,Lamp,lighting,12,USD,"{""consumed_power"":0.01}"\n'
    assert load_catalog(data,'csv')[0]['attributes']['consumed_power']==.01

@pytest.mark.parametrize('q',['generator -8 kw','generator −8 kw'])
def test_negative_rejected(engine,q):
    with pytest.raises(ValueError): engine.search(q)

def test_numeric_batteries(engine):
    assert ids(engine,'drill 2 batteries')==['d2']

def test_currency_is_required(engine):
    assert ids(engine,'generator under 100000 usd')==[]

def test_result_count_tracks_catalog(engine):
    rows=engine.products
    rows.append(dict(rows[0],id='extra'))
    assert SearchEngine(rows).search('generator 8 kw')['total']==2

def test_range_predicates(engine):
    assert ids(engine,'generator 7-8 kw')==['g7','g8']
    assert ids(engine,'generator 7.01-7.99 kw')==[]
    assert ids(engine,'generator rated power 8 kw maximum power 9 kw')==['g8']

def test_injection_remains_data():
    rows=[{'id':'x','name':'<script>alert(1)</script>','category':'other'}]
    assert load_catalog(json.dumps(rows).encode())[0]['name']==rows[0]['name']
    assert SearchEngine(rows).search('alert')['hits'][0]['product']['name'] == rows[0]['name']

def test_explicit_tig_label(engine):
    assert ids(engine, 'welder tig dc current 200 a') == ['w200']
