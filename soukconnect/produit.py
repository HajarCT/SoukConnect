"""Les produits vendus par les coopératives."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from decimal import Decimal
from threading import Lock

from soukconnect.cooperative import Cooperative
from soukconnect.exceptions import QuantiteInvalide, StockInsuffisant
from soukconnect.outils import arrondir, formater_prix

MOTIF_SKU = re.compile(r"^[A-Z]{3}-[0-9]{2,4}$")  # ex. ARG-250, TAP-01
DELAI_EXPEDITION_JOURS = 3


def verifier_quantite(quantite: int) -> None:
    """Refuse toute quantité qui n'est pas un entier strictement positif."""
    if isinstance(quantite, bool) or not isinstance(quantite, int) or quantite <= 0:
        raise QuantiteInvalide(f"Quantité invalide : {quantite!r}")


def _verifier_poids_physique(poids_kg: Decimal) -> None:
    if not isinstance(poids_kg, Decimal):
        raise TypeError("Le poids doit être un Decimal")
    if not poids_kg.is_finite() or poids_kg <= 0:
        raise ValueError("Le poids d'un produit physique doit être fini et strictement positif")


class Produit(ABC):
    """Contrat commun des articles du catalogue."""

    def __init__(
        self,
        sku: str,
        nom: str,
        prix: Decimal,
        cooperative: Cooperative | None = None,
    ):
        if not MOTIF_SKU.fullmatch(sku):
            raise ValueError(f"SKU invalide : {sku!r} (attendu : ABC-123)")
        self._sku = sku
        self.nom = nom  # passe par le setter, donc par la validation
        self.prix = prix
        self._cooperative = cooperative

    # --- Propriétés ------------------------------------------------------------
    @property
    def sku(self) -> str:
        return self._sku

    @property
    def nom(self) -> str:
        return self._nom

    @nom.setter
    def nom(self, valeur: str) -> None:
        if not valeur or not valeur.strip():
            raise ValueError("Le nom du produit est obligatoire")
        self._nom = valeur.strip()

    @property
    def prix(self) -> Decimal:
        return self._prix

    @prix.setter
    def prix(self, valeur: Decimal) -> None:
        if not isinstance(valeur, Decimal):
            raise TypeError("Le prix doit être un Decimal, par exemple Decimal('149.90')")
        if not valeur.is_finite() or valeur <= 0:
            raise ValueError("Le prix doit être fini et strictement positif")
        prix_arrondi = arrondir(valeur)
        if prix_arrondi == 0:
            raise ValueError("Le prix arrondi doit être d'au moins un centime")
        self._prix = prix_arrondi

    @property
    def cooperative(self) -> Cooperative | None:
        return self._cooperative

    @property
    @abstractmethod
    def poids_kg(self) -> Decimal:
        """Poids à expédier par article, en kilogrammes."""

    @abstractmethod
    def delai_livraison_jours(self) -> int:
        """Délai de livraison ou de mise à disposition, en jours."""

    def est_disponible(self, quantite: int = 1) -> bool:
        return True

    def verifier_disponibilite(self, quantite: int) -> None:
        """Lève StockInsuffisant si la quantité ne peut pas être servie."""
        if not self.est_disponible(quantite):
            raise StockInsuffisant(self.sku, quantite, 0)

    def reserver(self, quantite: int) -> None:
        """Valide la quantité et réserve les articles qui en ont besoin."""
        verifier_quantite(quantite)
        self.verifier_disponibilite(quantite)

    def liberer(self, quantite: int) -> None:
        """Libère une réservation."""
        verifier_quantite(quantite)

    def valeur_stock(self) -> Decimal:
        return Decimal("0")

    # --- Méthodes spéciales --------------------------------------------------------
    def __eq__(self, autre: object) -> bool:
        return isinstance(autre, Produit) and self._sku == autre._sku

    def __hash__(self) -> int:
        return hash(self._sku)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(sku={self._sku!r}, nom={self._nom!r})"

    def __str__(self) -> str:
        """Affichage lisible du produit, de son prix et de sa disponibilité."""
        return f"{self.nom} ({self.sku}) — {formater_prix(self.prix)} — {self._disponibilite()}"

    def _disponibilite(self) -> str:
        return "Disponible" if self.est_disponible() else "Indisponible"


class ProduitEnStock(Produit):
    """Produit fabriqué à l'avance, dont le stock ne peut devenir négatif."""

    def __init__(
        self,
        sku: str,
        nom: str,
        prix: Decimal,
        stock: int = 0,
        cooperative: Cooperative | None = None,
        poids_kg: Decimal = Decimal("1"),
    ):
        super().__init__(sku, nom, prix, cooperative)
        if isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
            raise ValueError("Le stock initial doit être un entier positif ou nul")
        _verifier_poids_physique(poids_kg)
        self._stock = stock
        self._poids_kg = poids_kg
        self._verrou_stock = Lock()

    @property
    def stock(self) -> int:
        return self._stock

    @property
    def poids_kg(self) -> Decimal:
        return self._poids_kg

    def delai_livraison_jours(self) -> int:
        return DELAI_EXPEDITION_JOURS

    def est_disponible(self, quantite: int = 1) -> bool:
        return quantite <= self._stock

    def verifier_disponibilite(self, quantite: int) -> None:
        disponible = self._stock
        if quantite > disponible:
            raise StockInsuffisant(self.sku, quantite, disponible)

    def reserver(self, quantite: int) -> None:
        with self._verrou_stock:
            super().reserver(quantite)
            self._stock -= quantite

    def liberer(self, quantite: int) -> None:
        super().liberer(quantite)
        with self._verrou_stock:
            self._stock += quantite

    def reapprovisionner(self, quantite: int) -> None:
        """La coopérative ajoute des articles fabriqués."""
        self.liberer(quantite)

    def valeur_stock(self) -> Decimal:
        return self.prix * self.stock

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(sku={self._sku!r}, nom={self._nom!r}, "
            f"prix=Decimal('{self._prix}'), stock={self._stock})"
        )

    def _disponibilite(self) -> str:
        stock = self.stock
        return f"{stock} en stock" if stock > 0 else "Rupture de stock"


class ProduitSurMesure(Produit):
    """Produit physique fabriqué à la commande."""

    def __init__(
        self,
        sku: str,
        nom: str,
        prix: Decimal,
        delai_fabrication_jours: int,
        poids_kg: Decimal,
        cooperative: Cooperative | None = None,
    ):
        super().__init__(sku, nom, prix, cooperative)
        if type(delai_fabrication_jours) is not int or delai_fabrication_jours < 1:
            raise ValueError("Le délai de fabrication doit être un nombre entier de jours positif")
        _verifier_poids_physique(poids_kg)
        self._delai_fabrication_jours = delai_fabrication_jours
        self._poids_kg = poids_kg

    @property
    def poids_kg(self) -> Decimal:
        return self._poids_kg

    def delai_livraison_jours(self) -> int:
        return self._delai_fabrication_jours + DELAI_EXPEDITION_JOURS

    def _disponibilite(self) -> str:
        return "Fabriqué sur commande"


class ProduitNumerique(Produit):
    """Produit disponible immédiatement, sans expédition."""

    @property
    def poids_kg(self) -> Decimal:
        return Decimal("0")

    def delai_livraison_jours(self) -> int:
        return 0

    def _disponibilite(self) -> str:
        return "Disponible immédiatement"
