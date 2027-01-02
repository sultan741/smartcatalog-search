"""Declarative, local search vocabulary and quantity configuration."""
from collections.abc import Mapping
from dataclasses import dataclass, field
import re
from types import MappingProxyType

from .schema import ATTRIBUTES, UNITS, Attribute

CATEGORIES = {
    'generator': ('генератор', 'генераторы', 'генератора', 'генераторов', 'генератором', 'генератору', 'generators'),
    'stabilizer': ('стабилизатор', 'стабилизатора', 'стабилизаторы', 'стабилизаторов', 'стабилизатором', 'stabilizers'),
    'compressor': ('компрессор', 'компрессора', 'компрессоры', 'компрессоров', 'компрессором'),
    'drill': ('шуруповерт', 'шуруповерта', 'шуруповерты', 'шуруповертов', 'шуруповертом', 'дрель', 'дрели', 'дрелей', 'дрелью', 'drills'),
    'welder': ('сварочный аппарат', 'сварочные аппараты', 'сварочного аппарата', 'сварочник', 'сварочники', 'сварка', 'сварочный', 'welding', 'welders'),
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
WELDING_MODES = {
    'mma': ('mma', 'ручная дуговая', 'stick welding'),
    'mig_mag': ('mig', 'mag', 'mig/mag', 'mig mag'),
    'tig_ac': ('tig ac',),
    'tig_unspecified': (),
    'fcaw': ('fcaw', 'flux cored', 'flux-cored'),
    'saw': ('submerged arc',),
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
    purposes: Mapping = field(default_factory=dict)
    brand_aliases: Mapping = field(default_factory=dict)
    purpose_requirements: Mapping = field(default_factory=dict)
    purpose_guidance: Mapping = field(default_factory=dict)
    clarifications: Mapping = field(default_factory=dict)
    approximation: Mapping = field(default_factory=dict)
    welding_modes: Mapping = field(default_factory=lambda: WELDING_MODES)
    attribute_ranges: Mapping = field(default_factory=lambda: {
        'tig_dc_current': ('tig_dc_min', 'tig_dc_max')
    })
    default_currency: str | None = None
    attributes: Mapping = field(default_factory=lambda: ATTRIBUTES)
    units: Mapping = field(default_factory=lambda: UNITS)
    defaults: Mapping = field(default_factory=lambda: DEFAULT_FIELDS)
    low_voltage_category: str | None = 'stabilizer'
    low_voltage_attribute: str | None = 'input_min'
    vocabulary: Mapping = field(init=False, repr=False)
    brand_lookup: Mapping = field(init=False, repr=False)
    attribute_aliases: Mapping = field(init=False, repr=False)

    def __post_init__(self):
        vocabulary = {}
        for group in ('categories', 'features', 'fuels', 'synonyms', 'purposes', 'welding_modes'):
            mapping = getattr(self, group)
            for name, key in aliases(mapping, ids=group != 'welding_modes').items():
                if name in vocabulary:
                    raise ValueError(f'Ambiguous vocabulary alias: {name}')
                vocabulary[name] = (group, key)
            object.__setattr__(self, group, MappingProxyType({k: tuple(v) for k,v in mapping.items()}))
        brands = {}
        for name, entries in self.brand_aliases.items():
            if (not isinstance(name, str) or not name.strip()
                    or not isinstance(entries, (tuple, list)) or len(entries) > 100):
                raise ValueError('Invalid brand configuration')
            for entry in (name, *entries):
                if not isinstance(entry, str) or not 1 <= len(normalize(entry)) <= 100:
                    raise ValueError('Invalid brand alias')
                alias = normalize(entry)
                item = ('brands', normalize(name))
                if alias in vocabulary and vocabulary[alias] != item:
                    raise ValueError(f'Ambiguous vocabulary alias: {alias}')
                if alias in brands and brands[alias] != item[1]:
                    raise ValueError(f'Ambiguous brand alias: {alias}')
                brands[alias] = item[1]
                vocabulary[alias] = item
        object.__setattr__(self, 'brand_aliases', MappingProxyType(
            {name: tuple(entries) for name, entries in self.brand_aliases.items()}))
        object.__setattr__(self, 'brand_lookup', MappingProxyType(brands))
        if self.default_currency is not None and (
            not isinstance(self.default_currency, str) or not re.fullmatch('[A-Z]{3}', self.default_currency)
        ):
            raise ValueError('Invalid default currency')
        object.__setattr__(self, 'vocabulary', MappingProxyType(vocabulary))
        attrs = dict(self.attributes)
        for key, spec in attrs.items():
            if key == 'price' or not isinstance(spec, Attribute) or not isinstance(spec.unit, str):
                raise ValueError(f'Invalid attribute: {key}')
        object.__setattr__(self, 'attributes', MappingProxyType(attrs))
        object.__setattr__(self, 'attribute_aliases', MappingProxyType(
            aliases({key: spec.aliases for key, spec in attrs.items()})))
        ranges = {}
        for key, pair in self.attribute_ranges.items():
            if key not in attrs:
                continue
            if (not isinstance(pair, (list, tuple)) or len(pair) != 2 or pair[0] == pair[1]
                    or any(name not in attrs or attrs[name].unit != attrs[key].unit for name in pair)):
                raise ValueError(f'Invalid range: {key}')
            ranges[key] = tuple(pair)
        object.__setattr__(self, 'attribute_ranges', MappingProxyType(ranges))
        requirements = {}
        for purpose, rules in self.purpose_requirements.items():
            if purpose not in self.purposes or not isinstance(rules, (tuple, list)) or not rules:
                raise ValueError('Invalid purpose rules')
            for rule in rules:
                if (not isinstance(rule, (list, tuple)) or len(rule) != 3 or rule[0] not in attrs
                        or rule[1] not in ('ge', 'gt', 'le', 'lt', 'eq')
                        or type(rule[2]) not in (int, float) or not 0 <= rule[2] <= 1e100):
                    raise ValueError(f'Invalid purpose condition: {purpose}')
            requirements[purpose] = tuple(map(tuple, rules))
        object.__setattr__(self, 'purpose_requirements', MappingProxyType(requirements))
        approximations = {}
        protected = {bound for pair in ranges.values() for bound in pair} | ranges.keys()
        for key, rule in self.approximation.items():
            if (key not in attrs or key in protected or attrs[key].unit in ('a', 'v', 'count')
                    or not isinstance(rule, (list, tuple)) or len(rule) != 2
                    or rule[0] not in ('absolute', 'relative')
                    or type(rule[1]) not in (int, float)
                    or not 0 < rule[1] <= (1 if rule[0] == 'relative' else 1e100)):
                raise ValueError(f'Invalid approximation rule: {key}')
            approximations[key] = tuple(rule)
        object.__setattr__(self, 'approximation', MappingProxyType(approximations))
        hints = {}
        for key, fields in self.purpose_guidance.items():
            if (key not in self.purposes or not isinstance(fields, (tuple, list)) or not 1 <= len(fields) <= 20
                    or any(not isinstance(item, str) or not 1 <= len(item.strip()) <= 200 for item in fields)):
                raise ValueError(f'Invalid purpose guidance: {key}')
            hints[key] = tuple(fields)
        object.__setattr__(self, 'purpose_guidance', MappingProxyType(hints))
        clarifications = {}
        for phrase, values in self.clarifications.items():
            if (not isinstance(phrase, str) or not 1 <= len(normalize(phrase)) <= 500
                    or normalize(phrase) in clarifications or not isinstance(values, Mapping)
                    or set(values) != {'message', 'suggested_category'}
                    or not isinstance(values['message'], str) or not 1 <= len(values['message'].strip()) <= 500
                    or not isinstance(values['suggested_category'], str)
                    or values['suggested_category'] not in self.categories):
                raise ValueError('Invalid query clarification')
            clarifications[normalize(phrase)] = MappingProxyType(dict(values))
        object.__setattr__(self, 'clarifications', MappingProxyType(clarifications))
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
        allowed = {'categories', 'features', 'fuels', 'synonyms', 'attributes', 'units', 'defaults',
                   'brand_aliases', 'purposes', 'attribute_ranges', 'purpose_requirements', 'default_currency',
                   'welding_modes', 'approximation', 'purpose_guidance', 'clarifications'}
        if not isinstance(data, dict) or set(data) - allowed:
            raise ValueError('Unknown configuration keys')
        if any(not isinstance(value, dict) for key, value in data.items() if key != 'default_currency'):
            raise ValueError('Configuration sections must be objects')
        kwargs = dict(data)
        for section in ('categories', 'features', 'fuels', 'synonyms', 'purposes', 'welding_modes'):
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
                              ('fuels', FUELS), ('units', UNITS), ('welding_modes', WELDING_MODES)]:
            if section in kwargs:
                kwargs[section] = {**base, **{k: (*base[k], *v) if section != 'units'
                    and k in base and isinstance(v, (list, tuple)) else v
                    for k, v in kwargs[section].items()}}
        if 'attribute_ranges' in kwargs:
            kwargs['attribute_ranges'] = {'tig_dc_current': ('tig_dc_min', 'tig_dc_max'),
                                         **kwargs['attribute_ranges']}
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
