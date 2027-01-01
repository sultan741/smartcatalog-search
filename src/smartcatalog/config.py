"""Declarative, local search vocabulary and quantity configuration."""
from collections.abc import Mapping
from dataclasses import dataclass, field
import re
from types import MappingProxyType

from .schema import ATTRIBUTES, UNITS, Attribute

CATEGORIES = {
    'generator': ('генератор', 'генераторы', 'генератора', 'generators'),
    'stabilizer': ('стабилизатор', 'стабилизатора', 'стабилизаторы', 'stabilizers'),
    'compressor': ('компрессор', 'компрессора', 'компрессоры'),
    'drill': ('шуруповерт', 'шуруповерта', 'шуруповерты', 'дрель', 'дрели', 'drills'),
    'welder': ('сварочный аппарат', 'сварка', 'сварочный', 'welding', 'welders'),
}
FEATURES = {
    'inverter': ('инверторный', 'инверторные', 'инверторного', 'инвертора'),
    'silent': ('тихий', 'тихие', 'бесшумный', 'quiet'),
    'cordless': ('аккумуляторный', 'аккумуляторная', 'аккумуляторные'),
    'tig_dc': ('tig dc',),
}
FUELS = {
    'petrol': ('бензин', 'бензине', 'бензина', 'бензиновый', 'gasoline'),
    'gas': ('газ', 'газе', 'газа', 'газовый', 'lpg'),
    'diesel': ('дизель', 'дизеле', 'дизельный'),
}
DEFAULT_FIELDS = {
    '*': {'kw': 'consumed_power', 'kva': 'apparent_power', 'v': 'output_voltage',
          'l': 'tank_volume', 'a': 'current', 'db': 'noise', 'count': 'battery_count'},
    'generator': {'kw': 'rated_power'},
    'stabilizer': {'v': 'input_min'},
}

def normalize(text):
    return ' '.join(text.casefold().replace('ё', 'е').split())

def aliases(mapping, *, ids=True):
    result = {}
    if not isinstance(mapping, Mapping) or len(mapping) > 500:
        raise ValueError('Expected an alias mapping')
    for key, names in mapping.items():
        if not isinstance(key, str) or not re.fullmatch(r'[a-z0-9_][a-z0-9_-]{0,79}', key):
            raise ValueError('Invalid vocabulary ID')
        if not isinstance(names, (list, tuple)) or len(names) > 100:
            raise ValueError('Expected a bounded list of aliases')
        for name in (*names, key) if ids else names:
            if not isinstance(name, str) or not 1 <= len(normalize(name)) <= 100:
                raise ValueError('Invalid alias')
            name = normalize(name)
            if name in result and result[name] != key:
                raise ValueError(f'Ambiguous alias: {name}')
            result[name] = key
    return result

