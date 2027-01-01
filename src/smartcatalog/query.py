"""Conservative bilingual query parser with inspectable constraints."""
import re
import math
from dataclasses import dataclass, field
from difflib import get_close_matches
from .schema import ATTRIBUTES, UNITS

CATEGORIES = {'generator': ('генератор', 'генераторы', 'генератора', 'generator', 'generators'),
 'stabilizer': ('стабилизатор', 'стабилизатора', 'stabilizer', 'stabilizers'),
 'compressor': ('компрессор', 'компрессора', 'compressor'),
 'drill': ('шуруповерт', 'шуруповерта', 'дрель', 'drill'),
 'welder': ('сварочный', 'сварка', 'welder', 'welding')}
STOP = set('для дома на с и от до в рублей руб the for home with and a to under over from between two двумя аккумуляторами аппарат cordless'.split())

def normalize(text):
    return text.casefold().replace('ё', 'е')

@dataclass(frozen=True)
class Constraint:
    attribute: str
    op: str
    value: float

@dataclass
class Query:
    category: str | None = None
    constraints: list[Constraint] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    fuels: list[str] = field(default_factory=list)
    terms: list[str] = field(default_factory=list)
    low_voltage: bool = False
    currency: str | None = None
    warnings: list[str] = field(default_factory=list)

def parse(text: str, attributes=None):
    if not isinstance(text, str) or not text.strip() or len(text) > 500:
        raise ValueError('Query must contain 1–500 characters')
    registry = ATTRIBUTES if attributes is None else attributes
    q, s = Query(), normalize(text)
    if re.search(r'(?<![\w\d])[-−]\d', s):
        raise ValueError('Negative quantities are unsupported')
    tokens = re.findall(r'[\w-]+', s)
    aliases = {a: c for c, values in CATEGORIES.items() for a in values}
    for token in tokens:
        match = token if token in aliases else next(iter(get_close_matches(token, aliases, n=1, cutoff=.88)), '')
        if match:
            q.category = aliases[match]
    q.low_voltage = bool(re.search(r'низк\w* напряж|low voltage', s))
    for feature, pattern in {'inverter': r'инвертор\w*|inverter', 'silent': r'тихи\w*|бесшум\w*|silent|quiet', 'cordless': r'аккумуляторн\w*|cordless', 'tig_dc': r'tig\s*dc'}.items():
        if re.search(pattern, s): q.features.append(feature)
    for fuel, pattern in {'petrol': r'бензин\w*|petrol|gasoline', 'gas': r'газ\w*|\bgas\b'}.items():
        if re.search(pattern, s): q.fuels.append(fuel)
    if re.search(r'двумя аккумулятор|two batteries|2\s*(?:аккумулятор|batter)', s):
        q.constraints.append(Constraint('battery_count', 'eq', 2))
    price = re.search(r'(до|under|<=|от|over)\s*(\d[\d ]*(?:[.,]\d+)?)\s*(руб\w*|₽|rub|usd|\$)', s)
    if price:
        q.currency = 'RUB' if re.match(r'руб|₽|rub', price[3]) else 'USD'
        q.constraints.append(Constraint('price', 'ge' if price[1] in ('от', 'over') else 'le', float(price[2].replace(' ', '').replace(',', '.'))))
        s = s[:price.start()] + ' ' + s[price.end():]
    unit_pattern = '|'.join(sorted(UNITS, key=len, reverse=True))
    pattern = rf'(?:(от|до|under|over|at least|не менее|не более|>=|<=)\s*)?(\d+(?:[.,]\d+)?)\s*(?:(?:-|–|to|до)\s*(\d+(?:[.,]\d+)?)\s*)?({unit_pattern})(?!\w)'
    for m in re.finditer(pattern, s):
        prefix, n, upper, unit = m.groups()
        dim, factor = UNITS[unit]
        context = s[max(0, m.start()-40):m.start()]
        candidates = [(context.rfind(alias) + len(alias), len(alias), key) for key, spec in registry.items() if spec.unit == dim for alias in spec.aliases if alias in context]
        attr = max(candidates)[2] if candidates else None
        if attr is None:
            attr = {'kw': 'rated_power' if q.category == 'generator' else 'consumed_power', 'kva': 'apparent_power', 'v': 'input_min' if q.category == 'stabilizer' else 'output_voltage', 'l': 'tank_volume', 'a': 'tig_dc_current' if 'tig_dc' in q.features else 'current', 'db': 'noise'}[dim]
        value = float(n.replace(',', '.')) * factor
        op = 'le' if prefix in ('до', 'under', 'не более', '<=') else 'ge' if prefix else 'eq'
        # “stabilizer from 45 V” means a lower working bound <=45, not >=45.
        if attr == 'input_min' and prefix == 'от': op = 'le'
        if upper:
            high = float(upper.replace(',', '.')) * factor
            if high < value: raise ValueError('Reversed numeric range')
            q.constraints.extend((Constraint(attr, 'ge', value), Constraint(attr, 'le', high)))
        else: q.constraints.append(Constraint(attr, op, value))
    remaining = re.sub(pattern, ' ', s)
    remaining = re.sub(r'2\s*(?:аккумулятор\w*|batter\w*)', ' ', remaining)
    for spec in registry.values():
        for alias in spec.aliases:
            remaining = remaining.replace(alias, ' ')
    ignored = set(aliases) | STOP | set('инверторный бензине газе низкого напряжения литров аккумуляторами silent inverter batteries tig dc бензин газ тихий'.split())
    q.terms = [t for t in re.findall(r'[\w-]+', remaining) if t not in ignored and not any(re.fullmatch(p, t) for p in (r'инвертор\w*', r'газ\w*', r'бензин\w*', r'аккумуляторн\w*')) and not get_close_matches(t, aliases, n=1, cutoff=.88)]
    if any(not math.isfinite(c.value) for c in q.constraints):
        raise ValueError('Numeric value is too large')
    if q.low_voltage: q.warnings.append('Low voltage is ranked by input_min; no universal threshold is assumed.')
    return q
