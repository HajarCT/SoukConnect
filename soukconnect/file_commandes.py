"""File chaînée générique et files métier de préparation des commandes."""

from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Iterator
from itertools import count

from soukconnect.commande import Commande, StatutCommande
from soukconnect.exceptions import ErreurSoukConnect


class FileVide(ErreurSoukConnect):
    """La file ne contient aucun élément disponible."""


class _Noeud[T]:
    __slots__ = ("suivant", "valeur")

    def __init__(self, valeur: T):
        self.valeur = valeur
        self.suivant: _Noeud[T] | None = None


class FileChainee[T]:
    def __init__(self) -> None:
        self._tete: _Noeud[T] | None = None
        self._queue: _Noeud[T] | None = None
        self._taille = 0

    def enfiler(self, valeur: T) -> None:
        noeud = _Noeud(valeur)
        if self._queue is None:
            self._tete = noeud
        else:
            self._queue.suivant = noeud
        self._queue = noeud
        self._taille += 1

    def defiler(self) -> T:
        noeud = self._tete
        if noeud is None:
            raise FileVide("La file est vide")
        self._tete = noeud.suivant
        if self._tete is None:
            self._queue = None
        self._taille -= 1
        return noeud.valeur

    def tete(self) -> T:
        if self._tete is None:
            raise FileVide("La file est vide")
        return self._tete.valeur

    def est_vide(self) -> bool:
        return self._taille == 0

    def __len__(self) -> int:
        return self._taille

    def __iter__(self) -> Iterator[T]:
        noeud = self._tete
        while noeud is not None:
            yield noeud.valeur
            noeud = noeud.suivant


def _verifier_ajout(commande: Commande, numeros: set[str]) -> None:
    if commande.statut is not StatutCommande.PAYEE:
        raise ValueError(f"{commande.numero} doit être payée pour entrer dans la file")
    if commande.numero in numeros:
        raise ValueError(f"{commande.numero} figure déjà dans la file")


class FileCommandes:
    """Prépare les commandes payées dans leur ordre d'arrivée."""

    def __init__(self) -> None:
        self._file: deque[Commande] = deque()
        self._numeros: set[str] = set()

    def ajouter(self, commande: Commande) -> None:
        _verifier_ajout(commande, self._numeros)
        self._file.append(commande)
        self._numeros.add(commande.numero)

    def prochaine(self) -> Commande:
        if self.consulter() is None:
            raise FileVide("La file des commandes à préparer est vide")
        return self._retirer_tete()

    def consulter(self) -> Commande | None:
        while self._file:
            commande = self._file[0]
            if commande.statut is StatutCommande.PAYEE:
                return commande
            self._retirer_tete()
        return None

    def position(self, numero: str) -> int:
        actives = (commande for commande in self._file if commande.statut is StatutCommande.PAYEE)
        for rang, commande in enumerate(actives, start=1):
            if commande.numero == numero:
                return rang
        raise KeyError(numero)

    def __len__(self) -> int:
        return sum(commande.statut is StatutCommande.PAYEE for commande in self._file)

    def _retirer_tete(self) -> Commande:
        commande = self._file.popleft()
        self._numeros.remove(commande.numero)
        return commande


class FileCommandesPrioritaire:
    """Fait passer les commandes express en premier et conserve le FIFO par priorité."""

    def __init__(self) -> None:
        self._tas: list[tuple[int, int, Commande]] = []
        self._ordre = count()
        self._numeros: set[str] = set()

    def ajouter(self, commande: Commande, *, express: bool = False) -> None:
        _verifier_ajout(commande, self._numeros)
        priorite = 0 if express else 1
        heapq.heappush(self._tas, (priorite, next(self._ordre), commande))
        self._numeros.add(commande.numero)

    def prochaine(self) -> Commande:
        if self.consulter() is None:
            raise FileVide("La file des commandes à préparer est vide")
        return self._retirer_tete()

    def consulter(self) -> Commande | None:
        while self._tas:
            commande = self._tas[0][2]
            if commande.statut is StatutCommande.PAYEE:
                return commande
            self._retirer_tete()
        return None

    def __len__(self) -> int:
        return sum(commande.statut is StatutCommande.PAYEE for _, _, commande in self._tas)

    def _retirer_tete(self) -> Commande:
        _, _, commande = heapq.heappop(self._tas)
        self._numeros.remove(commande.numero)
        return commande
