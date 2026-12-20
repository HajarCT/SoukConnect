from decimal import Decimal

import pytest

from soukconnect.montant import Montant


def test_creation_montant():
    assert Montant("149.90").valeur == Decimal("149.90")


def test_addition_montants():
    assert Montant("100") + Montant("49.90") == Montant("149.90")


def test_multiplication_montant():
    assert Montant("149.90") * 2 == Montant("299.80")


def test_multiplication_inverse():
    assert 2 * Montant("149.90") == Montant("299.80")


def test_affichage_en_dirhams():
    assert str(Montant("1249.5")) == "1 249,50 DH"


def test_arrondi_au_centime():
    assert Montant("10.005").valeur == Decimal("10.01")


def test_float_refuse():
    with pytest.raises(TypeError):
        Montant(149.90)


def test_quantite_negative_refusee():
    with pytest.raises(ValueError):
        Montant("100") * -1


@pytest.mark.parametrize("valeur", ["NaN", "Infinity", "-Infinity"])
def test_montant_non_fini_refuse(valeur):
    with pytest.raises(ValueError):
        Montant(valeur)


def test_egalite_montants():
    assert Montant("100.0") == Montant("100.00")
