from decimal import Decimal

import pytest

from soukconnect.client import Client
from soukconnect.commande import Commande, StatutCommande
from soukconnect.file_commandes import (
    FileChainee,
    FileCommandes,
    FileCommandesPrioritaire,
    FileVide,
)
from soukconnect.paiement import PaiementLivraison
from soukconnect.panier import Panier
from soukconnect.pile import Pile, PileVide
from soukconnect.produit import ProduitEnStock


def commande_creee(*, payee: bool = True) -> Commande:
    panier = Panier(Client("Youssef Alaoui", "youssef@example.ma", "Casablanca"))
    panier.ajouter(ProduitEnStock("ARG-250", "Huile d'argan 250 ml", Decimal("149.90"), 20))
    commande = Commande.depuis_panier(panier)
    if payee:
        commande.payer(PaiementLivraison())
    return commande


def test_pile_lifo_et_sommet():
    pile = Pile[str]()
    assert pile.est_vide()
    for element in "ABC":
        pile.empiler(element)
    assert pile.sommet() == "C"
    assert len(pile) == 3
    assert [pile.depiler() for _ in range(3)] == ["C", "B", "A"]
    assert pile.est_vide()


def test_pile_videe_et_reutilisee_avec_une_valeur_none():
    pile = Pile[int | None]()
    pile.empiler(1)
    pile.vider()
    with pytest.raises(PileVide):
        pile.sommet()
    with pytest.raises(PileVide):
        pile.depiler()
    pile.empiler(None)
    assert pile.depiler() is None


def test_file_chainee_fifo():
    file = FileChainee[int]()
    for element in (1, 2, 3):
        file.enfiler(element)
    assert file.defiler() == 1
    file.enfiler(4)
    assert list(file) == [2, 3, 4]
    assert len(file) == 3
    assert [file.defiler() for _ in range(3)] == [2, 3, 4]


def test_file_chainee_se_vide_proprement():
    file = FileChainee[str | None]()
    file.enfiler(None)
    assert file.tete() is None
    assert file.defiler() is None
    assert file.est_vide()
    assert len(file) == 0
    assert list(file) == []
    with pytest.raises(FileVide):
        file.defiler()
    with pytest.raises(FileVide):
        file.tete()
    file.enfiler("SC-1002")
    assert list(file) == ["SC-1002"]
    assert file.tete() == "SC-1002"


def test_les_commandes_sont_preparees_dans_l_ordre_d_arrivee():
    file = FileCommandes()
    premiere, deuxieme = commande_creee(), commande_creee()
    file.ajouter(premiere)
    file.ajouter(deuxieme)
    assert len(file) == 2
    assert file.position(deuxieme.numero) == 2
    assert file.consulter() is premiere
    assert file.prochaine() is premiere
    assert premiere.statut is StatutCommande.PAYEE
    assert file.position(deuxieme.numero) == 1


@pytest.mark.parametrize("fabrique", [FileCommandes, FileCommandesPrioritaire])
def test_une_file_refuse_les_commandes_non_payees_ou_dupliquees(fabrique):
    file = fabrique()
    with pytest.raises(ValueError, match="payée"):
        file.ajouter(commande_creee(payee=False))
    commande = commande_creee()
    file.ajouter(commande)
    with pytest.raises(ValueError, match="déjà"):
        file.ajouter(commande)
    assert len(file) == 1
    assert file.prochaine() is commande
    file.ajouter(commande)
    assert file.prochaine() is commande
    assert file.consulter() is None
    with pytest.raises(FileVide):
        file.prochaine()


def test_la_position_ignore_les_commandes_qui_ne_sont_plus_payees():
    file = FileCommandes()
    annulee, prete, expediee = [commande_creee() for _ in range(3)]
    for commande in (annulee, prete, expediee):
        file.ajouter(commande)
    annulee.annuler()
    expediee.expedier()
    assert len(file) == 1
    assert file.position(prete.numero) == 1
    for numero in (annulee.numero, expediee.numero, "SC-INCONNUE"):
        with pytest.raises(KeyError):
            file.position(numero)
    assert file.consulter() is prete
    assert file.prochaine() is prete
    assert file.consulter() is None


def test_les_commandes_express_passent_en_premier_avec_fifo_par_priorite():
    file = FileCommandesPrioritaire()
    normale_1, express_1, normale_2, express_2 = [commande_creee() for _ in range(4)]
    file.ajouter(normale_1)
    file.ajouter(express_1, express=True)
    file.ajouter(normale_2)
    file.ajouter(express_2, express=True)
    assert file.consulter() is express_1
    assert [file.prochaine() for _ in range(4)] == [express_1, express_2, normale_1, normale_2]


def test_la_file_prioritaire_ignore_une_commande_express_annulee():
    file = FileCommandesPrioritaire()
    normale, express = commande_creee(), commande_creee()
    file.ajouter(normale)
    file.ajouter(express, express=True)
    express.annuler()
    assert len(file) == 1
    assert file.prochaine() is normale
    assert file.consulter() is None
