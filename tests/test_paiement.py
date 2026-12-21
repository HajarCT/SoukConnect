from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
from decimal import Decimal
from threading import Event

import pytest

from soukconnect.client import Client
from soukconnect.commande import Commande, StatutCommande
from soukconnect.exceptions import PaiementRefuse, TransitionInterdite
from soukconnect.fabrique_paiement import MoyenPaiementFactory
from soukconnect.paiement import (
    MoyenPaiement,
    PaiementCarte,
    PaiementLivraison,
    PaiementMobile,
    PaiementVirement,
    PasserelleSimulee,
    RecuPaiement,
    numero_carte_valide,
)
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock

CARTE_DE_TEST = "4111 1111 1111 1111"


def commande_de(prix: str) -> Commande:
    panier = Panier(Client("Youssef", "youssef@example.ma", "Casablanca"))
    panier.ajouter(ProduitEnStock("TAP-01", "Tapis", Decimal(prix), stock=2))
    return Commande.depuis_panier(panier)


@pytest.mark.parametrize(
    ("numero", "attendu"),
    [
        (CARTE_DE_TEST, True),
        ("4111 1111 1111 1112", False),
        ("1234", False),
        ("abcd", False),
        ("²" * 16, False),
    ],
)
def test_algorithme_de_luhn(numero, attendu):
    assert numero_carte_valide(numero) is attendu


def test_une_carte_invalide_est_refusee_des_la_creation():
    with pytest.raises(ValueError, match="carte invalide"):
        PaiementCarte("4111 1111 1111 1112", PasserelleSimulee())


def test_la_fabrique_cree_une_carte_qui_debite_la_passerelle_injectee():
    passerelle = PasserelleSimulee()
    fabrique = MoyenPaiementFactory(passerelle)
    moyen = fabrique.creer("carte", {"numero_carte": CARTE_DE_TEST})
    assert isinstance(moyen, PaiementCarte)
    commande = commande_de("149.90")
    recu = commande.payer(moyen)
    assert passerelle.operations == [("tok-1111", Decimal("184.90"))]
    assert recu.reference == "TX-000001"
    assert recu.encaisse
    with pytest.raises(FrozenInstanceError):
        recu.montant = Decimal("1")


def test_le_numero_complet_n_est_jamais_conserve():
    carte = PaiementCarte(CARTE_DE_TEST, PasserelleSimulee())
    assert repr(carte) == "PaiementCarte(**** 1111)"
    assert CARTE_DE_TEST.replace(" ", "") not in str(vars(carte))


def test_paiement_a_la_livraison_plafonne():
    moyen = PaiementLivraison()
    assert not moyen.payer(Decimal("3000.00")).encaisse
    with pytest.raises(PaiementRefuse):
        moyen.payer(Decimal("3000.01"))


def test_un_virement_reste_a_encaisser_et_a_une_reference_unique():
    premier = PaiementVirement().payer(Decimal("500"))
    suivant = PaiementVirement().payer(Decimal("100"))
    assert not premier.encaisse
    assert premier.reference.startswith("VIR-")
    assert premier.reference != suivant.reference


def test_paiement_mobile_numero_marocain():
    recu = PaiementMobile("06 12 34 56 78").payer(Decimal("100"))
    assert recu.reference.startswith("MOB-")
    assert recu.encaisse
    with pytest.raises(ValueError, match="mobile marocain"):
        PaiementMobile("05 12 34 56 78")


@pytest.fixture(
    params=["carte", "livraison", "mobile", "virement"],
)
def moyen(request) -> MoyenPaiement:
    fabrique = MoyenPaiementFactory(PasserelleSimulee())
    return fabrique.creer(request.param, {"numero_carte": CARTE_DE_TEST, "telephone": "0712345678"})


def test_polymorphisme_la_commande_accepte_tout_moyen(moyen):
    commande = commande_de("1200")
    recu = commande.payer(moyen)
    assert commande.statut is StatutCommande.PAYEE
    assert recu.montant == commande.total()
    assert commande.recu is recu


