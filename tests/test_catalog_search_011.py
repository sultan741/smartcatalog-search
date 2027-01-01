from dataclasses import replace

import pytest

from smartcatalog import SearchConfig, SearchEngine, UnsupportedQuery
from smartcatalog.api import create_app
from fastapi.testclient import TestClient

def row(id, name, category, attrs=None, **extra):
    return {'id': id, 'name': name, 'category': category, 'attributes': attrs or {}, **extra}

def ids(result):
    return [hit['product']['id'] for hit in result['hits']]

def test_identifier_precedence_and_no_editing_identifiers():
    engine = SearchEngine([
        row('A051', 'Tool for workshop', 'tools', uid='900012312345', sku='A-380V', article='Q 48',
            model='NOVA 240 V'),
        row('B007', 'Catalog A-380V NOVA 240 V Q 48', 'tools'),
    ])
    for query in ('900012312345', 'A051', 'a-380v', 'Q 48', 'nova 240 v'):
        result = engine.search(query)
        assert ids(result) == ['A051']
        assert result['hits'][0]['reasons'][0].startswith('exact ')
    assert ids(engine.search('900012312346')) == []

def test_layout_brand_alias_and_word_form():
    config = SearchConfig.from_dict({'brand_aliases': {'Fjell': ['фьелль', 'фьелля']}})
    config = replace(config, default_currency='RUB')
    engine = SearchEngine([row('a','Portable unit','generator',{'rated_power':8},brand='Fjell'),
                           row('b','Fjell compatible','generator',{'rated_power':8},brand='Other')], config=config)
    assert ids(engine.search('генераторов фьелля')) == ['a']
    result = engine.search('utytyfnjh 8 кВт')
    assert result['total'] == 0  # Invalid keyboard spelling does not match by accident.
    query = 'генератор'.translate(str.maketrans('йцукенгшщзхъфывапролджэячсмитьбюё',
                                                "qwertyuiop[]asdfghjkl;'zxcvbnm,.`"))
    result = engine.search(query + ' 8 кВт')
    assert ids(result) == ['a', 'b']
    assert any('Keyboard layout' in warning for warning in result['query']['warnings'])

def test_mixed_quantities_prices_and_stock():
    config = SearchConfig.from_dict({'default_currency': 'RUB'})
    engine = SearchEngine([
        row('a', 'compressor', 'compressor', {'output_voltage': 220}, price=19990,currency='RUB',stock_status='in_stock'),
        row('b', 'compressor', 'compressor', {'output_voltage': 220}, price=30000,currency='RUB',stock_status='out_of_stock'),
        row('c', 'compressor', 'compressor', {'output_voltage': 380}, price=15000,currency='RUB'),
        row('d', 'compressor', 'compressor', {'output_voltage': 220}, price=19000,currency='USD'),
    ],config=config)
    assert ids(engine.search('компрессор 220 В до 30 000 рублей')) == ['a','b']
    assert ids(engine.search('компрессор 220 В до 20 тысяч рублей')) == ['a']
    assert ids(engine.search('компрессор 220 В от 20 000 до 30 000')) == ['b']
    assert ids(engine.search('компрессор в наличии')) == ['a']
    assert ids(engine.search('компрессор нет в наличии')) == ['b']
    with pytest.raises(UnsupportedQuery):
        engine.search('компрессор от 220 В до 380 кВт')

def test_inclusive_and_exclusive_power():
    engine = SearchEngine([row(str(w), 'unit', 'generator', {'rated_power': w}) for w in (4,5,6)])
    for search, matches in [('выше 5', ['6']), ('ниже 5', ['4']), ('от 5', ['5','6']), ('до 5', ['4','5'])]:
        assert ids(engine.search(f'генератор {search} кВт')) == matches

