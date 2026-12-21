from html.parser import HTMLParser
from http.client import HTTPConnection
from threading import Thread
from urllib.parse import urlencode
from wsgiref.simple_server import make_server

import pytest

from soukconnect.interface_panier import creer_demo

ARGAN = "ARG-250"


class BoutonsHistorique(HTMLParser):
    def __init__(self, page: str):
        super().__init__()
        self.actifs: dict[str, bool] = {}
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attributs = dict(attrs)
        identifiant = attributs.get("id")
        if tag == "button" and identifiant in {"annuler", "retablir"}:
            self.actifs[identifiant] = "disabled" not in attributs


@pytest.fixture
def connexion():
    with make_server("127.0.0.1", 0, creer_demo()) as serveur:
        travail = Thread(target=serveur.serve_forever, daemon=True)
        travail.start()
        client = HTTPConnection(*serveur.server_address, timeout=5)
        try:
            yield client
        finally:
            client.close()
            serveur.shutdown()
            travail.join()


def consulter(connexion) -> str:
    connexion.request("GET", "/panier")
    reponse = connexion.getresponse()
    assert reponse.status == 200
    return reponse.read().decode()


def soumettre(connexion, statut_attendu=303, **champs) -> str:
    connexion.request(
        "POST",
        "/panier",
        urlencode(champs),
        {"Content-Type": "application/x-www-form-urlencoded"},
    )
    reponse = connexion.getresponse()
    contenu = reponse.read().decode()
    assert reponse.status == statut_attendu
    if statut_attendu == 303:
        assert reponse.headers["Location"] == "/panier"
        return consulter(connexion)
    return contenu


def test_interface_annuler_retablir_et_boutons(connexion):
    page = consulter(connexion)
    assert "Votre panier est vide" in page
    assert BoutonsHistorique(page).actifs == {"annuler": False, "retablir": False}

    page = soumettre(connexion, action="ajouter", sku=ARGAN, quantite="2")
    assert "299,80 DH" in page
    assert BoutonsHistorique(page).actifs == {"annuler": True, "retablir": False}
    page = soumettre(connexion, action="annuler")
    assert "Votre panier est vide" in page
    assert BoutonsHistorique(page).actifs == {"annuler": False, "retablir": True}
    page = soumettre(connexion, action="retablir")
    assert "299,80 DH" in page
    assert BoutonsHistorique(page).actifs == {"annuler": True, "retablir": False}

    page = soumettre(connexion, action="quantite", sku=ARGAN, quantite="3")
    assert "449,70 DH" in page
    page = soumettre(connexion, action="retirer", sku=ARGAN)
    assert "Votre panier est vide" in page
    page = soumettre(connexion, action="annuler")
    assert "449,70 DH" in page
    assert BoutonsHistorique(page).actifs == {"annuler": True, "retablir": True}
    page = soumettre(connexion, action="quantite", sku=ARGAN, quantite="1")
    assert BoutonsHistorique(page).actifs == {"annuler": True, "retablir": False}


def test_interface_affiche_les_erreurs_et_conserve_le_retablissement(connexion):
    soumettre(connexion, action="ajouter", sku=ARGAN, quantite="2")
    soumettre(connexion, action="annuler")
    page = soumettre(connexion, 409, action="ajouter", sku=ARGAN, quantite="99")
    assert 'role="alert"' in page
    assert "Stock insuffisant" in page
    assert "Votre panier est vide" in page
    assert BoutonsHistorique(page).actifs == {"annuler": False, "retablir": True}

    page = soumettre(connexion, 400, action="quantite", sku=ARGAN, quantite="abc")
    assert "quantité entière positive" in page
    page = soumettre(connexion, action="retablir")
    assert "299,80 DH" in page


def test_interface_echappe_les_erreurs_de_reference_et_sert_le_style(connexion):
    page = soumettre(connexion, 400, action="ajouter", sku="<produit>", quantite="1")
    assert "&lt;produit&gt;" in page
    assert "<produit>" not in page
    connexion.request("GET", "/panier.css")
    reponse = connexion.getresponse()
    assert reponse.status == 200
    assert reponse.headers["Content-Type"].startswith("text/css")
    assert b".historique" in reponse.read()
