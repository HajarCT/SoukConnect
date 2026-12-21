from soukconnect import demo


def test_le_scenario_de_demonstration_s_execute(capsys):
    demo.main()
    sortie = capsys.readouterr().out
    assert "payée" in sortie
    assert "Total     : 423,80 DH" in sortie
    assert "Total     : 2 429,91 DH" in sortie
    assert "délai de 24 jours" in sortie
    assert "Paiement mobile" in sortie
    assert "Recherche par SKU" in sortie
    assert "Préparation FIFO" in sortie
    assert "Préparation express" in sortie
