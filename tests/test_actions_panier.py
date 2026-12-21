from decimal import Decimal

import pytest

from soukconnect.actions_panier import AjouterArticle, ChangerQuantite, Historique, RetirerArticle
from soukconnect.client import Client
from soukconnect.exceptions import QuantiteInvalide, StockInsuffisant
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock


@pytest.fixture
def panier_et_produit():
    panier = Panier(Client("Youssef", "youssef@example.ma", "Casablanca"))
    produit = ProduitEnStock("ARG-250", "Huile d'argan 250 ml", Decimal("149.90"), 10)
    return panier, produit


def test_annuler_le_dernier_ajout(panier_et_produit):
    panier, produit = panier_et_produit
    historique = Historique()
    historique.executer(AjouterArticle(panier, produit, 2))
    historique.executer(AjouterArticle(panier, produit, 3))
    assert panier.quantite_de(produit) == 5
    historique.annuler()
    assert panier.quantite_de(produit) == 2
    historique.annuler()
    assert panier.est_vide()
    historique.retablir()
    assert panier.quantite_de(produit) == 2
    historique.retablir()
    assert panier.quantite_de(produit) == 5


def test_annuler_un_retrait_remet_le_produit_original_et_la_bonne_quantite(panier_et_produit):
    panier, produit = panier_et_produit
    historique = Historique()
    autre_reference = ProduitEnStock(produit.sku, "Huile", Decimal("99"), 1)
    historique.executer(AjouterArticle(panier, produit, 4))
    historique.executer(RetirerArticle(panier, autre_reference))
    assert panier.est_vide()
    historique.annuler()
    assert panier.lignes[0].produit is produit
    assert panier.quantite_de(produit) == 4
    historique.retablir()
    assert panier.est_vide()


def test_annuler_puis_retablir_un_changement_de_quantite(panier_et_produit):
    panier, produit = panier_et_produit
    historique = Historique()
    historique.executer(AjouterArticle(panier, produit))
    historique.executer(ChangerQuantite(panier, produit, 6))
    assert historique.annuler() == "Quantité de Huile d'argan 250 ml passée à 6"
    assert panier.quantite_de(produit) == 1
    historique.retablir()
    assert panier.quantite_de(produit) == 6


def test_annuler_et_retablir_un_historique_vide():
    historique = Historique()
    assert historique.annuler() is None
    assert historique.retablir() is None
    assert not historique.peut_annuler()
    assert not historique.peut_retablir()


def test_seule_une_nouvelle_action_reussie_efface_le_retablissement(panier_et_produit):
    panier, produit = panier_et_produit
    historique = Historique()
    historique.executer(AjouterArticle(panier, produit))
    historique.annuler()
    with pytest.raises(QuantiteInvalide):
        historique.executer(AjouterArticle(panier, produit, 0))
    with pytest.raises(KeyError):
        historique.executer(RetirerArticle(panier, produit))
    assert panier.est_vide()
    assert not historique.peut_annuler()
    assert historique.peut_retablir()
    historique.executer(AjouterArticle(panier, produit, 2))
    assert panier.quantite_de(produit) == 2
    assert historique.peut_annuler()
    assert not historique.peut_retablir()


def test_un_echec_d_annulation_conserve_l_action_au_sommet(panier_et_produit):
    panier, produit = panier_et_produit
    historique = Historique()
    historique.executer(AjouterArticle(panier, produit, 4))
    historique.executer(RetirerArticle(panier, produit))
    produit.reserver(8)

    with pytest.raises(StockInsuffisant):
        historique.annuler()
    assert panier.est_vide()
    assert historique.peut_annuler()
    assert not historique.peut_retablir()

    produit.liberer(8)
    assert historique.annuler() == "Retrait de Huile d'argan 250 ml"
    assert panier.quantite_de(produit) == 4


def test_un_echec_de_retablissement_conserve_l_action_au_sommet(panier_et_produit):
    panier, produit = panier_et_produit
    historique = Historique()
    historique.executer(AjouterArticle(panier, produit, 4))
    historique.annuler()
    produit.reserver(8)

    with pytest.raises(StockInsuffisant):
        historique.retablir()
    assert panier.est_vide()
    assert not historique.peut_annuler()
    assert historique.peut_retablir()

    produit.liberer(8)
    assert historique.retablir() == "Ajout de 4 × Huile d'argan 250 ml"
    assert panier.quantite_de(produit) == 4
