"""Démonstration web locale du panier et de son historique."""

import argparse
from contextlib import suppress
from decimal import Decimal
from html import escape
from http import HTTPStatus
from pathlib import Path
from string import Template
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
from wsgiref.types import StartResponse, WSGIEnvironment

from soukconnect.actions_panier import AjouterArticle, ChangerQuantite, Historique, RetirerArticle
from soukconnect.catalogue import Catalogue, ProduitIntrouvable
from soukconnect.client import Client
from soukconnect.exceptions import QuantiteInvalide, StockInsuffisant
from soukconnect.outils import formater_prix
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock, ProduitNumerique

WEB = Path(__file__).resolve().parents[1] / "web"


class ApplicationPanier:
    """Interface WSGI pour une session de démonstration en mémoire."""

    def __init__(self, panier: Panier, catalogue: Catalogue):
        self.panier = panier
        self.catalogue = catalogue
        self.historique = Historique()
        self._page = Template((WEB / "panier.html").read_text(encoding="utf-8"))
        self._style = (WEB / "panier.css").read_bytes()

    def __call__(self, environ: WSGIEnvironment, repondre: StartResponse) -> list[bytes]:
        chemin, methode = environ["PATH_INFO"], environ["REQUEST_METHOD"]
        if chemin == "/panier.css" and methode == "GET":
            repondre("200 OK", [("Content-Type", "text/css; charset=utf-8")])
            return [self._style]
        if chemin not in ("/", "/panier"):
            repondre("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
            return [b"Page introuvable"]

        if methode == "GET":
            return self._afficher(repondre)
        if methode != "POST" or chemin != "/panier":
            autorise = "GET, POST" if chemin == "/panier" else "GET"
            repondre(
                "405 Method Not Allowed",
                [("Allow", autorise), ("Content-Type", "text/plain; charset=utf-8")],
            )
            return [b"Methode non autorisee"]

        try:
            self._appliquer(_lire_formulaire(environ))
        except StockInsuffisant as erreur:
            return self._afficher(repondre, HTTPStatus.CONFLICT, str(erreur))
        except KeyError:
            return self._afficher(repondre, HTTPStatus.BAD_REQUEST, "Article absent du panier.")
        except (ProduitIntrouvable, QuantiteInvalide, ValueError) as erreur:
            return self._afficher(repondre, HTTPStatus.BAD_REQUEST, str(erreur))

        repondre("303 See Other", [("Location", "/panier"), ("Content-Length", "0")])
        return []

    def _appliquer(self, formulaire: dict[str, str]) -> None:
        action = formulaire.get("action")
        if action == "annuler":
            self.historique.annuler()
            return
        if action == "retablir":
            self.historique.retablir()
            return
        if action not in {"ajouter", "retirer", "quantite"}:
            raise ValueError("Action inconnue.")

        produit = self.catalogue.trouver(formulaire.get("sku", ""))
        if action == "retirer":
            self.historique.executer(RetirerArticle(self.panier, produit))
            return
        try:
            quantite = int(formulaire.get("quantite", ""))
        except ValueError:
            raise ValueError("Saisissez une quantité entière positive.") from None
        if action == "ajouter":
            self.historique.executer(AjouterArticle(self.panier, produit, quantite))
        else:
            self.historique.executer(ChangerQuantite(self.panier, produit, quantite))

    def _afficher(
        self,
        repondre: StartResponse,
        statut: HTTPStatus = HTTPStatus.OK,
        erreur: str = "",
    ) -> list[bytes]:
        options = "\n".join(
            f'<option value="{escape(produit.sku)}">{escape(produit.nom)}'
            f" · {escape(formater_prix(produit.prix))}</option>"
            for produit in self.catalogue
        )
        lignes = "\n".join(
            f"""
            <li>
              <form class="ligne" method="post" action="/panier">
                <input type="hidden" name="sku" value="{escape(ligne.produit.sku)}">
                <div class="article">
                  <strong>{escape(ligne.produit.nom)}</strong>
                  <span>{escape(formater_prix(ligne.sous_total()))}</span>
                </div>
                <div class="actions">
                  <label>Quantité
                    <input name="quantite" type="number" min="1" value="{ligne.quantite}" required>
                  </label>
                  <button name="action" value="quantite">Mettre à jour</button>
                  <button class="texte" name="action" value="retirer" formnovalidate>
                    Retirer
                  </button>
                </div>
              </form>
            </li>
            """
            for ligne in self.panier.lignes
        )
        liste_articles = (
            f'<ul class="lignes">{lignes}</ul>' if lignes else "<p>Votre panier est vide.</p>"
        )
        page = self._page.substitute(
            options=options,
            lignes=liste_articles,
            sous_total=formater_prix(self.panier.sous_total()),
            annuler="" if self.historique.peut_annuler() else " disabled",
            retablir="" if self.historique.peut_retablir() else " disabled",
            erreur=f'<p class="erreur" role="alert">{escape(erreur)}</p>' if erreur else "",
        )
        repondre(
            f"{statut.value} {statut.phrase}",
            [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store")],
        )
        return [page.encode()]


def _lire_formulaire(environ: WSGIEnvironment) -> dict[str, str]:
    type_contenu = environ.get("CONTENT_TYPE", "").partition(";")[0]
    if type_contenu != "application/x-www-form-urlencoded":
        raise ValueError("Format de formulaire invalide.")
    try:
        longueur = int(environ.get("CONTENT_LENGTH", ""))
        if not 0 < longueur <= 4096:
            raise ValueError
        contenu = environ["wsgi.input"].read(longueur).decode("utf-8")
        valeurs = parse_qs(contenu, keep_blank_values=True, errors="strict", max_num_fields=3)
        if any(len(champ) != 1 for champ in valeurs.values()):
            raise ValueError
    except ValueError:
        raise ValueError("Contenu du formulaire invalide.") from None
    return {nom: champ[0] for nom, champ in valeurs.items()}


def creer_demo() -> ApplicationPanier:
    panier = Panier(Client("Client de démonstration", "demo@example.ma", "Essaouira"))
    catalogue = Catalogue()
    catalogue.ajouter(ProduitEnStock("ARG-250", "Huile d’argan d’Essaouira", Decimal("149.90"), 8))
    catalogue.ajouter(ProduitEnStock("POT-12", "Tajine de Safi", Decimal("220"), 5))
    catalogue.ajouter(ProduitNumerique("ATL-01", "Atelier de tissage en ligne", Decimal("150")))
    return ApplicationPanier(panier, catalogue)


def main() -> None:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--port", type=int, default=8000)
    arguments = analyseur.parse_args()
    with make_server("127.0.0.1", arguments.port, creer_demo()) as serveur:
        adresse = f"http://127.0.0.1:{serveur.server_port}/panier"
        print(f"Panier SoukConnect — {adresse}", flush=True)
        with suppress(KeyboardInterrupt):
            serveur.serve_forever()


if __name__ == "__main__":
    main()
