"""Objet valeur représentant un montant monétaire en dirhams."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from soukconnect.outils import arrondir, formater_prix


@dataclass(frozen=True, slots=True)
class Montant:
    """Montant monétaire immuable, exprimé en dirhams."""

    valeur: Decimal

    def __post_init__(self) -> None:
        if isinstance(self.valeur, bool) or not isinstance(self.valeur, (Decimal, str, int)):
            raise TypeError("Utiliser Decimal, str ou int pour un montant")

        valeur = Decimal(self.valeur)

        if not valeur.is_finite():
            raise ValueError("Le montant doit être fini")

        object.__setattr__(self, "valeur", arrondir(valeur))

    def __add__(self, autre: Montant) -> Montant:
        if not isinstance(autre, Montant):
            return NotImplemented
        return Montant(self.valeur + autre.valeur)

    def __mul__(self, quantite: int) -> Montant:
        if type(quantite) is not int:
            return NotImplemented
        if quantite < 0:
            raise ValueError("La quantité ne peut pas être négative")
        return Montant(self.valeur * quantite)

    __rmul__ = __mul__

    def __str__(self) -> str:
        return formater_prix(self.valeur)
