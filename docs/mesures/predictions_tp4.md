# Prédictions · TP4 (IA éteinte)

| Besoin de SoukConnect | Structure choisie | Opération dominante | Complexité prédite |
|---|---|---|---|
| Annuler la dernière modification du panier | Pile (LIFO) | Dépiler | O(1) |
| Préparer les commandes dans l'ordre d'arrivée | File (FIFO) | Défiler | O(1) |
| Retrouver un produit par sa référence (SKU) | Table de hachage (`dict`) | Recherche par clé | O(1) en moyenne |
| Retirer le premier élément d'une liste Python (`list.pop(0)`) | — | Suppression et décalage des éléments | O(n) |

Prédiction : si la recherche linéaire prend 1 unité pour 1 000 produits, elle prendra … unités pour 100 000.

La prédiction chiffrée supplémentaire n’a pas été fournie. Le tableau ci-dessus reprend
les réponses initiales de Hajar CHTAIBI.

## Protocole

```bash
python -m mesures.mesure_tp4
```

Exécution du 21 décembre 2026 sur Windows 11 (10.0.26200), CPython 3.15.3 et
Intel Core i7-1165G7 à 2,80 GHz (8 processeurs logiques). Chaque valeur est la
médiane de cinq séries `timeit`, exprimée en millisecondes par appel. Ces temps
dépendent de la charge, des caches et de la taille des structures. Ils
caractérisent cette exécution, avec les tailles et les cas ci-dessous.

Pour la recherche, le catalogue est construit avant le chronométrage. La cible est
le dernier SKU inséré, ce qui impose un parcours complet en recherche linéaire.
Chaque série indexée comporte 100 000 recherches. Le vidage comporte un appel par
série avec une collection reconstruite à chaque appel. Les temps de vidage incluent
la construction à partir d’un `range` et les retraits jusqu’à épuisement.

## Résultats

| n | Appels linéaires par série | Linéaire (ms) | Index (ms) | Vidage `pop(0)` (ms) | Vidage `popleft()` (ms) |
|---:|---:|---:|---:|---:|---:|
| 1 000 | 1 000 | 0,04929690 | 0,00010255 | 0,13710000 | 0,04119985 |
| 10 000 | 100 | 0,54960100 | 0,00015923 | 9,38529987 | 0,40239934 |
| 100 000 | 10 | 7,64289005 | 0,00015802 | 953,24970037 | 5,12600038 |

### Effet d’un nombre d’éléments multiplié par dix

| Intervalle | Linéaire | Index | Vidage `pop(0)` | Vidage `popleft()` |
|---|---:|---:|---:|---:|
| 1 000 → 10 000 | ×11,15 | ×1,55 | ×68,46 | ×9,77 |
| 10 000 → 100 000 | ×13,91 | ×0,99 | ×101,57 | ×12,74 |

La recherche linéaire parcourt exactement dix fois plus de produits à chaque palier.
Ses temps augmentent ici d’environ 11 à 14 fois. Entre 1 000 et 100 000 éléments,
le nombre de comparaisons est multiplié par 100 et le temps observé par 155,04. Le coût
par comparaison peut varier avec la taille des données et les effets de cache.
La recherche par clé reste dans le même ordre de grandeur, autour de 0,10 à 0,16 µs.
C’est cohérent avec la prédiction O(1) en moyenne pour le dictionnaire.

Un `pop(0)` décale les `n − 1` éléments suivants. Au fil du vidage, les tailles décroissent
et le total de ces décalages vaut `n(n − 1)/2`. Le vidage complet est donc O(n²),
cohérent avec la prédiction O(n) pour un retrait individuel. Le coût de construction et
les frais fixes pèsent davantage à petite taille. À l’inverse, chaque retrait `popleft()`
est O(1), cohérent avec la prédiction FIFO. En enchaîner `n` produit un vidage O(n), dont
les temps mesurés progressent d’environ 10 à 13 fois par palier.

La quatrième structure n’est pas mesurée ici par un chronométrage dédié. Dans
l’historique, `Pile.depiler()` retire le dernier élément d’une liste en O(1) amorti.
L’annulation complète ajoute la durée de l’opération inverse du panier.

### Appartenance dans une liste et un ensemble

Pour `n = 100 000`, la cible est l’entier `99 999`, présent à la dernière position de la
liste. Les deux collections contiennent les mêmes valeurs. La recherche utilise des
collections construites avant le chronométrage. La construction depuis `range(n)` est
mesurée séparément, à raison d’un appel par série pour chaque structure.

| Structure | Tests d’appartenance par série | Construction (ms) | Appartenance (ms) |
|---|---:|---:|---:|
| `list` | 20 | 2,03930028 | 0,91534504 |
| `set` | 100 000 | 10,14680043 | 0,00007480 |

Dans ce cas, la liste teste jusqu’à `n` éléments et l’ensemble utilise un accès
par hachage O(1) en moyenne. La recherche isolée est environ 12 237 fois plus rapide
dans l’ensemble sur cette exécution. Sa construction prend environ cinq fois le temps
de celle de la liste. Pour une recherche ponctuelle sur une liste déjà disponible,
il faut tenir compte de ce coût. Le résultat dépend notamment de la position de la
cible dans la liste et du type de clés. Les très petites durées incluent le coût
d’appel de l’outil de mesure.
