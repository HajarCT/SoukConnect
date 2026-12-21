"""La commande : un panier validé, avec son cycle de vie."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from decimal import Decimal
from threading import Lock

from soukconnect.client import Client
from soukconnect.etat_commande import EtatCommande, EtatEnAttente, StatutCommande
from soukconnect.exceptions import PanierVide, TransitionInterdite
from soukconnect.montant import Montant
from soukconnect.outils import formater_prix
from soukconnect.paiement import MoyenPaiement, RecuPaiement
from soukconnect.panier import Panier
from soukconnect.produit import Produit
from soukconnect.remise import PolitiqueRemise, remise_par_defaut

SEUIL_LIVRAISON_GRATUITE = Decimal("500")
FRAIS_LIVRAISON = Decimal("35")


@dataclass(frozen=True)
class LigneCommande:
    """Une ligne figée au moment de la commande : le prix ne bouge plus."""

    produit: Produit
    prix_unitaire: Decimal
    quantite: int

    def sous_total(self) -> Decimal:
        return (Montant(self.prix_unitaire) * self.quantite).valeur


class Commande:
    """Une commande passée par un client."""

    _numeros = itertools.count(1001)  # SC-1001, SC-1002…

    def __init__(
        self,
        client: Client,
        lignes: list[LigneCommande],
        remise: PolitiqueRemise | None = None,
    ):
        if not lignes:
            raise PanierVide("Une commande contient au moins une ligne")
        self._client = client
        self._lignes = tuple(lignes)
        politique = remise_par_defaut(client) if remise is None else remise
        brut = sum((ligne.sous_total() for ligne in self._lignes), Decimal("0"))
        self._sous_total = Montant(politique.appliquer(brut)).valeur
        if not 0 <= self._sous_total <= brut:
            raise ValueError("Le montant après remise doit être compris entre zéro et le brut")

        self._numero = f"SC-{next(Commande._numeros)}"
        self._etat: EtatCommande = EtatEnAttente()
        self._historique = [StatutCommande.EN_ATTENTE]
        self._recu: RecuPaiement | None = None
        self._paiement_en_cours = False
        self._verrou_cycle = Lock()

    @classmethod
    def depuis_panier(cls, panier: Panier, remise: PolitiqueRemise | None = None) -> Commande:
        """Réserve le stock de chaque ligne (tout ou rien), crée la commande, vide le panier."""
        lignes = [
            LigneCommande(ligne.produit, ligne.produit.prix, ligne.quantite)
            for ligne in panier.lignes
        ]
        if not lignes:
            raise PanierVide("Le panier est vide")
        reservees: list[tuple[Produit, int]] = []
        try:
            for ligne in lignes:
                ligne.produit.reserver(ligne.quantite)
                reservees.append((ligne.produit, ligne.quantite))
            commande = cls(panier.client, lignes, remise)
        except BaseException:
            for produit, quantite in reversed(reservees):
                produit.liberer(quantite)
            raise
        panier.vider()
        return commande

    # --- Lecture -------------------------------------------------------------------
    @property
    def numero(self) -> str:
        return self._numero

    @property
    def client(self) -> Client:
        return self._client

    @property
    def lignes(self) -> tuple[LigneCommande, ...]:
        return self._lignes

    @property
    def statut(self) -> StatutCommande:
        with self._verrou_cycle:
            return self._etat.statut

    @property
    def historique(self) -> tuple[StatutCommande, ...]:
        with self._verrou_cycle:
            return tuple(self._historique)

    @property
    def recu(self) -> RecuPaiement | None:
        with self._verrou_cycle:
            return self._recu

    # --- Montants ------------------------------------------------------------------
    def sous_total(self) -> Decimal:
        """Sous-total remisé, figé à la création de la commande."""
        return self._sous_total

    def poids_kg(self) -> Decimal:
        poids = (ligne.produit.poids_kg * ligne.quantite for ligne in self._lignes)
        return sum(poids, Decimal("0"))

    def frais_livraison(self) -> Decimal:
        if self.poids_kg() == 0 or self.sous_total() > SEUIL_LIVRAISON_GRATUITE:
            return Decimal("0")
        return FRAIS_LIVRAISON

    def total(self) -> Decimal:
        montant = Montant(self.sous_total())
        livraison = Montant(self.frais_livraison())
        return (montant + livraison).valeur

    def delai_livraison_jours(self) -> int:
        """Délai du produit qui demande le plus de temps."""
        return max(ligne.produit.delai_livraison_jours() for ligne in self._lignes)

    # --- Cycle de vie --------------------------------------------------------------
    def _changer_etat(self, etat: EtatCommande) -> None:
        self._historique.append(etat.statut)
        self._etat = etat

    def _verifier_paiement_inactif(self) -> None:
        if self._paiement_en_cours:
            raise TransitionInterdite(f"{self.numero} : un paiement est en cours")

    def payer(self, moyen: MoyenPaiement) -> RecuPaiement:
        """Valide la transition, délègue le paiement et garde le reçu en cas de succès."""
        with self._verrou_cycle:
            self._verifier_paiement_inactif()
            suivant = self._etat.payer(self.numero)
            self._paiement_en_cours = True
        try:
            recu = moyen.payer(self.total())
            with self._verrou_cycle:
                self._changer_etat(suivant)
                self._recu = recu
            return recu
        finally:
            with self._verrou_cycle:
                self._paiement_en_cours = False

    def expedier(self) -> None:
        with self._verrou_cycle:
            self._changer_etat(self._etat.expedier(self.numero))

    def livrer(self) -> None:
        with self._verrou_cycle:
            self._changer_etat(self._etat.livrer(self.numero))

    def annuler(self) -> None:
        """Annule la commande et remet les articles en stock."""
        with self._verrou_cycle:
            self._verifier_paiement_inactif()
            suivant = self._etat.annuler(self.numero)
            for ligne in self._lignes:
                ligne.produit.liberer(ligne.quantite)
            self._changer_etat(suivant)

    def __repr__(self) -> str:
        return f"Commande({self._numero}, statut={self.statut.name}, total={self.total()})"

    def __str__(self) -> str:
        """Affichage synthétique de la commande pour le client."""
        return (
            f"Commande {self.numero} — {self.statut.value} — Total : {formater_prix(self.total())}"
        )
