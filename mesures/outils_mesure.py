"""Outils de mesure réutilisables et génération de références valides."""

import statistics
import timeit
from collections.abc import Callable
from functools import partial

REPETITIONS = 5


def sku_numero(i: int) -> str:
    """Transforme un entier de la plage SKU en référence unique."""
    if not 0 <= i < 26**3 * 10_000:
        raise ValueError("Numéro hors de la plage des SKU")
    bloc, numero = divmod(i, 10_000)
    lettres = "".join(chr(ord("A") + (bloc // 26**k) % 26) for k in (2, 1, 0))
    return f"{lettres}-{numero:04d}"


def mediane_ms(fonction: Callable, *arguments, nombre: int = 1) -> float:
    """Mesure la médiane de cinq séries et renvoie les millisecondes par appel."""
    appel = partial(fonction, *arguments)
    durees = timeit.repeat(appel, number=nombre, repeat=REPETITIONS)
    return statistics.median(durees) * 1000 / nombre
