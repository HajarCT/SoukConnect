# SoukConnect

Plateforme SaaS de vente en ligne pour les coopératives d'artisans marocains.

SoukConnect a pour objectif de valoriser l'artisanat marocain et de faciliter
la commercialisation des produits des coopératives à travers une plateforme
numérique moderne, accessible et intuitive.

Projet fil rouge du module M114 · Développement web et génie logiciel
(INNIA, Université Hassan 1er, Settat).

## Auteur

| Nom | Compte GitHub | Rôle |
|---|---|---|
| Hajar CHTAIBI | [@HajarCT](https://github.com/HajarCT) | Développeuse du projet |

L'enseignant(prof Mouhsine Lakhdissi) est ajouté au dépôt GitHub en tant que collaborateur pour le suivi et l'évaluation du projet.

Ce projet est réalisé individuellement, conformément aux consignes de l'enseignant.

## Installer le projet

Prérequis : Python 3.12 ou supérieur et Git.

```bash
git clone https://github.com/HajarCT/SoukConnect.git
cd SoukConnect
python -m venv .venv
# Windows (PowerShell) : .venv\Scripts\Activate.ps1
# Windows (CMD)        : .venv\Scripts\activate.bat
# Linux / macOS        : source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Lancer les tests

```bash
python -m pytest
```

## Vérifier la qualité du code

```bash
ruff check .
ruff format --check .
```

## Structure du dépôt

```text
soukconnect/       Code de l'application (paquet Python)
tests/             Tests automatisés (pytest)
web/               Pages web (ateliers A1 à A3, interface du TP8)
docs/              Conception, mesures et documentation
mesures/           Scripts de mesure de performance (à venir : TP4, TP5)
.gitignore         Fichiers exclus du suivi Git
pyproject.toml     Configuration du projet et des outils
requirements.txt   Dépendances Python
README.md          Présentation et guide d'installation
IA.md              Journal d'utilisation de l'IA
```
## Fonctionnalités implémentées

- Gestion des coopératives et de leurs catalogues.
- Catalogue de produits en stock, sur mesure et numériques.
- Gestion des clients particuliers et professionnels.
- Panier avec validation des quantités et de la disponibilité.
- Réservation atomique du stock lors de la commande.
- Cycle de vie des commandes par états, avec historique et reçu de paiement.
- Calcul du poids, des frais et du délai de livraison pour les commandes mixtes.
- Quatre moyens de paiement simulés et fabrique extensible.
- Remises Ramadan et professionnelles, avec remise pro automatique par défaut.
- Objet valeur Montant pour les opérations monétaires.
- Protection contre la publication de produits appartenant à une autre coopérative.

## Qualité logicielle

- 157 tests automatisés réussis sous Python 3.14 et 3.15.
- Aucune violation Ruff et 29 fichiers conformes au format.
- Diagrammes UML et décisions du TP3 dans [la documentation de conception](docs/conception/hierarchie.md).

## Lancer la démonstration

```bash
python -m soukconnect.demo
```

La démo suit un achat avec paiement à la livraison, puis une commande
professionnelle mixte avec fabrication sur mesure et paiement mobile simulé.

## Avancement

- [x] TP1 · Environnement et Git
- [x] TP2 · Modèle objet
- [x] TP3 · Héritage et interfaces
- [ ] TP4 · Structures linéaires
- [ ] TP5 · Arbres et complexité
- [ ] TP6 · Tests et qualité
- [ ] TP7 · Travail collaboratif
- [ ] TP8 · API web et volet IA

## Technologies

- Python
- HTML5
- Git et GitHub
- pytest
- Ruff

---

Projet académique · INNIA · Université Hassan 1er
