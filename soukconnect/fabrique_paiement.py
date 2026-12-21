"""Construction des moyens de paiement à partir d'un code et de ses paramètres."""

from collections.abc import Callable

from soukconnect.paiement import (
    MoyenPaiement,
    PaiementCarte,
    PaiementLivraison,
    PaiementMobile,
    PaiementVirement,
    PasserelleBancaire,
)

type Fabricant = Callable[[dict[str, str]], MoyenPaiement]


class MoyenPaiementFactory:
    def __init__(self, passerelle: PasserelleBancaire):
        self._fabricants: dict[str, Fabricant] = {
            "carte": lambda details: PaiementCarte(details.get("numero_carte", ""), passerelle),
            "livraison": lambda details: PaiementLivraison(),
            "mobile": lambda details: PaiementMobile(details.get("telephone", "")),
            "virement": lambda details: PaiementVirement(),
        }

    def enregistrer(self, code: str, fabricant: Fabricant) -> None:
        """Enregistre un moyen de paiement supplémentaire."""
        self._fabricants[code] = fabricant

    def creer(self, code: str, details: dict[str, str] | None = None) -> MoyenPaiement:
        if code not in self._fabricants:
            raise ValueError(f"Moyen de paiement inconnu : {code}")
        return self._fabricants[code](details if details is not None else {})

    def codes(self) -> list[str]:
        return sorted(self._fabricants)
