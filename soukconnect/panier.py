"""Gestion du panier d'achat de SoukConnect."""

from __future__ import annotations

from decimal import Decimal

from soukconnect.client import Client
from soukconnect.montant import Montant
from soukconnect.produit import Produit, verifier_quantite


class LignePanier:
    """Un produit et sa quantité dans le panier."""

    def __init__(self, produit: Produit, quantite: int):
        verifier_quantite(quantite)
        self.produit = produit
        self.quantite = quantite

    def sous_total(self) -> Decimal:
        return (Montant(self.produit.prix) * self.quantite).valeur

    def __repr__(self) -> str:
        return f"LignePanier({self.produit.sku!r}, quantite={self.quantite})"


class Panier:
    """Le panier d'achat d'un client.

    Le panier vérifie la disponibilité des produits sans réserver
    le stock. La réservation intervient lors de la commande.
    """

    def __init__(self, client: Client):
        self._client = client
        self._lignes: dict[str, LignePanier] = {}

    @property
    def client(self) -> Client:
        return self._client

    @property
    def lignes(self) -> tuple[LignePanier, ...]:
        return tuple(self._lignes.values())

    def ligne_de(self, produit: Produit) -> LignePanier | None:
        """Retrouve la ligne correspondant au SKU du produit."""
        return self._lignes.get(produit.sku)

    def quantite_de(self, produit: Produit) -> int:
        """Retourne la quantité présente dans le panier."""
        ligne = self.ligne_de(produit)
        return ligne.quantite if ligne is not None else 0

    def ajouter(self, produit: Produit, quantite: int = 1) -> None:
        """Ajoute un produit ou augmente sa quantité."""
        verifier_quantite(quantite)

        ligne = self.ligne_de(produit)
        total = self.quantite_de(produit) + quantite

        produit_reference = ligne.produit if ligne is not None else produit
        produit_reference.verifier_disponibilite(total)

        if ligne is None:
            self._lignes[produit.sku] = LignePanier(produit, quantite)
        else:
            ligne.quantite = total

    def retirer(self, produit: Produit, quantite: int | None = None) -> None:
        """Retire une quantité ou supprime entièrement une ligne."""
        ligne = self._lignes[produit.sku]

        if quantite is None:
            del self._lignes[produit.sku]
            return

        verifier_quantite(quantite)

        if quantite >= ligne.quantite:
            del self._lignes[produit.sku]
        else:
            ligne.quantite -= quantite

    def changer_quantite(self, produit: Produit, quantite: int) -> None:
        """Modifie la quantité après vérification du stock."""
        verifier_quantite(quantite)

        ligne = self._lignes[produit.sku]
        ligne.produit.verifier_disponibilite(quantite)
        ligne.quantite = quantite

    def nombre_articles(self) -> int:
        """Retourne le nombre total d'articles."""
        return sum(ligne.quantite for ligne in self._lignes.values())

    def sous_total(self) -> Decimal:
        """Calcule le montant du panier hors livraison."""
        return sum(
            (ligne.sous_total() for ligne in self._lignes.values()),
            Decimal("0"),
        )

    def est_vide(self) -> bool:
        """Indique si le panier est vide."""
        return not self._lignes

    def vider(self) -> None:
        """Supprime tous les articles du panier."""
        self._lignes.clear()
