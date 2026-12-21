"""Catalogue indexé par SKU et par nom de coopérative."""

from collections.abc import Iterator

from soukconnect.exceptions import ErreurSoukConnect
from soukconnect.produit import Produit


class ProduitIntrouvable(ErreurSoukConnect):
    """Aucun produit ne porte cette référence."""


class Catalogue:
    def __init__(self) -> None:
        self._par_sku: dict[str, Produit] = {}
        self._par_cooperative: dict[str, dict[str, Produit]] = {}

    def ajouter(self, produit: Produit) -> None:
        if produit.sku in self._par_sku:
            raise ValueError(f"Le SKU {produit.sku} existe déjà")
        self._par_sku[produit.sku] = produit
        if produit.cooperative is not None:
            self._par_cooperative.setdefault(produit.cooperative.nom, {})[produit.sku] = produit

    def trouver(self, sku: str) -> Produit:
        try:
            return self._par_sku[sku]
        except KeyError:
            raise ProduitIntrouvable(f"Aucun produit de référence {sku}") from None

    def rechercher_lineaire(self, sku: str) -> Produit | None:
        """Parcourt les produits dans leur ordre d'insertion."""
        for produit in self._par_sku.values():
            if produit.sku == sku:
                return produit
        return None

    def retirer(self, sku: str) -> Produit:
        produit = self.trouver(sku)
        if produit.cooperative is not None:
            nom = produit.cooperative.nom
            produits = self._par_cooperative[nom]
            del produits[sku]
            if not produits:
                del self._par_cooperative[nom]
        del self._par_sku[sku]
        return produit

    def par_cooperative(self, nom: str) -> list[Produit]:
        produits = self._par_cooperative.get(nom)
        return list(produits.values()) if produits is not None else []

    def __contains__(self, sku: object) -> bool:
        return isinstance(sku, str) and sku in self._par_sku

    def __len__(self) -> int:
        return len(self._par_sku)

    def __iter__(self) -> Iterator[Produit]:
        return iter(self._par_sku.values())
