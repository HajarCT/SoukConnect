"""Pile générique LIFO adossée à une liste Python."""

from soukconnect.exceptions import ErreurSoukConnect


class PileVide(ErreurSoukConnect):
    """La pile ne contient aucun élément."""


class Pile[T]:
    def __init__(self) -> None:
        self._elements: list[T] = []

    def empiler(self, element: T) -> None:
        self._elements.append(element)

    def depiler(self) -> T:
        if self.est_vide():
            raise PileVide("La pile est vide")
        return self._elements.pop()

    def sommet(self) -> T:
        if self.est_vide():
            raise PileVide("La pile est vide")
        return self._elements[-1]

    def est_vide(self) -> bool:
        return not self._elements

    def vider(self) -> None:
        self._elements.clear()

    def __len__(self) -> int:
        return len(self._elements)
