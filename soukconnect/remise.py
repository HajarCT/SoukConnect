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


def choisir_remise(client: Client, remise: PolitiqueRemise | None = None) -> PolitiqueRemise:
    """Donne la priorité à la politique fournie, puis à la remise professionnelle."""
    if remise is not None:
        return remise
    return RemisePro() if client.est_pro() else SansRemise()
