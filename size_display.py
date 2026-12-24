"""Presentation only: file sizes remain integer bytes in the scanner and exports."""
from decimal import Decimal, ROUND_HALF_UP

SIZE_UNITS = ('bytes', 'kb', 'mb', 'gb')
DIVISORS = dict(zip(SIZE_UNITS, (1, 1000, 1000**2, 1000**3)))

def display_size(byte_count, unit='bytes', language='ru'):
    """Return localized decimal SI size; the column header supplies the unit."""
    if unit not in DIVISORS or unit == 'bytes':
        return byte_count
    value = Decimal(byte_count) / DIVISORS[unit]
    rounded = value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    # A nonempty tiny file must not appear to be empty after rounding.
    result = '<0.01' if byte_count > 0 and rounded == 0 else f'{rounded:.2f}'
    return result if language in ('en','zh','hi','ja') else result.replace('.', ',')
