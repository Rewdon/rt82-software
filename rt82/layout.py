"""Fizyczny uklad 80 klawiszy (z manuala) i ich miejsce w tabeli wiersz/kolumna (z firmware'u).

Kazdy wpis: (wiersz, kolumna, x, y, szerokosc) w jednostkach jednego klawisza.
"""


def _row(y, x, *keys):
    """keys: (wiersz, kolumna, szerokosc[, odstep przed klawiszem])."""
    result = []
    for row, col, width, *gap in keys:
        x += gap[0] if gap else 0
        result.append((row, col, x, y, width))
        x += width
    return result


KEYS = (
    _row(0, 0, (0, 0, 1), (0, 1, 1, 0.25), (0, 2, 1), (0, 3, 1), (0, 4, 1),
         (0, 5, 1, 0.25), (0, 6, 1), (0, 7, 1), (0, 8, 1),
         (0, 9, 1, 0.25), (0, 10, 1), (0, 11, 1), (0, 12, 1))
    + _row(1.25, 0, *[(1, col, 1) for col in range(13)], (1, 13, 2), (1, 14, 1, 0.25))
    + _row(2.25, 0, (2, 0, 1.5), *[(2, col, 1) for col in range(1, 13)], (2, 13, 1.5), (2, 14, 1, 0.25))
    + _row(3.25, 0, (3, 0, 1.75), *[(3, col, 1) for col in range(1, 12)], (3, 13, 2.25), (3, 14, 1, 0.25))
    + _row(4.25, 0, (4, 0, 2.25), *[(4, col, 1) for col in range(2, 12)], (4, 13, 1.75),
           (4, 14, 1), (3, 15, 1, 0.25))
    + _row(5.25, 0, (5, 0, 1.25), (5, 1, 1.25), (5, 2, 1.25), (5, 5, 6.25), (5, 9, 1), (5, 10, 1),
           (5, 13, 1, 0.5), (5, 14, 1), (5, 15, 1))
)

FN_BACKSPACE = ((2, 1, 13), (3, 1, 13))  # (warstwa, wiersz, kolumna) na obu warstwach Fn