@pytest.mark.parametrize("montant", [Decimal("0"), Decimal("-1"), Decimal("NaN"), Decimal("Inf")])
def test_tous_les_moyens_refusent_un_montant_invalide(moyen, montant):
    with pytest.raises(ValueError, match="fini et strictement positif"):
        moyen.payer(montant)


def test_un_paiement_refuse_laisse_la_commande_en_attente_et_permet_de_reessayer():
    commande = commande_de("3500")
    passerelle = PasserelleSimulee(plafond=Decimal("3000"))
    for moyen_refuse in (PaiementLivraison(), PaiementCarte(CARTE_DE_TEST, passerelle)):
        with pytest.raises(PaiementRefuse):
            commande.payer(moyen_refuse)
        assert commande.statut is StatutCommande.EN_ATTENTE
        assert commande.historique == (StatutCommande.EN_ATTENTE,)
        assert commande.recu is None
    assert passerelle.operations == []
    assert commande.payer(PaiementVirement()).montant == Decimal("3500")


def test_on_ne_debite_pas_deux_fois():
    passerelle = PasserelleSimulee()
    carte = PaiementCarte(CARTE_DE_TEST, passerelle)
    commande = commande_de("200")
    recu = commande.payer(carte)
    with pytest.raises(TransitionInterdite):
        commande.payer(carte)
    assert len(passerelle.operations) == 1
    assert commande.recu is recu


def test_un_paiement_en_cours_bloque_les_debits_concurrents_et_l_annulation():
    commence, terminer = Event(), Event()

    class PasserelleBloquante(PasserelleSimulee):
        def debiter(self, jeton: str, montant: Decimal) -> str:
            commence.set()
            assert terminer.wait(timeout=10)
            return super().debiter(jeton, montant)

    passerelle = PasserelleBloquante()
    carte = PaiementCarte(CARTE_DE_TEST, passerelle)
    commande = commande_de("200")
    with ThreadPoolExecutor(max_workers=1) as executor:
        paiement = executor.submit(commande.payer, carte)
        try:
            assert commence.wait(timeout=10)
            with pytest.raises(TransitionInterdite, match="paiement est en cours"):
                commande.payer(carte)
            with pytest.raises(TransitionInterdite, match="paiement est en cours"):
                commande.annuler()
        finally:
            terminer.set()
        assert paiement.result(timeout=10) is commande.recu

    assert passerelle.operations == [("tok-1111", Decimal("235.00"))]
    assert commande.historique == (StatutCommande.EN_ATTENTE, StatutCommande.PAYEE)


def test_la_fabrique_accepte_une_extension_et_refuse_un_code_inconnu():
    class PaiementComptoir(MoyenPaiement):
        libelle = "Paiement au comptoir"

        def __init__(self, reference: str):
            self._reference = reference

        def payer(self, montant: Decimal) -> RecuPaiement:
            self._verifier_montant(montant)
            return RecuPaiement(self.libelle, montant, self._reference, encaisse=False)

    fabrique = MoyenPaiementFactory(PasserelleSimulee())
    assert fabrique.codes() == ["carte", "livraison", "mobile", "virement"]
    with pytest.raises(ValueError, match="inconnu"):
        fabrique.creer("comptoir")

    fabrique.enregistrer("comptoir", lambda details: PaiementComptoir(details["reference"]))
    assert "comptoir" in fabrique.codes()
    moyen = fabrique.creer("comptoir", {"reference": "COMP-1"})
    commande = commande_de("100")
    recu = commande.payer(moyen)
    assert commande.statut is StatutCommande.PAYEE
    assert recu == RecuPaiement("Paiement au comptoir", Decimal("135.00"), "COMP-1", encaisse=False)


@pytest.mark.parametrize("code", ["carte", "mobile"])
def test_la_fabrique_exige_les_details_du_moyen(code):
    fabrique = MoyenPaiementFactory(PasserelleSimulee())
    with pytest.raises(ValueError, match="Numéro"):
        fabrique.creer(code)
