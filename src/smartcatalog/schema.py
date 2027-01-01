"""Extensible attribute registry. Values are stored in canonical units."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Attribute:
    unit: str
    aliases: tuple[str, ...]

ATTRIBUTES = {
    "rated_power": Attribute("kw", ("номинальная мощность", "номинальной мощностью", "номинальной мощности", "rated power")),
    "max_power": Attribute("kw", ("максимальная мощность", "maximum power")),
    "engine_power": Attribute("kw", ("мощность двигателя", "engine power")),
    "consumed_power": Attribute("kw", ("потребляемая мощность", "consumed power")),
    "apparent_power": Attribute("kva", ("полная мощность", "apparent power")),
    "input_min": Attribute("v", ("входное напряжение", "input voltage", "минимальное входное напряжение", "minimum input voltage")),
    "input_max": Attribute("v", ("максимальное входное напряжение", "maximum input voltage")),
    "output_voltage": Attribute("v", ("выходное напряжение", "output voltage")),
    "tank_volume": Attribute("l", ("объем ресивера", "tank volume")),
    "battery_count": Attribute("count", ("аккумуляторов", "batteries")),
    "tig_dc_current": Attribute("a", ("ток tig dc", "tig dc current")),
    "tig_dc_min": Attribute("a", ("минимальный ток tig dc", "minimum tig dc current")),
    "tig_dc_max": Attribute("a", ("максимальный ток tig dc", "maximum tig dc current")),
    "current": Attribute("a", ("ток", "current")),
    "noise": Attribute("db", ("шум", "noise")),
}
UNITS = {"kw": ("kw", 1), "квт": ("kw", 1), "w": ("kw", .001), "вт": ("kw", .001),
         "kva": ("kva", 1), "ква": ("kva", 1), "va": ("kva", .001), "ва": ("kva", .001),
         "v": ("v", 1), "в": ("v", 1), "a": ("a", 1), "а": ("a", 1),
         "ампер": ("a", 1), "amps": ("a", 1), "l": ("l", 1), "л": ("l", 1),
         "литров": ("l", 1), "liters": ("l", 1), "db": ("db", 1)}
UNITS.update({
    'count': ('count', 1),
    'amp': ('a', 1), 'ампера': ('a', 1), 'амперов': ('a', 1),
    'литр': ('l', 1), 'литра': ('l', 1), 'litres': ('l', 1), 'liter': ('l', 1),
    'batteries': ('count', 1), 'battery': ('count', 1),
    'аккумулятора': ('count', 1), 'аккумуляторов': ('count', 1),
    'аккумуляторами': ('count', 1), 'аккумулятором': ('count', 1),
})
