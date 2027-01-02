"""Catalog-backed keyboard correction, with literal tokens taking precedence."""
import re

_EN_KEYS = "qwertyuiop[]asdfghjkl;'zxcvbnm,.`"
_RU_KEYS = "йцукенгшщзхъфывапролджэячсмитьбюё"
_TO_RU = str.maketrans(_EN_KEYS, _RU_KEYS)
_TO_EN = str.maketrans(_RU_KEYS, _EN_KEYS)
_WORD = re.compile(r"[A-Za-zА-Яа-яЁё]{4,}")

def repair_layout(text, known, uncorrectable=()):
    """Return a repaired query and changed words; never repair SKU fragments."""
    corrected = []
    def replace(match):
        if (match.start() and (text[match.start()-1].isalnum() or text[match.start()-1] in '-_')
                or match.end() < len(text) and (text[match.end()].isalnum() or text[match.end()] in '-_')):
            return match[0]
        token = match[0]
        if token in known or token in uncorrectable:
            return token
        if not (token.isascii() or all('а' <= char <= 'я' or char == 'ё' for char in token)):
            return token
        candidate = token.translate(_TO_RU if token.isascii() else _TO_EN)
        if candidate in known:
            corrected.append(f'{token} → {candidate}')
            return candidate
        return token
    return _WORD.sub(replace, text), corrected
