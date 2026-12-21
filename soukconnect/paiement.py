"""Moyens de paiement du TP3 et passerelle de démonstration."""

import itertools
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from soukconnect.exceptions import PaiementRefuse


@dataclass(frozen=True, slots=True)
class RecuPaiement:
    """Trace du paiement. Un encaissement différé a un reçu avec encaisse=False."""

    moyen: str
    montant: Decimal
    reference: str
    encaisse: bool


class MoyenPaiement(ABC):
    """Contrat nominal des moyens de paiement."""

    libelle = "Moyen de paiement"

    @abstractmethod
    def payer(self, montant: Decimal) -> RecuPaiement:
        """Accepte le paiement ou lève PaiementRefuse."""

    @staticmethod
    def _verifier_montant(montant: Decimal) -> None:
        if not isinstance(montant, Decimal):
            raise TypeError("Le montant à payer doit être un Decimal")
        if not montant.is_finite() or montant <= 0:
            raise ValueError("Le montant à payer doit être fini et strictement positif")


class PasserelleBancaire(Protocol):
    def debiter(self, jeton: str, montant: Decimal) -> str:
        """Débite la carte représentée par le jeton et renvoie la référence."""
        ...


class PasserelleSimulee:
    """Passerelle locale, réservée aux démonstrations et aux tests."""

    def __init__(self, plafond: Decimal = Decimal("20000")):
        self._plafond = plafond
        self._numeros = itertools.count(1)
        self.operations: list[tuple[str, Decimal]] = []

    def debiter(self, jeton: str, montant: Decimal) -> str:
        if montant > self._plafond:
            raise PaiementRefuse("Paiement refusé par la banque : plafond dépassé")
        self.operations.append((jeton, montant))
        return f"TX-{next(self._numeros):06d}"


def numero_carte_valide(numero: str) -> bool:
    """Vérifie la longueur et la somme de contrôle de Luhn."""
    chiffres = numero.replace(" ", "")
    if not re.fullmatch(r"[0-9]{13,19}", chiffres):
        return False

    total = 0
    for position, caractere in enumerate(reversed(chiffres)):
        chiffre = int(caractere)
        if position % 2:
            chiffre *= 2
            if chiffre > 9:
                chiffre -= 9
        total += chiffre
    return total % 10 == 0


class PaiementCarte(MoyenPaiement):
    libelle = "Carte bancaire"

    def __init__(self, numero_carte: str, passerelle: PasserelleBancaire):
        if not numero_carte_valide(numero_carte):
            raise ValueError("Numéro de carte invalide")
        self._fin = numero_carte.replace(" ", "")[-4:]
        self._passerelle = passerelle

    def payer(self, montant: Decimal) -> RecuPaiement:
        self._verifier_montant(montant)
        reference = self._passerelle.debiter(f"tok-{self._fin}", montant)
        return RecuPaiement(self.libelle, montant, reference, encaisse=True)

    def __repr__(self) -> str:
        return f"PaiementCarte(**** {self._fin})"


class PaiementVirement(MoyenPaiement):
    libelle = "Virement bancaire"
    _references = itertools.count(1)

    def payer(self, montant: Decimal) -> RecuPaiement:
        self._verifier_montant(montant)
        reference = f"VIR-{next(self._references):06d}"
        return RecuPaiement(self.libelle, montant, reference, encaisse=False)


class PaiementLivraison(MoyenPaiement):
    libelle = "Paiement à la livraison"
    PLAFOND = Decimal("3000")

    def payer(self, montant: Decimal) -> RecuPaiement:
        self._verifier_montant(montant)
        if montant > self.PLAFOND:
            raise PaiementRefuse("Plafond du paiement à la livraison dépassé")
        return RecuPaiement(self.libelle, montant, "À encaisser par le livreur", encaisse=False)


class PaiementMobile(MoyenPaiement):
    """Paiement simulé avec un numéro mobile marocain."""

    libelle = "Paiement mobile"
    _references = itertools.count(1)

    def __init__(self, telephone: str):
        if not re.fullmatch(r"0[67][0-9]{8}", telephone.replace(" ", "")):
            raise ValueError("Numéro de mobile marocain attendu : 06… ou 07…")

    def payer(self, montant: Decimal) -> RecuPaiement:
        self._verifier_montant(montant)
        reference = f"MOB-{next(self._references):06d}"
        return RecuPaiement(self.libelle, montant, reference, encaisse=True)
