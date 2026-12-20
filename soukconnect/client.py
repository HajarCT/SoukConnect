"""Gestion des clients particuliers et professionnels de SoukConnect."""

import re

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)


class Client:
    """Un client particulier ou professionnel de la plateforme SoukConnect."""

    def __init__(
        self,
        nom: str,
        email: str,
        ville: str,
        est_pro: bool = False,
    ):
        if not nom.strip():
            raise ValueError("Le nom du client est obligatoire")

        email = email.strip().lower()

        if not EMAIL_PATTERN.fullmatch(email):
            raise ValueError("L'adresse e-mail du client est invalide")

        self._nom = nom.strip()
        self._email = email
        self._ville = ville.strip()
        self._est_pro = est_pro

    @property
    def nom(self) -> str:
        """Retourne le nom du client."""
        return self._nom

    @property
    def email(self) -> str:
        """Retourne l'adresse e-mail normalisée du client."""
        return self._email

    @property
    def ville(self) -> str:
        """Retourne la ville du client."""
        return self._ville

    def est_pro(self) -> bool:
        """Indique si le client est un professionnel."""
        return self._est_pro

    def __eq__(self, other: object) -> bool:
        """Deux clients sont identiques s'ils possèdent le même e-mail."""
        if not isinstance(other, Client):
            return NotImplemented
        return self._email == other._email

    def __hash__(self) -> int:
        """Calcule une empreinte cohérente avec l'égalité des clients."""
        return hash(self._email)

    def __repr__(self) -> str:
        """Retourne une représentation utile au débogage."""
        return f"Client(nom={self._nom!r}, ville={self._ville!r}, est_pro={self._est_pro!r})"
