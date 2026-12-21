# Structures linéaires (TP4)

```mermaid
classDiagram
    class Action {
        <<protocol>>
        +executer()
        +annuler()
    }
    Action <|.. AjouterArticle
    Action <|.. RetirerArticle
    Action <|.. ChangerQuantite
    AjouterArticle --> Panier
    RetirerArticle --> Panier
    ChangerQuantite --> Panier
    Historique "1" *-- "2" Pile : annulation et rétablissement
    Pile o-- Action
    ApplicationPanier --> Historique
    ApplicationPanier --> Panier
    ApplicationPanier --> Catalogue
    Catalogue o-- Produit : index par SKU et par coopérative
    Cooperative o-- Produit : publication
    FileChainee *-- Noeud
    FileCommandes o-- Commande
    FileCommandesPrioritaire o-- Commande
```

## Contrats et complexités

| Structure | Opérations principales | Coût |
|---|---|---|
| `Pile[T]` | `empiler`, `depiler`, `sommet`, `vider` | Empiler et dépiler O(1) amorti, sommet O(1), vider O(n). |
| `FileChainee[T]` | `enfiler`, `defiler`, `tete`, `len` | O(1). L’itération est O(n). Au dernier retrait, tête et queue redeviennent vides. |
| `FileCommandes` | `ajouter`, `prochaine`, `consulter`, `position`, `len` | Ajout O(1) en moyenne. Consultation et extraction O(1) en tête active, O(k + 1) si k entrées sont écartées. Rang et décompte actif O(n). |
| `FileCommandesPrioritaire` | `ajouter(express=…)`, `prochaine`, `consulter`, `len` | Insertion et extraction O(log n) amorti avec la liste dynamique du tas, consultation de la racine O(1). Écarter k entrées demande O(k log n). Décompte actif O(n). |
| `Historique` | `executer`, `annuler`, `retablir` | Une lecture ou un déplacement en tête de pile coûte O(1) amorti, auquel s’ajoute l’action. Une nouvelle action réussie vide r entrées de rétablissement en O(r). |
| `Catalogue` | `ajouter`, `trouver`, `retirer`, `par_cooperative` | Ajout, recherche et retrait O(1) en moyenne. La liste de k produits d’une coopérative coûte O(k). Recherche linéaire O(n) au pire. |
| `Cooperative` | `publier` | Test de doublon O(1) en moyenne. La liste garde l’ordre de publication. |

Une file métier accepte une commande au statut `PAYEE` une seule fois tant qu’elle
y figure. Une commande passée à un autre état est exclue du décompte et du rang.
La file la retire de sa structure interne lorsqu’elle atteint la tête. Une extraction
ne fait pas avancer le statut de la commande. Pour l’express, le compteur d’arrivée
départage les commandes ayant la même priorité dans le tas.

Chaque action de panier crée une entrée d’historique avec son propre état. Après un
échec, l’entrée reste au sommet de la pile d’origine et peut être retentée. Les actions
passent par les validations de `Panier`, notamment si le stock a baissé depuis le
dernier changement. Un retrait annulé restaure le produit initial et sa quantité. La
ligne recréée reprend place en fin de panier comme lors d’un nouvel ajout.

La démonstration web utilise des formulaires HTML et le serveur local de la bibliothèque
standard. L’adaptateur WSGI délègue les modifications à `Historique`. Les boutons
suivent `peut_annuler()` et `peut_retablir()` à chaque rendu. Les actions et les
validations sont réutilisables par une future API. La démonstration possède un panier
en mémoire pour le processus local. Les files, l’historique et le catalogue sont
utilisés de façon séquentielle.

## Audit avant livraison

| Exigence du manuel | Point d’entrée | Preuve et résultat |
|---|---|---|
| Brancher le TP4 et fixer la référence TP3 | `feature/tp4-structures-lineaires`, base `1be37c1` | Tags annotés locaux et distants vérifiés (`tp1`, `tp2`, `tp3`). Référence avant modification de 157 tests réussis et Ruff sans violation. |
| Réaliser les prédictions avant le code | [Prédictions de Hajar](../mesures/predictions_tp4.md) | Les quatre réponses initiales sont conservées au-dessus des mesures. |
| Implémenter pile et file chaînée | `pile.py`, `file_commandes.py` | [Tests FIFO/LIFO](../../tests/test_files_et_pile.py), avec consultation, valeurs `None`, structure vide et réutilisation. |
| Compléter la file métier | `FileCommandes.ajouter`, `prochaine`, `consulter`, `position`, `__len__` | [Tests de file et de statut](../../tests/test_files_et_pile.py). Ordre d’arrivée, doublons, annulation et expédition vérifiés. |
| Compléter le pattern Command | `AjouterArticle`, `RetirerArticle`, `ChangerQuantite`, `Historique` | [Tests des actions](../../tests/test_actions_panier.py). Ordre LIFO, nouvelle action, rétablissement et reprise après échec vérifiés. |
| Indexer les produits et optimiser les publications | `Catalogue`, `Cooperative.publier` | [Tests du catalogue](../../tests/test_catalogue.py). Cohérence des index, identité des produits, insertion et suppression vérifiées. |
| Mesurer puis interpréter | `mesures.mesure_tp4.main`, `mediane_ms` | [Mesures à trois tailles](../mesures/predictions_tp4.md). Les deux facteurs de croissance et le coût cumulé de `pop(0)` sont expliqués. |
| Approfondissement A, interface Annuler / Rétablir | `ApplicationPanier`, `web/panier.html` | [Tests HTTP](../../tests/test_interface_panier.py). Ajout, modification, retrait, annulation, rétablissement et états des boutons vérifiés après succès et erreur. |
| Approfondissement B, commandes express | `FileCommandesPrioritaire` | [Tests de priorité](../../tests/test_files_et_pile.py). Priorité express, FIFO entre pairs et commande annulée vérifiés. |
| Approfondissement C, appartenance liste / ensemble | `mesures.mesure_tp4.main` | [Mesure pour 100 000 éléments](../mesures/predictions_tp4.md#appartenance-dans-une-liste-et-un-ensemble), construction et recherche mesurées séparément. |
| Contrôle qualité et régression TP1 à TP3 | `pytest`, `ruff`, `soukconnect.demo` | 182 tests sous Python 3.14 et 3.15, Ruff sans violation et 43 fichiers conformes. Les 16 tests du manuel ont également été rejoués sans modification. Démonstrations d’achat, d’indexation, de préparation et de panier web exécutées. |

La fusion et le tag de livraison relèvent de la dernière étape du manuel et suivent
l’approbation de Hajar.
