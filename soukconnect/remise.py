"""Politiques de remise interchangeables et règle de sélection par défaut."""

from decimal import Decimal
from typing import Protocol

from soukconnect.client import Client
from soukconnect.outils import arrondir


class PolitiqueRemise(Protocol):
    def appliquer(self, montant: Decimal) -> Decimal:
        """Renvoie le sous-total après remise."""
        ...


class SansRemise:
    def appliquer(self, montant: Decimal) -> Decimal:
        return montant


class RemiseRamadan:
    TAUX = Decimal("0.15")

    def appliquer(self, montant: Decimal) -> Decimal:
        return arrondir(montant * (1 - self.TAUX))


class RemisePro:
    TAUX = Decimal("0.10")

    def appliquer(self, montant: Decimal) -> Decimal:
        return arrondir(montant * (1 - self.TAUX))


def remise_par_defaut(client: Client) -> PolitiqueRemise:
    """Sélectionne la remise professionnelle pour les clients éligibles."""
    return RemisePro() if client.est_pro() else SansRemise()
