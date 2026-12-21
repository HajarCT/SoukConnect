"""États et transitions du cycle de vie d'une commande."""

from __future__ import annotations

from enum import Enum
from typing import Never

from soukconnect.exceptions import TransitionInterdite


class StatutCommande(Enum):
    EN_ATTENTE = "en attente de paiement"
    PAYEE = "payée"
    EXPEDIEE = "expédiée"
    LIVREE = "livrée"
    ANNULEE = "annulée"


class EtatCommande:
    """Les états définissent les opérations autorisées à chaque étape."""

    statut: StatutCommande

    def payer(self, numero: str) -> EtatCommande:
        self._interdire(numero, StatutCommande.PAYEE)

    def expedier(self, numero: str) -> EtatCommande:
        self._interdire(numero, StatutCommande.EXPEDIEE)

    def livrer(self, numero: str) -> EtatCommande:
        self._interdire(numero, StatutCommande.LIVREE)

    def annuler(self, numero: str) -> EtatCommande:
        self._interdire(numero, StatutCommande.ANNULEE)

    def _interdire(self, numero: str, suivant: StatutCommande) -> Never:
        raise TransitionInterdite(
            f"{numero} : impossible de passer de « {self.statut.value} » à « {suivant.value} »"
        )


class EtatEnAttente(EtatCommande):
    statut = StatutCommande.EN_ATTENTE

    def payer(self, numero: str) -> EtatCommande:
        return EtatPayee()

    def annuler(self, numero: str) -> EtatCommande:
        return EtatAnnulee()


class EtatPayee(EtatCommande):
    statut = StatutCommande.PAYEE

    def expedier(self, numero: str) -> EtatCommande:
        return EtatExpediee()

    def annuler(self, numero: str) -> EtatCommande:
        return EtatAnnulee()


class EtatExpediee(EtatCommande):
    statut = StatutCommande.EXPEDIEE

    def livrer(self, numero: str) -> EtatCommande:
        return EtatLivree()


class EtatLivree(EtatCommande):
    statut = StatutCommande.LIVREE


class EtatAnnulee(EtatCommande):
    statut = StatutCommande.ANNULEE
