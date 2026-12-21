"""Actions réversibles du panier et historique à deux piles."""

from typing import Protocol

from soukconnect.panier import Panier
from soukconnect.pile import Pile
from soukconnect.produit import Produit


class Action(Protocol):
    """Une action laisse le panier intact si son exécution ou son annulation échoue."""

    description: str

    def executer(self) -> None: ...

    def annuler(self) -> None: ...


class AjouterArticle:
    def __init__(self, panier: Panier, produit: Produit, quantite: int = 1):
        self.panier = panier
        self.produit = produit
        self.quantite = quantite
        self.description = f"Ajout de {quantite} × {produit.nom}"

    def executer(self) -> None:
        self.panier.ajouter(self.produit, self.quantite)

    def annuler(self) -> None:
        self.panier.retirer(self.produit, self.quantite)


class RetirerArticle:
    """Retire la ligne entière et garde le produit réellement présent dans le panier."""

    def __init__(self, panier: Panier, produit: Produit):
        self.panier = panier
        self.produit = produit
        self.description = f"Retrait de {produit.nom}"
        self._ligne_retiree: tuple[Produit, int] | None = None

    def executer(self) -> None:
        ligne = self.panier.ligne_de(self.produit)
        if ligne is None:
            raise KeyError(self.produit.sku)
        retiree = (ligne.produit, ligne.quantite)
        self.panier.retirer(self.produit)
        self._ligne_retiree = retiree

    def annuler(self) -> None:
        if self._ligne_retiree is None:
            raise RuntimeError("Le retrait doit être exécuté avant de pouvoir être annulé")
        self.panier.ajouter(*self._ligne_retiree)


class ChangerQuantite:
    def __init__(self, panier: Panier, produit: Produit, nouvelle_quantite: int):
        self.panier = panier
        self.produit = produit
        self.nouvelle = nouvelle_quantite
        self.description = f"Quantité de {produit.nom} passée à {nouvelle_quantite}"
        self._ancienne: int | None = None

    def executer(self) -> None:
        ancienne = self.panier.quantite_de(self.produit)
        self.panier.changer_quantite(self.produit, self.nouvelle)
        self._ancienne = ancienne

    def annuler(self) -> None:
        if self._ancienne is None:
            raise RuntimeError("Le changement doit être exécuté avant de pouvoir être annulé")
        self.panier.changer_quantite(self.produit, self._ancienne)


class Historique:
    """Une pile par sens de navigation dans les actions du panier."""

    def __init__(self) -> None:
        self._annulables = Pile[Action]()
        self._retablissables = Pile[Action]()

    def executer(self, action: Action) -> None:
        """Exécute une nouvelle action avec une instance propre à cette entrée."""
        action.executer()
        self._annulables.empiler(action)
        self._retablissables.vider()

    def annuler(self) -> str | None:
        if not self.peut_annuler():
            return None
        action = self._annulables.sommet()
        action.annuler()
        self._retablissables.empiler(self._annulables.depiler())
        return action.description

    def retablir(self) -> str | None:
        if not self.peut_retablir():
            return None
        action = self._retablissables.sommet()
        action.executer()
        self._annulables.empiler(self._retablissables.depiler())
        return action.description

    def peut_annuler(self) -> bool:
        return not self._annulables.est_vide()

    def peut_retablir(self) -> bool:
        return not self._retablissables.est_vide()
