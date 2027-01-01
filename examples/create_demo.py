"""Generate synthetic fixtures, never production inventory."""
import json
from pathlib import Path

def product(id, name, category, attrs, **extra):
    return dict(id=id, name=name, category=category, brand='ExampleWorks', model=id.upper(), attributes=attrs, **extra)

products = [
 product('g8', 'Home inverter generator / Генератор для дома', 'generator', {'rated_power':8, 'max_power':9, 'engine_power':12}, features=['inverter','silent'], fuels=['petrol','gas'], price=95000, currency='RUB'),
 product('g7', 'Generator / Генератор 7', 'generator', {'rated_power':7, 'max_power':8}, fuels=['petrol'], price=80000, currency='RUB'),
 product('g10', 'Generator / Генератор 10', 'generator', {'rated_power':10, 'max_power':11}, features=['inverter'], price=120000, currency='RUB'),
 product('s35', 'Stabilizer / Стабилизатор 35', 'stabilizer', {'input_min':35,'input_max':260,'output_voltage':220,'apparent_power':10}),
 product('s45', 'Stabilizer / Стабилизатор 45', 'stabilizer', {'input_min':45,'input_max':240,'output_voltage':220,'apparent_power':15}),
 product('s90', 'Stabilizer / Стабилизатор 90', 'stabilizer', {'input_min':90,'input_max':280,'output_voltage':220}),
 product('su', 'Stabilizer unknown range', 'stabilizer', {'output_voltage':45}),
 product('c50', 'Compressor / Компрессор', 'compressor', {'tank_volume':50,'consumed_power':2.2}),
 product('d2', 'Cordless drill / Шуруповерт', 'drill', {'battery_count':2}, features=['cordless']),
 product('d1', 'Cordless drill / Шуруповерт single', 'drill', {'battery_count':1}, features=['cordless']),
 product('w200', 'TIG DC Welder / Сварочный аппарат', 'welder', {'tig_dc_current':200,'current':220}, features=['tig_dc']),
 product('w180', 'TIG DC Welder', 'welder', {'tig_dc_current':180,'current':200}, features=['tig_dc']),
 product('lamp', 'Desk lamp', 'lighting', {'consumed_power':.01}),
]
if __name__ == '__main__':
    Path(__file__).with_name('catalog.json').write_text(json.dumps(products, ensure_ascii=False, indent=2)+'\n')
