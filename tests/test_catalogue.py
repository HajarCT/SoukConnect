from decimal import Decimal

import pytest

from soukconnect.catalogue import Catalogue, ProduitIntrouvable
from soukconnect.cooperative import Cooperative
from soukconnect.produit import ProduitEnStock, ProduitNumerique


def test_trouver_par_reference_et_garder_l_ordre_d_insertion():
    catalogue = Catalogue()
    huile = ProduitEnStock("ARG-250", "Huile", Decimal("150"), 20)
    atelier = ProduitNumerique("ATL-01", "Atelier de tissage", Decimal("100"))
    catalogue.ajouter(huile)
    catalogue.ajouter(atelier)
    assert catalogue.trouver("ARG-250") is huile
    assert catalogue.rechercher_lineaire("ATL-01") is atelier
    assert "ATL-01" in catalogue
    assert list(catalogue) == [huile, atelier]


def test_reference_inconnue():
    catalogue = Catalogue()
    with pytest.raises(ProduitIntrouvable, match="XXX-000"):
        catalogue.trouver("XXX-000")
    with pytest.raises(ProduitIntrouvable):
        catalogue.retirer("XXX-000")
    assert catalogue.rechercher_lineaire("XXX-000") is None
    assert "XXX-000" not in catalogue


def test_un_sku_duplique_ne_modifie_aucun_index():
    catalogue = Catalogue()
    arga = Cooperative("Arga", "Essaouira")
    autre = Cooperative("Autre", "Agadir")
    original = ProduitEnStock("ARG-250", "Huile", Decimal("150"), 20, arga)
    doublon = ProduitNumerique("ARG-250", "Atelier", Decimal("100"), autre)
    catalogue.ajouter(original)
    with pytest.raises(ValueError, match="existe déjà"):
        catalogue.ajouter(doublon)
    assert catalogue.trouver("ARG-250") is original
    assert catalogue.par_cooperative(arga.nom) == [original]
    assert catalogue.par_cooperative(autre.nom) == []
    assert len(catalogue) == 1


def test_index_par_cooperative_coherent_apres_suppression_et_ajout():
    catalogue = Catalogue()
    arga = Cooperative("Arga", "Essaouira")
    huile = ProduitEnStock("ARG-250", "Huile", Decimal("150"), 20, arga)
    amlou = ProduitEnStock("ARG-310", "Amlou", Decimal("90"), 20, arga)
    atelier = ProduitNumerique("ATL-01", "Atelier", Decimal("100"))
    for produit in (huile, amlou, atelier):
        catalogue.ajouter(produit)
    catalogue.par_cooperative(arga.nom).clear()
    assert catalogue.par_cooperative(arga.nom) == [huile, amlou]
    assert catalogue.retirer(huile.sku) is huile
    assert catalogue.par_cooperative(arga.nom) == [amlou]
    assert huile.sku not in catalogue
    assert catalogue.retirer(amlou.sku) is amlou
    assert catalogue.par_cooperative(arga.nom) == []
    assert catalogue.retirer(atelier.sku) is atelier
    assert len(catalogue) == 0
    catalogue.ajouter(huile)
    assert catalogue.par_cooperative(arga.nom) == [huile]


def test_cooperative_rejette_un_sku_deja_publie_sans_alterer_le_stock():
    arga = Cooperative("Arga", "Essaouira")
    huile = ProduitEnStock("ARG-250", "Huile", Decimal("150"), 2, arga)
    arga.publier(huile)

    with pytest.raises(ValueError, match="déjà publié"):
        arga.publier(ProduitNumerique(huile.sku, "Atelier", Decimal("100"), arga))

    assert arga.produits == (huile,)
    assert arga.valeur_stock() == Decimal("300.00")
