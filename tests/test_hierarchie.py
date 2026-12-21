from decimal import Decimal

import pytest

from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.cooperative import Cooperative
from soukconnect.panier import Panier
from soukconnect.produit import Produit, ProduitEnStock, ProduitNumerique, ProduitSurMesure


def tajine(cooperative: Cooperative | None = None) -> ProduitEnStock:
    return ProduitEnStock(
        "POT-12", "Tajine de Safi", Decimal("220"), 5, cooperative, Decimal("2.5")
    )


def tapis(cooperative: Cooperative | None = None) -> ProduitSurMesure:
    return ProduitSurMesure(
        "TAP-90", "Tapis Azilal", Decimal("2400"), 21, Decimal("6"), cooperative
    )


def atelier(cooperative: Cooperative | None = None) -> ProduitNumerique:
    return ProduitNumerique("ATL-01", "Atelier de tissage en ligne", Decimal("150"), cooperative)


def commander(*produits: Produit) -> Commande:
    panier = Panier(Client("Youssef", "youssef@example.ma", "Casablanca"))
    for produit in produits:
        panier.ajouter(produit)
    return Commande.depuis_panier(panier)


def test_produit_est_abstrait():
    with pytest.raises(TypeError, match="abstract"):
        Produit("ABC-123", "Générique", Decimal("10"))


def test_un_sur_mesure_est_toujours_disponible():
    produit = tapis()
    assert produit.est_disponible(50)
    produit.reserver(50)
    produit.liberer(50)
    assert produit.valeur_stock() == 0


def test_delai_du_sur_mesure_inclut_la_fabrication():
    assert tapis().delai_livraison_jours() == 24


def test_un_produit_numerique_ne_pese_rien():
    produit = atelier()
    assert produit.poids_kg == Decimal("0")
    assert produit.delai_livraison_jours() == 0


def test_valeur_stock_polymorphe():
    cooperative = Cooperative("Coopérative Mixte", "Safi")
    for creer in (tajine, tapis, atelier):
        cooperative.publier(creer(cooperative))
    assert cooperative.valeur_stock() == Decimal("1100")


@pytest.mark.parametrize(
    ("creer", "poids", "delai", "livraison"),
    [
        (tajine, Decimal("2.5"), 3, Decimal("35")),
        (tapis, Decimal("6"), 24, Decimal("0")),
        (atelier, Decimal("0"), 0, Decimal("0")),
    ],
)
def test_substitution_de_liskov(creer, poids, delai, livraison):
    commande = commander(creer())
    assert commande.poids_kg() == poids
    assert commande.delai_livraison_jours() == delai
    assert commande.frais_livraison() == livraison


def test_une_commande_uniquement_numerique_ne_paie_pas_de_livraison():
    commande = commander(atelier())
    assert commande.frais_livraison() == 0
    assert commande.total() == Decimal("150.00")


def test_le_delai_d_une_commande_est_celui_du_produit_le_plus_long():
    commande = commander(tajine(), tapis(), atelier())
    assert commande.delai_livraison_jours() == 24
    assert commande.poids_kg() == Decimal("8.5")


@pytest.mark.parametrize("delai", [0, -1, True, 1.5])
def test_la_fabrication_exige_un_delai_entier_positif(delai):
    with pytest.raises(ValueError, match="délai de fabrication"):
        ProduitSurMesure("TAP-90", "Tapis Azilal", Decimal("2400"), delai, Decimal("6"))


@pytest.mark.parametrize("poids", [Decimal("0"), Decimal("-1"), Decimal("NaN"), Decimal("Inf")])
def test_un_produit_physique_exige_un_poids_fini_positif(poids):
    with pytest.raises(ValueError, match="poids"):
        ProduitEnStock("POT-12", "Tajine de Safi", Decimal("220"), poids_kg=poids)
    with pytest.raises(ValueError, match="poids"):
        ProduitSurMesure("TAP-90", "Tapis Azilal", Decimal("2400"), 21, poids)


def test_le_poids_tient_compte_des_quantites_et_l_affichage_reste_lisible():
    produit_stocke, produit_numerique = tajine(), atelier()
    commande = commander(produit_stocke, produit_stocke, produit_numerique)
    assert commande.poids_kg() == Decimal("5.0")
    assert "3 en stock" in str(produit_stocke)
    assert "Disponible immédiatement" in str(produit_numerique)