def test_batteries_and_overlapping_categories():
    config = SearchConfig.from_dict({'categories':{'driver':['винтоверт']}, 'defaults':{'driver':{'count':'battery_count'}}})
    engine = SearchEngine([
        row('solo', 'Driver', 'driver', {'battery_count':1}, categories=['drill']),
        row('bare', 'Bare tool', 'driver', {'battery_count':0}),
        row('old', 'Unknown kit', 'drill'),
    ],config=config)
    assert ids(engine.search('винтоверт с одним аккумулятором')) == ['solo']
    assert ids(engine.search('дрель 1 аккумулятором')) == ['solo']
    assert ids(engine.search('винтоверт без аккумуляторов')) == ['bare']

def test_technical_range_and_welding_mode_isolation():
    engine = SearchEngine([
        row('fit','Welding converter','welder',{'tig_dc_min':10,'tig_dc_max':250},features=['tig_dc']),
        row('low','Welding converter','welder',{'tig_dc_min':10,'tig_dc_max':190,'current':300},features=['tig_dc']),
        row('ac','Welding converter','welder',{'current':250},features=['tig_ac']),
        row('partial','Welding converter','welder',{'tig_dc_max':250},features=['tig_dc']),
    ])
    assert ids(engine.search('TIG DC на 200 ампер')) == ['fit']
    assert ids(engine.search('TIG DC 150–240 А')) == ['fit']
    assert ids(engine.search('сварочник TIG DC не менее 200 А')) == ['fit']

def test_purpose_uses_technical_evidence_not_category_or_title():
    config = SearchConfig.from_dict({
        'purposes':{'spray':['для краскопульта']},
        'attributes':{'airflow':{'unit':'lmin','aliases':['расход на выходе']},
                      'pressure':{'unit':'bar','aliases':['давление']}},
        'purpose_requirements':{'spray':[['airflow','ge',300],['pressure','ge',6]]},
    })
    engine = SearchEngine([
        row('right','Compressor','compressor',{'airflow':320,'pressure':7}),
        row('wrong','Compressor for spray gun','compressor',{'airflow':450,'pressure':4},purposes=['spray']),
        row('missing','Compressor for spray gun','compressor',{'pressure':8}),
    ],config=config)
    result = engine.search('компрессор для краскопульта')
    assert ids(result) == ['right']
    assert 'airflow: 320' in result['hits'][0]['reasons'][-2]

def test_stable_pagination_via_api_preserves_existing_fields():
    client = TestClient(create_app([row(f'i-{i:03}','portable','generator',stock_status='in_stock') for i in range(125)]))
    first = client.get('/search', params={'q':'generator','limit':100}).json()
    last = client.get('/search', params={'q':'generator','limit':100,'offset':100,'stock_status':'in_stock'}).json()
    assert first['total'] == last['total'] == 125
    assert len(set(ids(first) + ids(last))) == 125
    assert first['next_offset'] == 100 and last['next_offset'] is None
    assert {'query','total','hits','method'} <= first.keys()
    assert client.get('/search', params={'q':'generator','offset':-1}).status_code == 422

def test_store_defined_operating_range_and_missing_bound():
    config = SearchConfig.from_dict({
        'categories': {'piping': ['труба']},
        'attributes': {'pressure':{'unit':'bar','aliases':['рабочее давление']},
                       'pressure_min':{'unit':'bar','aliases':['минимум давления']},
                       'pressure_max':{'unit':'bar','aliases':['максимум давления']}},
        'units': {'бар':['bar',1]},
        'defaults': {'piping': {'bar':'pressure'}},
        'attribute_ranges': {'pressure':['pressure_min','pressure_max']},
    })
    engine = SearchEngine([
        row('a', 'Synthetic pipe', 'piping', {'pressure_min':1,'pressure_max':12}),
        row('b', 'Synthetic pipe', 'piping', {'pressure_min':8,'pressure_max':14}),
        row('c', 'Synthetic pipe', 'piping', {'pressure_max':12}),
    ], config=config)
    assert ids(engine.search('труба 6 бар')) == ['a']
    assert ids(engine.search('труба 9–12 бар')) == ['a', 'b']
    assert ids(engine.search('труба 6–13 бар')) == []
