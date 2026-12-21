# Journal IA

Règle d'or : je dois pouvoir expliquer chaque ligne que je commite.
Ce journal recense les usages de l’IA concernant le code et ses tests.

| Date | TP | Outil | Prompt (résumé) | Gardé | Modifié ou rejeté, et pourquoi | Vérifié par |
|---|---|---|---|---|---|---|

| 2026-12-20 | TP2 | ChatGPT | Générer une implémentation complète et robuste de la classe Client | Encapsulation, validation, normalisation, égalité et hachage | Formatage de __repr__ corrigé par Ruff | 6 tests Client réussis, 29 tests globaux réussis et ruff check |

| 2026-12-20 | TP2 | ChatGPT | Compléter les classes Panier et LignePanier selon le contrat du TP2 | Gestion des quantités, validation du stock, dictionnaire par SKU et calcul Decimal | Conservation de la référence du produit déjà présent dans le panier | À compléter après exécution des tests |
| 2026-12-20 | TP2 | ChatGPT | Concevoir un objet valeur Montant robuste et ses tests | Immuabilité, opérations monétaires, validation et formatage | Intégration progressive pour préserver la compatibilité des TP suivants | À compléter après les tests |

| 2026-12-20 | TP2 | ChatGPT | Intégrer l'objet valeur Montant dans les opérations monétaires | Centralisation des calculs du panier et des commandes | Conservation des types de retour Decimal pour assurer la compatibilité avec les prochains TP | 65 tests réussis, Ruff et scénario de démonstration |
| 2026-12-21 | TP3 | Codex | Adapter le modèle TP2 au manuel, implémenter la hiérarchie, les paiements, les remises et les trois approfondissements | Refactoring, implémentation, tests, démo et documentation de conception générés et vérifiés par Codex | Conservation de Montant et des affichages TP2, remise figée à la commande, validation des entrées et protection des opérations concurrentes en mémoire | 65 tests TP2 avant et après l'étape 2, puis 136 tests sous Python 3.14 et 3.15, 29 fichiers formatés, Ruff sans violation et deux achats en démo |
| 2026-12-21 | TP3 | Codex | Auditer les exercices, les points de contrôle et les trois approfondissements du TP3 | Comparaison des 20 cas de transition avec le TP2 et vérification de la fabrique avec une carte et un moyen ajouté | Choix complet de la remise déplacé dans remise.py, avec priorité à toute politique fournie | 65 tests sur chacune des révisions TP2 et étape 2, 157 tests sous Python 3.14 et 3.15, Ruff sans violation et 29 fichiers formatés |
| 2026-12-21 | TP4 | Codex | Implémenter et tester la pile, les files et le catalogue indexé | Structures génériques, file express stable, index par SKU et coopérative | Entrées devenues inactives ignorées dans les files métier et tests des doublons et de la réinsertion | Tests des files, de la pile et du catalogue, Ruff |
| 2026-12-21 | TP4 | Codex | Implémenter et tester les actions du panier, leur interface locale et les scripts de mesure | Historique réversible, formulaires WSGI et scripts `timeit` | Déplacement d’une action entre piles après succès et rendu des boutons depuis l’historique réel | Tests de reprise après échec, tests HTTP de bout en bout et exécution du script de mesure |


