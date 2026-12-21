# Héritage et interfaces (TP3)

```mermaid
classDiagram
    class Produit {
        <<abstract>>
        +sku: str
        +prix: Decimal
        +poids_kg: Decimal
        +delai_livraison_jours()* int
        +est_disponible(quantite) bool
        +reserver(quantite)
        +liberer(quantite)
        +valeur_stock() Decimal
    }
    class ProduitEnStock {
        +stock: int
        +reapprovisionner(quantite)
    }
    Produit <|-- ProduitEnStock
    Produit <|-- ProduitSurMesure
    Produit <|-- ProduitNumerique
    Cooperative "1" o-- "*" Produit : publie
    LigneCommande --> Produit
    Commande "1" *-- "1..*" LigneCommande

    class MoyenPaiement {
        <<abstract>>
        +payer(montant)* RecuPaiement
    }
    class PasserelleBancaire {
        <<protocol>>
        +debiter(jeton, montant) str
    }
    class PolitiqueRemise {
        <<protocol>>
        +appliquer(montant) Decimal
    }
    MoyenPaiement <|-- PaiementCarte
    MoyenPaiement <|-- PaiementVirement
    MoyenPaiement <|-- PaiementLivraison
    MoyenPaiement <|-- PaiementMobile
    PasserelleBancaire <|.. PasserelleSimulee
    PolitiqueRemise <|.. SansRemise
    PolitiqueRemise <|.. RemiseRamadan
    PolitiqueRemise <|.. RemisePro
    PaiementCarte --> PasserelleBancaire
    MoyenPaiementFactory ..> MoyenPaiement : construit
    Commande ..> MoyenPaiement : délègue
    Commande ..> PolitiqueRemise : applique
    Commande o-- RecuPaiement
    Commande *-- EtatCommande
```

## Produits et montants

Les trois produits partagent le contrat `Produit`. Le panier et la commande l'utilisent
pour réserver ou libérer chaque article. La coopérative additionne les valeurs de stock.
Le produit numérique respecte le contrat avec un poids, un délai et une valeur de stock
à zéro. Un produit sur mesure ajoute son temps de fabrication aux trois jours d'expédition.

La commande fige les prix unitaires et le sous-total remisé dès sa création. Elle utilise
`Montant` pour les calculs monétaires et expose ses montants en `Decimal`.
La livraison coûte 35 DH et devient gratuite lorsque le sous-total remisé
dépasse 500 DH. Un panier sans article à expédier bénéficie toujours de la gratuité.
Pour un panier mixte, le poids tient compte des quantités et le délai retenu est le plus long.

## Paiements et remises

`MoyenPaiement` est une classe abstraite. Les quatre moyens déclarent leur héritage
et renvoient le même type de reçu immuable. `PasserelleBancaire` et `PolitiqueRemise`
sont des protocoles. Une classe compatible peut les satisfaire par la signature de
`debiter` ou d'`appliquer`, respectivement. L'injection de la passerelle permet à la carte
d'utiliser une doublure de test.

`MoyenPaiementFactory` construit les moyens associés aux codes `carte`, `livraison`,
`mobile` et `virement`. Le contrat prévu pour la route du TP8 est
`fabrique.creer("carte", {"numero_carte": numero_carte})`. Le moyen obtenu se transmet
à `Commande.payer`. La fabrique utilise une passerelle injectée, expose les codes
disponibles avec `codes()` et accepte des fabricants supplémentaires avec
`enregistrer()`.

`Commande` délègue la sélection à `choisir_remise(client, remise)` dans `remise.py`.
Une politique fournie à la commande prend la priorité. Par défaut, un client
professionnel reçoit `RemisePro` et un particulier reçoit `SansRemise`.

## Cycle de vie et comparaison des modèles

```mermaid
stateDiagram-v2
    [*] --> EN_ATTENTE
    EN_ATTENTE --> PAYEE : accepter le paiement
    EN_ATTENTE --> ANNULEE : annuler
    PAYEE --> EXPEDIEE : expédier
    PAYEE --> ANNULEE : annuler
    EXPEDIEE --> LIVREE : livrer
```

La table du TP2 suffit pour décrire des transitions fixes et donne une vue d'ensemble
compacte. Dans la version State, chaque statut porte les opérations autorisées sous
forme de méthodes. Cette organisation donne un emplacement pour les règles propres à
un état quand elles se multiplient. Elle ajoute une classe par statut et le diagramme
ci-dessus donne la vue d'ensemble. Le statut public et l'historique décrivent les
mêmes transitions qu'au TP2. Le test `test_state_conserve_toutes_les_transitions_du_tp2`
vérifie chacune des quatre opérations publiques depuis chacun des cinq statuts.

La transition de paiement est validée avant l'appel au moyen de paiement. Un refus
laisse la commande en attente et permet une nouvelle tentative. Le verrou de cycle de
vie bloque un second paiement et l'annulation pendant une tentative. La réservation
des articles en stock vérifie et décompte chaque quantité sous le même verrou
de produit. Si une réservation ou la création de la commande échoue, les réservations
déjà effectuées sont compensées.

## Périmètre du TP3

Les paiements sont des simulations en mémoire. Le statut `PAYEE` signifie que le
moyen a accepté la transaction. Le champ `encaisse` indique si l'argent est déjà reçu
dans la simulation. L'annulation restitue le stock et conserve le reçu à titre
d'historique. Le remboursement, l'encaissement réel et l'idempotence entre processus
restent à traiter avec une passerelle réelle et un stockage persistant. Les moyens
prévus exigent un total strictement positif. Une politique personnalisée de gratuité
intégrale nécessiterait un parcours de validation dédié.

La suite `pytest` couvre la substitution des produits, les commandes numériques et
mixtes, le cycle de vie, les refus et les paiements concurrents, ainsi que les remises
et la fabrique. La démo se lance avec `python -m soukconnect.demo`.
