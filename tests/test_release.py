import pytest

from smartcatalog import SearchEngine, UnsupportedQuery, load_catalog

def product(id, category, attrs, **extra):
    return {'id': id, 'name': id, 'category': category, 'attributes': attrs, **extra}

def ids(engine, search):
    return {hit['product']['id'] for hit in engine.search(search)['hits']}

def test_shared_power_with_fuel_alternatives():
    engine = SearchEngine([
        product('p8', 'generator', {'rated_power': 8}, fuels=['petrol']),
        product('d8', 'generator', {'rated_power': 8}, fuels=['diesel']),
        product('d10', 'generator', {'rated_power': 10}, fuels=['diesel']),
        product('g8', 'generator', {'rated_power': 8}, fuels=['gas']),
    ])
    for search in ('Генератор 8 кВт на бензине или дизеле',
                   'generator petrol or diesel 8 kW'):
        assert ids(engine, search) == {'p8', 'd8'}
    assert ids(engine, 'generator 8 kW petrol or generator 10 kW diesel') == {'p8', 'd10'}

def test_input_voltage_covers_point_and_entire_interval():
    engine = SearchEngine([
        product('wide', 'stabilizer', {'input_min': 100, 'input_max': 260}),
        product('narrow', 'stabilizer', {'input_min': 100, 'input_max': 210}),
        product('high-min', 'stabilizer', {'input_min': 170, 'input_max': 270}),
        product('missing', 'stabilizer', {'input_min': 100, 'output_voltage': 260}),
    ])
    assert ids(engine, 'Стабилизатор 150–250 В') == {'wide'}
    assert ids(engine, 'stabilizer input voltage from 100 V to 260 V') == {'wide'}
    assert ids(engine, 'stabilizer input voltage 220 V') == {'wide', 'high-min'}
    assert ids(engine, 'stabilizer from 100 V') == {'wide', 'narrow'}
    assert ids(engine, 'stabilizer minimum input voltage <= 100 V') == {'wide', 'narrow', 'missing'}
    assert ids(engine, 'stabilizer output voltage 260 V') == {'missing'}

def test_reversed_input_bounds():
    with pytest.raises(ValueError):
        load_catalog(b'[{"id":"s","name":"s","category":"stabilizer","attributes":{"input_min":250,"input_max":100}}]')

def test_comparison_boundaries():
    engine = SearchEngine([product('g8', 'generator', {'rated_power': 8}),
                           product('g9', 'generator', {'rated_power': 9})])
    assert ids(engine, 'generator >8 kW') == {'g9'}
    assert ids(engine, 'generator >= 8 kW') == {'g8', 'g9'}
    assert ids(engine, 'generator < 9000 W') == {'g8'}
    assert ids(engine, 'generator 7 kW – 8,000 kW') == {'g8'}

@pytest.mark.parametrize('search', [
    'generator <= 7–8 kW',
    'generator >= 9 kW and <= 8 kW',
    'generator > 8 kW and <= 8 kW',
    'generator petrol and without petrol',
    'generator and without generator',
    'generator rated power 7 kW and rated power 8 kW',
    'generator from 8 to 7 kW',
    'generator 7 kW kW',
    'generator >= >8 kW',
    'generator without (petrol or diesel)',
])
def test_unsupported_or_contradictory(search):
    with pytest.raises(UnsupportedQuery):
        SearchEngine([]).search(search)

def test_ambiguous_negated_shorthand():
    with pytest.raises(UnsupportedQuery):
        SearchEngine([]).search('generator without petrol or diesel')
