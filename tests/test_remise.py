from decimal import Decimal

import pytest

from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock
from soukconnect.remise import RemisePro, RemiseRamadan, SansRemise


def panier_avec_argan(prix: str, est_pro: bool = False) -> Panier:
    panier = Panier(Client("Client Mogador", "achats@example.ma", "Essaouira", est_pro=est_pro))
    panier.ajouter(ProduitEnStock("ARG-250", "Huile d'argan", Decimal(prix), stock=10))
    return panier


def test_sans_remise():
    assert SansRemise().appliquer(Decimal("100")) == Decimal("100")


def test_remise_ramadan_de_15_pourcent():
    assert RemiseRamadan().appliquer(Decimal("200")) == Decimal("170.00")


def test_remise_pro_arrondie_au_centime():
    assert RemisePro().appliquer(Decimal("149.95")) == Decimal("134.96")


def test_la_commande_applique_sa_politique_de_remise():
    panier = panier_avec_argan("149.90", est_pro=True)
    panier.changer_quantite(panier.lignes[0].produit, 10)
    commande = Commande.depuis_panier(panier, remise=RemisePro())
    assert commande.sous_total() == Decimal("1349.10")
    assert commande.frais_livraison() == Decimal("0")


def test_la_remise_pro_automatique_modifie_le_seuil_de_livraison():
    commande = Commande.depuis_panier(panier_avec_argan("550", est_pro=True))
    assert commande.sous_total() == Decimal("495.00")
    assert commande.frais_livraison() == Decimal("35")
    assert commande.total() == Decimal("530.00")


def test_un_particulier_ne_recoit_pas_de_remise_automatique():
    commande = Commande.depuis_panier(panier_avec_argan("550"))
    assert commande.sous_total() == commande.total() == Decimal("550.00")


def test_une_politique_explicite_prime_sur_la_remise_pro():
    commande = Commande.depuis_panier(panier_avec_argan("550", est_pro=True), remise=SansRemise())
    assert commande.total() == Decimal("550.00")


def test_la_commande_fige_le_resultat_d_une_strategie_structurelle():
    class RemiseFixe:
        reduction = Decimal("5")

        def __bool__(self) -> bool:
            return False

        def appliquer(self, montant: Decimal) -> Decimal:
            return montant - self.reduction

    remise = RemiseFixe()
    commande = Commande.depuis_panier(panier_avec_argan("100", est_pro=True), remise=remise)
    remise.reduction = Decimal("20")
    assert commande.sous_total() == Decimal("95.00")


def test_une_remise_invalide_defait_la_reservation_et_conserve_le_panier():
    class Majoration:
        def appliquer(self, montant: Decimal) -> Decimal:
            return montant + Decimal("1")

    panier = panier_avec_argan("100")
    produit = panier.lignes[0].produit
    with pytest.raises(ValueError, match="après remise"):
        Commande.depuis_panier(panier, remise=Majoration())
    assert produit.stock == 10
    assert panier.quantite_de(produit) == 1