@dataclass(frozen=True)
class SearchConfig:
    categories: Mapping = field(default_factory=lambda: CATEGORIES)
    features: Mapping = field(default_factory=lambda: FEATURES)
    fuels: Mapping = field(default_factory=lambda: FUELS)
    synonyms: Mapping = field(default_factory=dict)
    attributes: Mapping = field(default_factory=lambda: ATTRIBUTES)
    units: Mapping = field(default_factory=lambda: UNITS)
    defaults: Mapping = field(default_factory=lambda: DEFAULT_FIELDS)
    low_voltage_category: str | None = 'stabilizer'
    low_voltage_attribute: str | None = 'input_min'
    vocabulary: Mapping = field(init=False, repr=False)
    attribute_aliases: Mapping = field(init=False, repr=False)

    def __post_init__(self):
        vocabulary = {}
        for group in ('categories', 'features', 'fuels', 'synonyms'):
            mapping = getattr(self, group)
            for name, key in aliases(mapping).items():
                if name in vocabulary:
                    raise ValueError(f'Ambiguous vocabulary alias: {name}')
                vocabulary[name] = (group, key)
            object.__setattr__(self, group, MappingProxyType({k: tuple(v) for k,v in mapping.items()}))
        object.__setattr__(self, 'vocabulary', MappingProxyType(vocabulary))
        attrs = dict(self.attributes)
        for key, spec in attrs.items():
            if key == 'price' or not isinstance(spec, Attribute) or not isinstance(spec.unit, str):
                raise ValueError(f'Invalid attribute: {key}')
        object.__setattr__(self, 'attributes', MappingProxyType(attrs))
        object.__setattr__(self, 'attribute_aliases', MappingProxyType(
            aliases({key: spec.aliases for key, spec in attrs.items()})))
        units = {}
        if len(self.units) > 250:
            raise ValueError('Too many units')
        for label, (dimension, factor) in self.units.items():
            if (not isinstance(label, str) or not 1 <= len(label) <= 32 or not isinstance(dimension, str)
                    or isinstance(factor, bool) or not isinstance(factor, (int, float))
                    or not 0 < factor <= 1e100):
                raise ValueError('Invalid unit')
            label = normalize(label)
            if not label or label in units:
                raise ValueError('Invalid or duplicate unit alias')
            units[label] = (dimension, factor)
        object.__setattr__(self, 'units', MappingProxyType(units))
        defaults = {}
        for category, fields in self.defaults.items():
            if category != '*' and category not in self.categories:
                raise ValueError(f'Unknown default category: {category}')
            for dimension, key in fields.items():
                if key not in attrs or attrs[key].unit != dimension:
                    raise ValueError(f'Invalid default: {category}/{dimension}')
            defaults[category] = MappingProxyType(dict(fields))
        object.__setattr__(self, 'defaults', MappingProxyType(defaults))
        if self.low_voltage_category is not None and (
            self.low_voltage_category not in self.categories
            or self.low_voltage_attribute not in attrs
            or attrs[self.low_voltage_attribute].unit != 'v'
        ):
            raise ValueError('Invalid low voltage configuration')

    @classmethod
    def from_dict(cls, data):
        """Overlay JSON configuration on included defaults."""
        allowed = {'categories', 'features', 'fuels', 'synonyms', 'attributes', 'units', 'defaults'}
        if not isinstance(data, dict) or set(data) - allowed:
            raise ValueError('Unknown configuration keys')
        if any(not isinstance(value, dict) for value in data.values()):
            raise ValueError('Configuration sections must be objects')
        kwargs = dict(data)
        for section in ('categories', 'features', 'fuels', 'synonyms'):
            if any(not isinstance(value, list) for value in kwargs.get(section, {}).values()):
                raise ValueError(f'{section} values must be arrays of aliases')
        for value in kwargs.get('units', {}).values():
            if not isinstance(value, list) or len(value) != 2:
                raise ValueError('Units require [dimension, factor]')
        if any(not isinstance(value, dict) for value in kwargs.get('defaults', {}).values()):
            raise ValueError('Category defaults must be objects')
        for value in kwargs.get('attributes', {}).values():
            if (not isinstance(value, dict) or set(value) != {'unit', 'aliases'}
                    or not isinstance(value['aliases'], list)):
                raise ValueError('Attributes require a unit and aliases array')
        for section, base in [('categories', CATEGORIES), ('features', FEATURES),
                              ('fuels', FUELS), ('units', UNITS)]:
            if section in kwargs:
                kwargs[section] = {**base, **{k: (*base[k], *v) if section != 'units'
                    and k in base and isinstance(v, (list, tuple)) else v
                    for k, v in kwargs[section].items()}}
        if 'defaults' in kwargs:
            kwargs['defaults'] = {**DEFAULT_FIELDS, **{
                key: {**DEFAULT_FIELDS.get(key, {}), **value}
                for key, value in kwargs['defaults'].items()}}
        if 'attributes' in kwargs:
            kwargs['attributes'] = {**ATTRIBUTES, **{
                key: Attribute(value['unit'], tuple(value['aliases']))
                for key, value in kwargs['attributes'].items()}}
        return cls(**kwargs)

DEFAULT_CONFIG = SearchConfig()
