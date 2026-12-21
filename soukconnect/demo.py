"""Scénario de démonstration : python -m soukconnect.demo"""

from decimal import Decimal

from soukconnect.catalogue import Catalogue
from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.cooperative import Cooperative
from soukconnect.fabrique_paiement import MoyenPaiementFactory
from soukconnect.file_commandes import FileCommandes, FileCommandesPrioritaire
from soukconnect.outils import formater_prix
from soukconnect.paiement import PaiementLivraison, PasserelleSimulee, RecuPaiement
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock, ProduitNumerique, ProduitSurMesure


def afficher_commande(commande: Commande, recu: RecuPaiement) -> None:
    print(commande)
    for ligne in commande.lignes:
        print(f"  {ligne.quantite} × {ligne.produit.nom} : {formater_prix(ligne.sous_total())}")
    print(f"  Sous-total : {formater_prix(commande.sous_total())}")
    print(f"  Livraison : {formater_prix(commande.frais_livraison())}")
    print(f"  Total     : {formater_prix(commande.total())}")
    poids, delai = commande.poids_kg(), commande.delai_livraison_jours()
    print(f"  Expédition : {poids} kg, délai de {delai} jours")
    encaissement = "encaissé" if recu.encaisse else "à encaisser"
    print(f"  Paiement  : {recu.moyen} ({encaissement}) — {recu.reference}")


def main() -> None:
    # Fatima publie deux produits de sa coopérative
    mogador = Cooperative("Coopérative Argan Mogador", "Essaouira")
    huile = ProduitEnStock("ARG-250", "Huile d'argan 250 ml", Decimal("149.90"), 20, mogador)
    amlou = ProduitEnStock("ARG-310", "Amlou aux amandes 300 g", Decimal("89.00"), 12, mogador)
    mogador.publier(huile)
    mogador.publier(amlou)

    # Youssef remplit son panier puis commande
    youssef = Client("Youssef Alaoui", "youssef@example.ma", "Casablanca")
    panier = Panier(youssef)
    panier.ajouter(huile, 2)
    panier.ajouter(amlou)
    commande = Commande.depuis_panier(panier)
    afficher_commande(commande, commande.payer(PaiementLivraison()))
    print(f"Stock restant d'huile : {huile.stock}")

    zarbia = Cooperative("Coopérative Zarbia", "Azilal")
    tapis = ProduitSurMesure("TAP-90", "Tapis d'Azilal", Decimal("2400"), 21, Decimal("6"), zarbia)
    atelier = ProduitNumerique("ATL-01", "Atelier de tissage en ligne", Decimal("150"), zarbia)
    zarbia.publier(tapis)
    zarbia.publier(atelier)

    hotel = Client("Hôtel Mogador", "achats@example.ma", "Essaouira", est_pro=True)
    panier_pro = Panier(hotel)
    for produit in (huile, tapis, atelier):
        panier_pro.ajouter(produit)
    commande_pro = Commande.depuis_panier(panier_pro)
    fabrique = MoyenPaiementFactory(PasserelleSimulee())
    mobile = fabrique.creer("mobile", {"telephone": "0612345678"})
    print("\nCommande professionnelle avec remise de 10 %")
    afficher_commande(commande_pro, commande_pro.payer(mobile))

    catalogue = Catalogue()
    for cooperative in (mogador, zarbia):
        for produit in cooperative.produits:
            catalogue.ajouter(produit)
    print(f"\nRecherche par SKU : {catalogue.trouver(atelier.sku)}")

    file = FileCommandes()
    prioritaire = FileCommandesPrioritaire()
    for commande_a_preparer in (commande, commande_pro):
        file.ajouter(commande_a_preparer)
        prioritaire.ajouter(commande_a_preparer, express=commande_a_preparer is commande_pro)
    print(f"Préparation FIFO : {file.prochaine().numero}, puis {file.prochaine().numero}")
    express, suivante = prioritaire.prochaine(), prioritaire.prochaine()
    print(f"Préparation express : {express.numero}, puis {suivante.numero}")


if __name__ == "__main__":
    main()
