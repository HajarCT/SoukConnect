"""Mesures reproductibles du TP4. Lancer python -m mesures.mesure_tp4."""

import platform
from collections import deque
from decimal import Decimal
from operator import contains

from mesures.outils_mesure import REPETITIONS, mediane_ms, sku_numero
from soukconnect.catalogue import Catalogue
from soukconnect.produit import ProduitEnStock

TAILLES = [1_000, 10_000, 100_000]
ITERATIONS_INDEX = 100_000
TAILLE_APPARTENANCE = 100_000


def construire_catalogue(n: int) -> Catalogue:
    catalogue = Catalogue()
    prix = Decimal("10")
    for i in range(n):
        catalogue.ajouter(ProduitEnStock(sku_numero(i), f"Article {i}", prix, 1))
    return catalogue


def vider_liste(n: int) -> None:
    liste = list(range(n))
    while liste:
        liste.pop(0)


def vider_deque(n: int) -> None:
    file = deque(range(n))
    while file:
        file.popleft()


def main() -> None:
    print(f"{platform.python_implementation()} {platform.python_version()} · {platform.platform()}")
    print(f"{REPETITIONS} séries par mesure, médiane en millisecondes par appel.")
    print()
    print(
        "| n | Appels linéaires/série | Linéaire (ms) | Index (ms) | pop(0) (ms) | popleft (ms) |"
    )
    print("|---:|---:|---:|---:|---:|---:|")
    for n in TAILLES:
        catalogue = construire_catalogue(n)
        dernier = sku_numero(n - 1)
        appels = 1_000_000 // n
        valeurs = (
            mediane_ms(catalogue.rechercher_lineaire, dernier, nombre=appels),
            mediane_ms(catalogue.trouver, dernier, nombre=ITERATIONS_INDEX),
            mediane_ms(vider_liste, n),
            mediane_ms(vider_deque, n),
        )
        print(f"| {n} | {appels} | " + " | ".join(f"{valeur:.8f}" for valeur in valeurs) + " |")

    n = TAILLE_APPARTENANCE
    source = range(n)
    liste, ensemble = list(source), set(source)
    dernier = n - 1
    print()
    print(f"Appartenance pour n = {n}, élément présent en fin de liste.")
    print()
    print("| Structure | Appels par série | Construction (ms) | Appartenance (ms) |")
    print("|---|---:|---:|---:|")
    for construire, structure, appels in ((list, liste, 20), (set, ensemble, ITERATIONS_INDEX)):
        creation = mediane_ms(construire, source)
        recherche = mediane_ms(contains, structure, dernier, nombre=appels)
        print(f"| {construire.__name__} | {appels} | {creation:.8f} | {recherche:.8f} |")


if __name__ == "__main__":
    main()
